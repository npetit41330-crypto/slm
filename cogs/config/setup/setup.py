import discord
from discord.ext import commands

from utils import settings
from utils.helpers import OwnedView, UserError, embed, reply_error


class SetupView(OwnedView):
    """Visible par tous, mais seul le créateur du serveur qui a lancé /setup peut l'utiliser."""

    def __init__(self, guild_id, owner_id):
        super().__init__(owner_id, timeout=300)
        self.guild_id = guild_id

    async def interaction_check(self, interaction):
        if interaction.user.id != interaction.guild.owner_id:
            await reply_error(interaction, UserError("Seul le créateur du serveur peut utiliser ce menu."))
            return False
        return await super().interaction_check(interaction)

    def page(self):
        data = settings.guild(self.guild_id)
        show = lambda role_id: f"<@&{role_id}>" if role_id else "*non défini*"  # noqa: E731
        message = embed("⚙️ Configuration du serveur", "Choisis les rôles avec les menus ci-dessous.")
        message.add_field(name="🛡️ Rôle admin (modération, `&menu`)", value=show(data["admin_role_id"]), inline=False)
        message.add_field(name="✨ Rôle créateur d'embeds", value=show(data["embed_role_id"]), inline=False)
        return message

    async def choose(self, interaction, select, field):
        role = select.values[0]
        if role.is_default():
            raise UserError("Choisis un autre rôle que @everyone.")
        settings.set_guild(self.guild_id, **{field: role.id})
        await interaction.response.edit_message(embed=self.page(), view=self)

    @discord.ui.role_select(placeholder="🛡️ Rôle admin", row=0)
    async def admin(self, select, interaction):
        await self.choose(interaction, select, "admin_role_id")

    @discord.ui.role_select(placeholder="✨ Rôle créateur d'embeds", row=1)
    async def creator(self, select, interaction):
        await self.choose(interaction, select, "embed_role_id")

    @discord.ui.button(label="Retirer le rôle admin", style=discord.ButtonStyle.secondary, row=2)
    async def clear_admin(self, button, interaction):
        settings.set_guild(self.guild_id, admin_role_id=None)
        await interaction.response.edit_message(embed=self.page(), view=self)

    @discord.ui.button(label="Retirer le rôle embeds", style=discord.ButtonStyle.secondary, row=2)
    async def clear_embed(self, button, interaction):
        settings.set_guild(self.guild_id, embed_role_id=None)
        await interaction.response.edit_message(embed=self.page(), view=self)

    @discord.ui.button(label="Terminé", style=discord.ButtonStyle.success, emoji="✅", row=2)
    async def finish(self, button, interaction):
        self.stop()
        await interaction.response.edit_message(embed=self.page(), view=None)


class Setup(commands.Cog):
    @commands.slash_command(name="setup", description="Choisir le rôle admin et le rôle créateur d'embeds")
    async def setup_(self, ctx):
        if ctx.author.id != ctx.guild.owner_id:
            raise UserError("Seul le créateur du serveur peut utiliser `/setup`.")
        view = SetupView(ctx.guild.id, ctx.author.id)
        await ctx.respond(embed=view.page(), view=view)


def setup(bot):
    bot.add_cog(Setup())
