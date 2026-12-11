import discord
from discord.ext import commands

from utils.embeds import EmbedModal
from utils.helpers import OwnedView, UserError, can_embed, embed


class Launcher(OwnedView):
    def __init__(self, owner_id, channel):
        super().__init__(owner_id, timeout=120)
        self.channel = channel

    @discord.ui.button(label="Créer l'embed", style=discord.ButtonStyle.primary, emoji="✨")
    async def create(self, button, interaction):
        await interaction.response.send_modal(EmbedModal(self.channel))


class EmbedCreator(commands.Cog):
    @commands.command(name="embed")
    async def embed_(self, ctx):
        """Crée un embed personnalisé"""
        if not can_embed(ctx.author):
            raise UserError("Tu n'as pas le droit de créer des embeds (le créateur du serveur règle ça avec `/setup`).")
        await ctx.send(embed=embed("✨ Créateur d'embed", "Clique sur le bouton pour remplir le formulaire."),
                       view=Launcher(ctx.author.id, ctx.channel))

    @commands.slash_command(name="embed", description="Créer un embed personnalisé")
    async def slash_embed(self, ctx, salon: discord.Option(discord.TextChannel, "Salon d'envoi (défaut : ici)",
                                                          required=False, default=None)):
        if not can_embed(ctx.author):
            raise UserError("Tu n'as pas le droit de créer des embeds (le créateur du serveur règle ça avec `/setup`).")
        await ctx.send_modal(EmbedModal(salon or ctx.channel))


def setup(bot):
    bot.add_cog(EmbedCreator())
