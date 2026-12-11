"""Formulaire d'embed partagé par /embed (création) et /myembed (modification)."""
import discord

from utils import database
from utils.helpers import UserError, can_embed, embed, parse_color, parse_image, reply_error


class EmbedModal(discord.ui.Modal):
    def __init__(self, channel, existing=None):
        """existing = message déjà envoyé par le bot : le formulaire est prérempli et le modifie."""
        old = existing.embeds[0] if existing and existing.embeds else None
        has_color = old is not None and old.color is not None
        footer = old.footer.text if old is not None and old.footer else None
        image = old.image.url if old is not None and old.image else None
        super().__init__(
            discord.ui.InputText(label="Titre", required=False, max_length=256, value=old.title if old else None),
            discord.ui.InputText(label="Description", style=discord.InputTextStyle.paragraph, required=False,
                                 max_length=4000, value=old.description if old else None),
            discord.ui.InputText(label="Couleur (hex)", placeholder="#5865F2", required=False, max_length=7,
                                 value=f"#{old.color.value:06x}" if has_color else None),
            discord.ui.InputText(label="Image (lien)", required=False, max_length=500, value=image),
            discord.ui.InputText(label="Pied de page", required=False, max_length=200, value=footer),
            title="✏️ Modifier l'embed" if existing else "✨ Créer un embed")
        self.channel, self.existing = channel, existing

    async def callback(self, interaction):
        title, description, color, image, footer = (child.value.strip() for child in self.children)
        if not title and not description:
            raise UserError("Il faut au moins un titre ou une description.")
        if not can_embed(interaction.user):
            raise UserError("Tu n'as pas le droit de créer des embeds (`/setup`).")
        if not self.channel.permissions_for(interaction.user).send_messages:
            raise UserError("Tu ne peux pas écrire dans ce salon.")
        color = parse_color(color)
        message = embed(title or None, description or None, discord.Color(color) if color is not None else None)
        image = parse_image(image)
        if image:
            message.set_image(url=image)
        if footer:
            message.set_footer(text=footer)
        if self.existing:
            await self.existing.edit(embed=message)
            text = f"✅ Embed modifié : {self.existing.jump_url}"
        else:
            sent = await self.channel.send(embed=message)
            with database.tx() as conn:
                conn.execute("INSERT OR REPLACE INTO embeds VALUES (?, ?, ?, ?)",
                             (sent.id, self.channel.id, self.channel.guild.id, interaction.user.id))
            text = f"✅ Embed envoyé dans {self.channel.mention}. Modifiable avec `/myembed`."
        await interaction.response.send_message(embed=embed(description=text), ephemeral=True)

    async def on_error(self, error, interaction):
        await reply_error(interaction, error)
