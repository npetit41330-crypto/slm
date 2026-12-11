from discord.ext import commands


class Ping(commands.Cog):
    @commands.command()
    async def ping(self, ctx):
        """Latence du bot"""
        await ctx.send(f"🏓 Pong ! {round(ctx.bot.latency * 1000)} ms")


def setup(bot):
    bot.add_cog(Ping())
