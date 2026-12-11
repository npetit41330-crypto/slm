import random

from discord.ext import commands

from utils import settings
from utils.games import place_bet, settle
from utils.helpers import UserError

NAMES = {"pierre": "pierre", "rock": "pierre", "🪨": "pierre", "feuille": "feuille", "paper": "feuille",
         "📄": "feuille", "ciseaux": "ciseaux", "scissors": "ciseaux", "✂️": "ciseaux"}
BEATS = {"pierre": "ciseaux", "feuille": "pierre", "ciseaux": "feuille"}


class Pfc(commands.Cog):
    @commands.command(aliases=["rps"])
    async def pfc(self, ctx, mise: str, choix: str):
        """Pierre, feuille, ciseaux (20 par jour)"""
        m = settings.money(ctx.guild.id)
        mine = NAMES.get(choix.lower())
        if mine is None:
            raise UserError("Choix : `pierre`, `feuille` ou `ciseaux`.")
        bet, info = place_bet(ctx.guild.id, ctx.author.id, m, "pfc", mise, 50)
        theirs = random.choice(list(BEATS))
        won = bet if mine == theirs else bet * 2 if BEATS[mine] == theirs else 0
        await ctx.send(embed=settle(ctx.guild.id, ctx.author.id, m, bet, won, "✊ Pierre Feuille Ciseaux",
                                    f"Toi : **{mine}**\nBot : **{theirs}**", info))


def setup(bot):
    bot.add_cog(Pfc())
