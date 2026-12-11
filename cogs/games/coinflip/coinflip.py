import random

from discord.ext import commands

from utils import settings
from utils.games import place_bet, settle
from utils.helpers import UserError

SIDES = {"pile": "pile", "p": "pile", "tails": "pile", "face": "face", "f": "face", "heads": "face"}


class Coinflip(commands.Cog):
    @commands.command(aliases=["cf", "pile"])
    async def coinflip(self, ctx, mise: str, choix: str):
        """Pile ou face (20 par jour)"""
        m = settings.money(ctx.guild.id)
        side = SIDES.get(choix.lower())
        if side is None:
            raise UserError("Choix : `pile` ou `face`.")
        bet, info = place_bet(ctx.guild.id, ctx.author.id, m, "coinflip", mise, 50)
        flip = random.choice(["pile", "face"])
        await ctx.send(embed=settle(ctx.guild.id, ctx.author.id, m, bet, bet * 2 if flip == side else 0,
                                    "🪙 Pile ou Face", f"Ton choix : **{side}**\nRésultat : **{flip}**", info))


def setup(bot):
    bot.add_cog(Coinflip())
