import random
from datetime import datetime

import discord
from discord.ext import commands

from utils import database, settings
from utils.config import ITEM_BONUSES, ROBS_PER_DAY, prestige_bonus
from utils.economy import result, robs_today
from utils.helpers import UserError, active_until, multiplier, pay_fine


class Rob(commands.Cog):
    @commands.command(aliases=["steal"])
    async def rob(self, ctx, membre: discord.Member):
        """Voler un joueur (3 fois par jour)"""
        m = settings.money(ctx.guild.id)
        if membre == ctx.author or membre.bot:
            raise UserError("Choisis un autre joueur (ni toi, ni un bot).")
        with database.accounts(ctx.guild.id, ctx.author.id, membre.id) as (thief, victim):
            count = robs_today(thief["inventory"])
            if count >= ROBS_PER_DAY:
                raise UserError(f"Limite atteinte : {ROBS_PER_DAY} vols par jour.")
            if victim["wallet"] < 2000:
                raise UserError(f"{membre.display_name} est trop pauvre pour être volé.")
            if any(active_until(victim["inventory"], e) for e in ("protection", "invisible")):
                raise UserError(f"{membre.display_name} est protégé contre le vol.")
            thief["inventory"]["rob_data"] = {"count": count + 1, "last_reset": f"{datetime.now():%Y-%m-%d}"}
            success = random.random() < 0.6
            details = []
            if success:
                cap = 25_000 if active_until(thief["inventory"], "rob_boost") else 10_000
                amount = random.randint(2000, max(2000, min(victim["wallet"], cap)))
                factor = 1 + prestige_bonus(thief["prestige"])["rob"]
                if "piscine" in thief["inventory"]:
                    factor *= 1 + ITEM_BONUSES["rob"]["piscine"]
                    details.append("🏊 +15%")
                if "coffre" in victim["inventory"]:
                    factor *= 0.5
                    details.append("🔒 Coffre de la victime")
                amount = min(int(amount * factor * multiplier(thief["inventory"])), victim["wallet"])
                victim["wallet"] -= amount
                thief["wallet"] += amount
            else:
                amount = random.randint(1000, 2500)
                pay_fine(thief, amount)
        left = f"\nVols restants aujourd'hui : {ROBS_PER_DAY - count - 1}"
        if success:
            message = result(m, "💰 Vol réussi", f"Tu as volé {membre.mention} : **+{m(amount)}**{left}",
                             thief, details)
        else:
            message = result(m, "🚨 Vol raté", f"Pris sur le fait : **-{m(amount)}**{left}", thief,
                             color=discord.Color.red())
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Rob())
