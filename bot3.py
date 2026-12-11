"""Point d'entrée : python bot.py"""
import logging
import os
import socket
import sys
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

from utils import database, settings  # noqa: E402
from utils.config import ALWAYS_ON, CATEGORIES  # noqa: E402
from utils.context import Bot  # noqa: E402
from utils.helpers import ERROR_COLOR, UserError, command_line, embed, grouped_commands, is_enabled, log  # noqa: E402

LOCK_PORT = 47653


def discover():
    """Un module par commande : cogs/<cog>/<commande>/<commande>.py (chargés automatiquement)."""
    root = Path(__file__).parent
    return sorted(".".join(path.relative_to(root).with_suffix("").parts)
                  for path in (root / "cogs").glob("*/*/*.py") if path.stem == path.parent.name)


# ---------------------------------------------------------------- aide
def help_pages(bot, guild_id):
    pages = {}
    for key, found in grouped_commands(bot).items():
        lines = [command_line(c) for c in found if is_enabled(guild_id, c)]
        if lines:
            pages[CATEGORIES[key]] = "\n".join(lines)[:4000]
    return pages


class HelpView(discord.ui.View):
    def __init__(self, pages):
        super().__init__(timeout=180, disable_on_timeout=True)
        select = discord.ui.Select(placeholder="📚 Choisis une catégorie",
                                   options=[discord.SelectOption(label=name) for name in pages])

        async def show(interaction):
            name = select.values[0]
            await interaction.response.edit_message(embed=embed(name, pages[name]))

        select.callback = show
        self.add_item(select)


def help_home():
    return embed("📖 Aide", "Choisis une catégorie dans le menu.\n`&help <commande>` détaille une commande.\n"
                            "`&menu` : réglages du serveur (activer/désactiver, couleurs, monnaie).\n\n"
                            "Montants acceptés : `500`, `2,5k`, `1m`, `moitié`, `all`.")


# ---------------------------------------------------------------- erreurs
async def report(ctx, error, send):
    error = getattr(error, "original", error)
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, UserError):
        text = str(error)
    elif isinstance(error, (commands.MissingRequiredArgument, commands.BadArgument,
                            commands.BadUnionArgument)):
        command = ctx.command
        text = "Argument manquant ou invalide."
        if isinstance(command, commands.Command):
            text += f"\nUtilisation : `&{command.qualified_name} {command.signature}`"
    elif isinstance(error, commands.NoPrivateMessage):
        text = "Les commandes fonctionnent uniquement sur un serveur."
    elif isinstance(error, (commands.CheckFailure, discord.CheckFailure)):
        text = "Tu n'as pas la permission."
    elif isinstance(error, discord.Forbidden):
        text = "Il me manque une permission (ou mon rôle est trop bas)."
    else:
        log.error("Erreur dans la commande %s", ctx.command, exc_info=error)
        text = "Une erreur est survenue. Elle a été notée dans la console."
    try:
        await send(embed=embed("❌ Erreur", text, ERROR_COLOR))
    except discord.HTTPException:
        log.warning("Impossible d'envoyer le message d'erreur", exc_info=True)


