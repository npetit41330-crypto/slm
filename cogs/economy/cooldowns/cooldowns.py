from datetime import datetime, timedelta

from discord.ext import commands

from utils import database
from utils.config import CRYPTO, CRYPTO_PRESTIGE, PET_COOLDOWN, ROBS_PER_DAY
from utils.economy import COOLDOWNS, ready_at, robs_today
from utils.helpers import embed, ts


class Cooldowns(commands.Cog):
    @commands.command(aliases=["cd"])
    async def cooldowns(self, ctx):
        """Voir tout ce qui est disponible"""
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            pass
        lines = []
        for name in COOLDOWNS:
            moment = ready_at(acc, name)
            lines.append(f"`&{name}` : {ts(moment) if moment else '✅ disponible'}")
        lines.append(f"`&rob` : {ROBS_PER_DAY - robs_today(acc['inventory'])}/{ROBS_PER_DAY} aujourd'hui")
        if acc["prestige"] >= CRYPTO_PRESTIGE:
            last = acc["last_crypto"]
            moment = datetime.fromisoformat(last) + timedelta(hours=CRYPTO["hours"]) if last else None
            ready = not moment or moment <= datetime.now()
            lines.append(f"`&crypto` : {'✅ disponible' if ready else ts(moment)}")
        if acc["pets"]:
            moments = [datetime.fromisoformat(p.get("last_collect") or p["bought_at"])
                       + timedelta(seconds=PET_COOLDOWN) for p in acc["pets"]]
            first = min(moments)
            lines.append(f"`&petcollect` : {'✅ disponible' if first <= datetime.now() else ts(first)}")
        await ctx.send(embed=embed(f"⏰ {ctx.author.display_name}", "\n".join(lines)))


def setup(bot):
    bot.add_cog(Cooldowns())
