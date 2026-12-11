from discord.ext import commands

from utils import database, settings
from utils.economy import gain, result, start_cooldown


class Weekly(commands.Cog):
    @commands.command(aliases=["wkly"])
    async def weekly(self, ctx):
        """Récompense hebdomadaire"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            start_cooldown(acc, "weekly")
            amount, details = gain(acc, 50_000, "weekly")
        await ctx.send(embed=result(m, "🎊 Récompense hebdomadaire", f"**+{m(amount)}**", acc, details))


def setup(bot):
    bot.add_cog(Weekly())
