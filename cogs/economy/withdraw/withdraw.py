from discord.ext import commands

from utils import database, settings
from utils.economy import result
from utils.helpers import UserError, parse_amount


class Withdraw(commands.Cog):
    @commands.command(aliases=["with"])
    async def withdraw(self, ctx, montant: str):
        """Retirer de la banque"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            if acc["bank"] < 0:
                raise UserError(f"Retrait bloqué : ta banque est à {m(acc['bank'])}.")
            amount = parse_amount(montant, acc["bank"])
            if amount > acc["bank"]:
                raise UserError(f"Ta banque contient {m(acc['bank'])}.")
            acc["bank"] -= amount
            acc["wallet"] += amount
        await ctx.send(embed=result(m, "💸 Retrait", f"**{m(amount)}** retirés.", acc))


def setup(bot):
    bot.add_cog(Withdraw())
