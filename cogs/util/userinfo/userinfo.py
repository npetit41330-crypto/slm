import discord
from discord.ext import commands

from utils.helpers import embed, ts


class Userinfo(commands.Cog):
    @commands.command(aliases=["ui", "whois"])
    async def userinfo(self, ctx, membre: discord.Member = None):
        """Infos sur un membre"""
        user = membre or ctx.author
        message = embed(f"👤 {user.display_name}", color=user.color if user.color.value else None)
        message.set_thumbnail(url=user.display_avatar.url)
        message.add_field(name="Compte créé", value=ts(user.created_at))
        message.add_field(name="A rejoint", value=ts(user.joined_at) if user.joined_at else "?")
        roles = [r.mention for r in reversed(user.roles) if not r.is_default()]
        message.add_field(name=f"Rôles ({len(roles)})", value=" ".join(roles[:15]) or "Aucun", inline=False)
        message.set_footer(text=f"ID : {user.id}")
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Userinfo())
