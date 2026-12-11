"""Petits outils partagés par les modules."""
import logging
import re
from datetime import datetime
from decimal import Decimal

import discord
from discord.ext import commands

from utils import settings
from utils.config import ALWAYS_ON, CATEGORIES

log = logging.getLogger("bot")
SUFFIXES = {"": 1, "k": 10**3, "m": 10**6, "b": 10**9, "t": 10**12}


ERROR_COLOR = discord.Color.brand_red()  # réservée aux erreurs : jamais recolorée par les réglages du serveur


class UserError(commands.CommandError):
    """Erreur normale (saisie, solde...) : son message est montré à l'utilisateur."""


def embed(title=None, description=None, color=None):
    return discord.Embed(title=title, description=description, color=color or discord.Color.blurple())


def parse_amount(text, available):
    """« all », « moitié », « 250 », « 1,5k », « 2m »... → entier strictement positif."""
    text = text.strip().lower()
    if text in ("all", "tout", "max"):
        amount = available
    elif text in ("half", "moitié", "moitie"):
        amount = available // 2
    else:
        match = re.fullmatch(r"(\d{1,18}(?:[.,]\d{1,6})?)([kmbt]?)", text)
        if not match:
            raise UserError("Montant invalide. Exemples : `500`, `2,5k`, `1m`, `moitié`, `all`.")
        amount = int(Decimal(match[1].replace(",", ".")) * SUFFIXES[match[2]])
    if amount <= 0:
        raise UserError("Il n'y a rien à utiliser : le montant doit être supérieur à 0.")
    return amount


def ts(moment, style="R"):
    """Date affichée par Discord dans le fuseau de chacun (« dans 5 minutes »)."""
    return f"<t:{int(moment.timestamp())}:{style}>"


def active_until(inventory, effect):
    data = inventory.get(f"active_{effect}")
    if data:
        expires = datetime.fromisoformat(data["expires_at"])
        if expires > datetime.now():
            return expires
    return None


def multiplier(inventory):
    for effect, value in (("boost_10x", 10), ("boost_5x", 5), ("boost_2x", 2)):
        if active_until(inventory, effect):
            return value
    return 1


def pay_fine(acc, fine):
    """Le portefeuille d'abord, le reste sur la banque (qui peut devenir négative)."""
    from_wallet = min(max(acc["wallet"], 0), fine)
    acc["wallet"] -= from_wallet
    acc["bank"] -= fine - from_wallet


def has_role(member, key):
    role_id = settings.guild(member.guild.id)[key]
    return any(role.id == role_id for role in member.roles)


def is_staff(member):
    return member.guild_permissions.administrator or has_role(member, "admin_role_id")


def can_embed(member):
    return is_staff(member) or has_role(member, "embed_role_id")


async def user_name(bot, user_id):
    user = bot.get_user(user_id)
    if user is None:
        try:
            user = await bot.fetch_user(user_id)
        except discord.HTTPException:
            return f"Utilisateur {user_id}"
    return discord.utils.escape_markdown(user.display_name)


async def reply_error(interaction, error):
    """Réponse d'erreur pour les boutons et menus."""
    error = getattr(error, "original", error)
    if isinstance(error, UserError):
        text = str(error)
    else:
        log.error("Erreur d'interaction", exc_info=error)
        text = "Une erreur est survenue."
    await interaction.respond(embed=embed("❌ Erreur", text, ERROR_COLOR), ephemeral=True)


class OwnedView(discord.ui.View):
    """Boutons réservés à l'auteur. `done` empêche de valider deux fois."""

    def __init__(self, owner_id, timeout=120):
        super().__init__(timeout=timeout, disable_on_timeout=True)
        self.owner_id = owner_id
        self.done = False

    async def interaction_check(self, interaction):
        if interaction.user.id == self.owner_id:
            return True
        await interaction.response.send_message(embed=embed("❌ Erreur", "Ce menu n'est pas à toi.", ERROR_COLOR),
                                                ephemeral=True)
        return False

    async def on_error(self, error, item, interaction):
        await reply_error(interaction, error)


def command_line(command):
    if isinstance(command, discord.SlashCommand):
        return f"`/{command.name}` — {command.description}"
    signature = f" {command.signature}" if command.signature else ""
    return f"`&{command.name}{signature}` — {command.short_doc}"


def grouped_commands(bot):
    """{dossier de cogs/: [commandes]} dans l'ordre d'affichage. Le dossier vient du chemin du module."""
    groups = {key: [] for key in CATEGORIES}
    for cog in bot.cogs.values():
        parts = cog.__module__.split(".")
        if len(parts) > 1 and parts[1] in groups:
            groups[parts[1]] += [c for c in cog.get_commands() if not getattr(c, "hidden", False)]
    return {key: sorted(found, key=lambda c: c.name) for key, found in groups.items() if found}


def is_enabled(guild_id, command):
    return command.name in ALWAYS_ON or bool(settings.command(guild_id, command.name)["enabled"])


def parse_color(text):
    """« #5865F2 » ou « 5865f2 » → entier ; texte vide → None (couleur par défaut)."""
    text = text.strip()
    if not text:
        return None
    match = re.fullmatch(r"#?([0-9a-fA-F]{6})", text)
    if not match:
        raise UserError("Couleur invalide. Exemple : `#5865F2`.")
    return int(match[1], 16)


def parse_image(text):
    """Lien http(s) ; texte vide → None (pas d'image)."""
    text = text.strip()
    if text and not re.fullmatch(r"https?://\S{1,490}", text):
        raise UserError("Lien invalide : il doit commencer par http:// ou https://.")
    return text or None