# ---------------------------------------------------------------- bot
def create_bot():
    intents = discord.Intents.default()
    intents.members = True
    intents.message_content = True
    bot = Bot(
        command_prefix=["&", "!"],
        intents=intents,
        help_command=None,
        case_insensitive=True,
        owner_id=int(os.getenv("OWNER_ID") or 789448811981963284),
        allowed_mentions=discord.AllowedMentions(everyone=False, roles=False),
        default_command_contexts={discord.InteractionContextType.guild},
    )
    extensions = discover()

    @bot.check
    async def guild_only(ctx):
        if ctx.guild is None:
            raise commands.NoPrivateMessage()
        return True

    @bot.check
    async def enabled_here(ctx):
        name = ctx.command.qualified_name
        if name not in ALWAYS_ON and not settings.command(ctx.guild.id, name)["enabled"]:
            raise UserError("Cette commande est désactivée sur ce serveur (`&menu` pour la réactiver).")
        return True

    @bot.event
    async def on_ready():
        log.info("Connecté en tant que %s (%s)", bot.user, bot.user.id)

    @bot.event
    async def on_command_error(ctx, error):
        await report(ctx, error, ctx.send)

    @bot.event
    async def on_application_command_error(ctx, error):
        await report(ctx, error, lambda **kw: ctx.respond(ephemeral=True, **kw))

    @bot.command(name="help", aliases=["aide"], hidden=True)
    async def help_(ctx, *, commande: str = None):
        if commande is None:
            return await ctx.send(embed=help_home(), view=HelpView(help_pages(bot, ctx.guild.id)))
        command = bot.get_command(commande.lstrip("&!/"))
        if command is None or command.hidden:
            raise UserError("Commande inconnue. Tape `&help` pour voir la liste.")
        text = command_line(command)
        if command.aliases:
            text += "\nAlias : " + ", ".join(f"`&{a}`" for a in command.aliases)
        await ctx.send(embed=embed(f"📖 {command.name}", text))

    @bot.slash_command(name="economyhelp", description="Menu d'aide interactif des commandes")
    async def economyhelp(ctx):
        await ctx.respond(embed=help_home(), view=HelpView(help_pages(bot, ctx.guild.id)), ephemeral=True)

    # Gestion des modules (propriétaire du bot uniquement). `&reload economy` recharge tout un dossier.
    async def change_cogs(ctx, action, name, pool):
        found = [e for e in pool if name.removeprefix("cogs.") in e.split(".")]
        if not found:
            raise UserError("Aucun module de ce nom.")
        results = []
        for extension in found:
            try:
                action(extension)
                results.append(f"✅ `{extension}`")
            except Exception as error:  # le propriétaire a besoin du détail
                log.error("Module %s", extension, exc_info=error)
                results.append(f"❌ `{extension}` : {error}")
        await bot.sync_commands()
        await ctx.send("\n".join(results)[:2000])

    @bot.command(name="reload", hidden=True)
    @commands.is_owner()
    async def reload_(ctx, module: str):
        await change_cogs(ctx, bot.reload_extension, module, list(bot.extensions))

    @bot.command(name="reloadall", hidden=True)
    @commands.is_owner()
    async def reloadall(ctx):
        await change_cogs(ctx, bot.reload_extension, "cogs", list(bot.extensions))

    @bot.command(name="load", hidden=True)
    @commands.is_owner()
    async def load(ctx, module: str):
        await change_cogs(ctx, lambda n: bot.load_extension(n, store=False), module, extensions)

    @bot.command(name="unload", hidden=True)
    @commands.is_owner()
    async def unload(ctx, module: str):
        await change_cogs(ctx, bot.unload_extension, module, list(bot.extensions))

    @bot.command(name="listcogs", hidden=True)
    @commands.is_owner()
    async def listcogs(ctx):
        await ctx.send(embed=embed("📋 Modules chargés", "\n".join(f"• `{c}`" for c in sorted(bot.extensions))))

    @bot.command(name="shutdown", hidden=True)
    @commands.is_owner()
    async def shutdown(ctx):
        await ctx.send("👋 Extinction du bot...")
        await bot.close()

    @bot.command(name="importer", hidden=True)
    @commands.is_owner()
    async def importer(ctx):
        """Copie l'ancienne économie (commune à tous les serveurs) dans CE serveur, une seule fois."""
        count = database.import_legacy(ctx.guild.id)
        if count is None:
            raise UserError("L'import a déjà été fait (une seule fois, pour un seul serveur).")
        await ctx.send(f"✅ {count} compte(s) de l'ancienne économie importés dans **{ctx.guild.name}**.")

    # Chargés une seule fois, avant la connexion (pas dans on_ready, rappelé à chaque reconnexion).
    for extension in extensions:
        try:
            bot.load_extension(extension, store=False)
        except Exception:
            log.exception("Module non chargé : %s", extension)
    return bot


def single_instance():
    """Deux bots lancés avec le même token répondent chacun à chaque commande (réponse en double)."""
    lock = socket.socket()
    try:
        lock.bind(("127.0.0.1", LOCK_PORT))
    except OSError:
        sys.exit("❌ Le bot tourne déjà (autre fenêtre, autre dossier ou tâche en arrière-plan). "
                 "Ferme l'autre instance avant d'en lancer une nouvelle.")
    return lock  # à garder en vie jusqu'à la fin du programme


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        sys.exit("DISCORD_TOKEN manquant : copie .env.example en .env et mets ton NOUVEAU token.")
    lock = single_instance()  # noqa: F841
    database.init_db()
    if (database.query("SELECT 1 FROM users LIMIT 1")
            and not database.query("SELECT 1 FROM meta WHERE key = 'legacy_guild'")):
        log.warning("Anciens comptes détectés : tape &importer dans le serveur qui doit les récupérer.")
    create_bot().run(token)


if __name__ == "__main__":
    main()
