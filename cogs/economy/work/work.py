import random

from discord.ext import commands

from utils import database, settings
from utils.config import prestige_bonus
from utils.economy import gain, result, start_cooldown
from utils.helpers import active_until

JOBS = ["💻 Tu as codé un site web.", "🍕 Tu as livré des pizzas.", "📺 Tu as fait un stream.",
        "🎨 Tu as créé des designs.", "🎮 Tu as testé des jeux.", "🍳 Tu as cuisiné pour un restaurant."]


class Work(commands.Cog):
    @commands.command()
    async def work(self, ctx):
        """Travailler (toutes les heures)"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            start_cooldown(acc, "work")
            potion = 0.5 if active_until(acc["inventory"], "work_boost") else 0
            amount, details = gain(acc, random.randint(1000, 3000), "work",
                                   1 + prestige_bonus(acc["prestige"])["work"], potion)
        if potion:
            details.insert(0, "💊 +50%")
        await ctx.send(embed=result(m, "💼 Travail", f"{random.choice(JOBS)}\n**+{m(amount)}**", acc, details))


def setup(bot):
    bot.add_cog(Work())
