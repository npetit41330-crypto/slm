from datetime import datetime, timedelta

from discord.ext import commands

from utils import database, settings
from utils.config import prestige_bonus
from utils.economy import gain, result, start_cooldown


class Daily(commands.Cog):
    @commands.command(aliases=["dly"])
    async def daily(self, ctx):
        """Récompense quotidienne (série)"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            last = acc["last_daily"]
            start_cooldown(acc, "daily")
            recent = last and datetime.now() - datetime.fromisoformat(last) <= timedelta(hours=48)
            streak = acc["daily_streak"] + 1 if recent else 1
            acc["daily_streak"] = streak
            amount, details = gain(acc, 5000 + streak * 500, "daily", prestige_bonus(acc["prestige"])["daily"])
            series = streak * 1000 if streak >= 7 else 0
            acc["wallet"] += series
            acc["total_earned"] += series
        text = f"**+{m(amount)}**\n🔥 Série : {streak} jour(s)"
        if series:
            text += f"\n🎊 Bonus de série : **+{m(series)}**"
        await ctx.send(embed=result(m, "🎁 Récompense quotidienne", text, acc, details))


def setup(bot):
    bot.add_cog(Daily())
