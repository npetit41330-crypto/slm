import discord
from discord.ext import commands

from utils.helpers import embed


class Avatar(commands.Cog):
    @commands.command(aliases=["av", "pp"])
    async def avatar(self, ctx, membre: discord.Member = None):
        """Affiche l'avatar d'un membre en grand"""
        user = membre or ctx.author
        message = embed(f"🖼️ Avatar de {user.display_name}")
        message.set_image(url=user.display_avatar.replace(size=1024).url)
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Avatar())
