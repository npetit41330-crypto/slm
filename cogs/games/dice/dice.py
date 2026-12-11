import random

from discord.ext import commands

from utils import settings
from utils.games import place_bet, settle
from utils.helpers import UserError

DICE_PAYOUTS = {2: 10, 3: 8, 4: 6, 5: 5, 6: 4, 7: 3, 8: 4, 9: 5, 10: 6, 11: 8, 12: 10}


class Dice(commands.Cog):
    @commands.command(aliases=["dés", "des"])
    async def dice(self, ctx, mise: str, total: int):
        """Devine le total de 2 dés (10 par jour)"""
        m = settings.money(ctx.guild.id)
        if total not in DICE_PAYOUTS:
            raise UserError("Le total doit être entre 2 et 12.")
        bet, info = place_bet(ctx.guild.id, ctx.author.id, m, "dice", mise, 100)
        first, second = random.randint(1, 6), random.randint(1, 6)
        won = bet * DICE_PAYOUTS[total] if first + second == total else 0
        await ctx.send(embed=settle(ctx.guild.id, ctx.author.id, m, bet, won, "🎲 Dés",
                                    f"**{first}** + **{second}** = **{first + second}**\nTon pari : **{total}**", info))


def setup(bot):
    bot.add_cog(Dice())
