import random

from discord.ext import commands

from utils import settings
from utils.games import place_bet, settle
from utils.helpers import UserError

RED_NUMBERS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}


class Roulette(commands.Cog):
    @commands.command(aliases=["rlt"])
    async def roulette(self, ctx, mise: str, choix: str):
        """Roulette : rouge, noir, pair, impair ou 0-36 (5 par jour)"""
        m = settings.money(ctx.guild.id)
        choix = {"red": "rouge", "black": "noir"}.get(choix.lower(), choix.lower())
        exact = choix.isdecimal() and int(choix) <= 36
        if not exact and choix not in ("rouge", "noir", "pair", "impair"):
            raise UserError("Choix : `rouge`, `noir`, `pair`, `impair` ou un nombre de 0 à 36.")
        bet, info = place_bet(ctx.guild.id, ctx.author.id, m, "roulette", mise, 100)
        number = random.randint(0, 36)
        color = "🟢" if number == 0 else "🔴" if number in RED_NUMBERS else "⚫"
        if exact:
            factor = 35 if int(choix) == number else 0
        else:
            wins = number != 0 and {"rouge": number in RED_NUMBERS, "noir": number not in RED_NUMBERS,
                                    "pair": number % 2 == 0, "impair": number % 2 == 1}[choix]
            factor = 2 if wins else 0
        await ctx.send(embed=settle(ctx.guild.id, ctx.author.id, m, bet, bet * factor, "🎰 Roulette",
                                    f"Tirage : **{number}** {color}\nTon pari : **{choix}**", info))


def setup(bot):
    bot.add_cog(Roulette())
