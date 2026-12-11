import random

import discord
from discord.ext import commands

from utils import database, settings
from utils.config import prestige_bonus
from utils.economy import gain, result, start_cooldown
from utils.helpers import active_until, pay_fine

CRIMES = ["Tu as braqué une banque.", "Tu as cambriolé un casino.", "Tu as hacké un distributeur."]


class Crime(commands.Cog):
    @commands.command()
    async def crime(self, ctx):
        """Commettre un crime (toutes les 2h)"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            start_cooldown(acc, "crime")
            inventory = acc["inventory"]
            chance = 0.7 if "lockpick" in inventory else 0.5
            if active_until(inventory, "crime_boost"):
                chance = 0.9
            success = random.random() < chance
            if success:
                amount, details = gain(acc, random.randint(3000, 10_000), "crime",
                                       1 + prestige_bonus(acc["prestige"])["crime"])
            else:
                amount = random.randint(1000, 3000)
                details = []
                if "voiture" in inventory:
                    amount //= 2
                    details = ["🚗 Amende /2"]
                pay_fine(acc, amount)
        if success:
            message = result(m, "🎭 Crime réussi", f"{random.choice(CRIMES)}\n**+{m(amount)}**", acc, details)
        else:
            message = result(m, "🚔 Crime raté", f"La police t'a attrapé.\n**-{m(amount)}**", acc, details,
                             discord.Color.red())
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Crime())
