from discord.ext import commands

from utils.moderation import staff_only


class Lock(commands.Cog):
    @commands.command()
    @staff_only()
    async def lock(self, ctx):
        """Empêche @everyone d'écrire dans ce salon"""
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        await ctx.send("🔒 Salon verrouillé.", delete_after=3)

    @commands.command()
    @staff_only()
    async def unlock(self, ctx):
        """Rend ce salon à nouveau accessible en écriture"""
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
        await ctx.send("🔓 Salon déverrouillé.", delete_after=3)


def setup(bot):
    bot.add_cog(Lock())
