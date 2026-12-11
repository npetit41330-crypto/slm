import discord
from discord.ext import commands

from utils import settings
from utils.config import ALWAYS_ON, CATEGORIES
from utils.helpers import (OwnedView, UserError, embed, grouped_commands, is_enabled, is_staff, parse_color, parse_image,
                           reply_error)


def toggleable(bot, key):
    found = {}  # une entrée par nom : `&embed` et `/embed` partagent le même réglage
    for c in grouped_commands(bot).get(key, []):
        if c.name not in ALWAYS_ON:
            found.setdefault(c.name, c)
    return list(found.values())


def prefix(command):
    return "/" if isinstance(command, discord.SlashCommand) else "&"


def line(guild_id, command):
    style = settings.command(guild_id, command.name)
    text = f"{'✅' if is_enabled(guild_id, command) else '❌'} `{prefix(command)}{command.name}`"
    if style["color"] is not None:
        text += f" 🎨 `#{style['color']:06x}`"
    return text + (" 🖼️" if style["image"] else "")


class StyleModal(discord.ui.Modal):
    def __init__(self, menu, field, names):
        color = field == "color"
        super().__init__(
            discord.ui.InputText(label="Couleur hexadécimale" if color else "Lien de l'image (https://...)",
                                 placeholder="#5865F2 (vide = par défaut)" if color else "vide = aucune image",
                                 required=False, max_length=7 if color else 500),
            title="🎨 Couleur des embeds" if color else "🖼️ Image des embeds")
        self.menu, self.field, self.names = menu, field, names

    async def callback(self, interaction):
        text = self.children[0].value
        value = parse_color(text) if self.field == "color" else parse_image(text)
        settings.set_commands(self.menu.guild_id, self.names, **{self.field: value})
        await interaction.response.edit_message(embed=self.menu.page(), view=self.menu)

    async def on_error(self, error, interaction):
        await reply_error(interaction, error)


class CurrencyModal(discord.ui.Modal):
    def __init__(self, menu):
        data = settings.guild(menu.guild_id)
        super().__init__(
            discord.ui.InputText(label="Nom de la monnaie", value=data["currency_name"], max_length=32),
            discord.ui.InputText(label="Icône (emoji ou symbole)", value=data["currency_icon"], max_length=50),
            title="💱 Monnaie du serveur")
        self.menu = menu

    async def callback(self, interaction):
        name, icon = (child.value.strip() for child in self.children)
        if not name or not icon:
            raise UserError("Le nom et l'icône ne peuvent pas être vides.")
        settings.set_guild(self.menu.guild_id, currency_name=name, currency_icon=icon)
        await interaction.response.edit_message(embed=self.menu.page(), view=self.menu)

    async def on_error(self, error, interaction):
        await reply_error(interaction, error)


class MenuView(OwnedView):
    def __init__(self, bot, guild_id, owner_id):
        super().__init__(owner_id, timeout=300)
        self.bot, self.guild_id = bot, guild_id
        self.category = self.command = None
        self.refresh()

    # ------------------------------------------------------------ affichage
    def page(self):
        return page(self.bot, self.guild_id, self.category, self.command)

    # ------------------------------------------------------------ composants
    def add(self, label, callback, style=discord.ButtonStyle.secondary, row=2):
        button = discord.ui.Button(label=label, style=style, row=row)
        button.callback = callback
        self.add_item(button)

    def refresh(self):
        self.clear_items()
        sections = [(key, toggleable(self.bot, key)) for key in grouped_commands(self.bot)]
        sections = [(key, found) for key, found in sections if found]
        nav = discord.ui.Select(row=0, placeholder="📂 Catégorie", options=[
            discord.SelectOption(label=CATEGORIES[key], value=key, default=key == self.category)
            for key, _ in sections])

        async def choose_category(interaction):
            self.category, self.command = nav.values[0], None
            await self.show(interaction)

        nav.callback = choose_category
        self.add_item(nav)
        if self.category is None:
            return
        items = dict(sections).get(self.category, [])
        if self.command is None:
            # shortcut: 25 commandes maximum par catégorie (limite Discord), paginer au-delà.
            pick = discord.ui.Select(row=1, placeholder="🔧 Choisir une commande", options=[
                discord.SelectOption(label=f"{prefix(c)}{c.name}", value=c.name,
                                     description="Activée" if is_enabled(self.guild_id, c) else "Désactivée")
                for c in items[:25]])

            async def choose_command(interaction):
                self.command = pick.values[0]
                await self.show(interaction)

            pick.callback = choose_command
            self.add_item(pick)
            names = [c.name for c in items]
            self.add("🎨 Couleur de toutes", self.modal("color", names))
            self.add("🖼️ Image de toutes", self.modal("image", names))
            if self.category == "economy":
                async def currency(interaction):
                    await interaction.response.send_modal(CurrencyModal(self))

                self.add("💱 Monnaie", currency, discord.ButtonStyle.primary)
            return
        enabled = settings.command(self.guild_id, self.command)["enabled"]

        async def toggle(interaction):
            settings.set_commands(self.guild_id, [self.command], enabled=0 if enabled else 1)
            await self.show(interaction)

        async def reset(interaction):
            settings.set_commands(self.guild_id, [self.command], enabled=1, color=None, image=None)
            await self.show(interaction)

        async def back(interaction):
            self.command = None
            await self.show(interaction)

        self.add("Désactiver" if enabled else "Activer", toggle,
                 discord.ButtonStyle.danger if enabled else discord.ButtonStyle.success, row=1)
        self.add("🎨 Couleur", self.modal("color", [self.command]), row=1)
        self.add("🖼️ Image", self.modal("image", [self.command]), row=1)
        self.add("♻️ Réinitialiser", reset, row=1)
        self.add("⬅ Retour", back, row=2)

    def modal(self, field, names):
        async def open_modal(interaction):
            await interaction.response.send_modal(StyleModal(self, field, names))

        return open_modal

    async def show(self, interaction):
        self.refresh()
        await interaction.response.edit_message(embed=self.page(), view=self)


def page(bot, guild_id, category=None, command=None):
    """Embed du menu : visible par tout le monde ; seuls les admins reçoivent les boutons."""
    if category is None:
        lines = []
        for key in grouped_commands(bot):
            items = toggleable(bot, key)
            if items:
                on = sum(is_enabled(guild_id, c) for c in items)
                lines.append(f"{CATEGORIES[key]} — **{on}/{len(items)}** activées")
        return embed("⚙️ Menu des commandes", "\n".join(lines) + "\n\nChoisis une catégorie pour activer, "
                     "désactiver ou personnaliser (réservé aux admins).")
    items = toggleable(bot, category)
    if command is None:
        text = "\n".join(line(guild_id, c) for c in items)
        if category == "economy":
            data = settings.guild(guild_id)
            text += f"\n\n💱 Monnaie : {data['currency_icon']} {data['currency_name']}"
        return embed(CATEGORIES[category], text[:4000])
    current = next(c for c in items if c.name == command)
    style = settings.command(guild_id, command)
    color = f"`#{style['color']:06x}`" if style["color"] is not None else "par défaut"
    message = embed(f"⚙️ {prefix(current)}{current.name}",
                    f"État : {'✅ activée' if style['enabled'] else '❌ désactivée'}\nCouleur : {color}\n"
                    f"Image : {style['image'] or 'aucune'}",
                    discord.Color(style["color"]) if style["color"] is not None else None)
    if style["image"]:
        message.set_image(url=style["image"])
    return message


class Menu(commands.Cog):
    async def show(self, ctx, send):
        kwargs = {}
        if is_staff(ctx.author):
            kwargs["view"] = MenuView(ctx.bot, ctx.guild.id, ctx.author.id)
        await send(embed=page(ctx.bot, ctx.guild.id), **kwargs)

    @commands.command(name="menu")
    async def menu(self, ctx):
        """Commandes activées ; les admins peuvent les régler"""
        await self.show(ctx, ctx.send)

    @commands.slash_command(name="menu", description="Commandes activées ; les admins peuvent les régler")
    async def slash_menu(self, ctx):
        await self.show(ctx, ctx.respond)


def setup(bot):
    bot.add_cog(Menu())
