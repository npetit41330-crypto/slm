from discord.ext import commands

from utils import database, settings
from utils.economy import result
from utils.helpers import UserError, parse_amount


class Deposit(commands.Cog):
    @commands.command(aliases=["dep"])
    async def deposit(self, ctx, montant: str):
        """Déposer à la banque"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            amount = parse_amount(montant, acc["wallet"])
            if amount > acc["wallet"]:
                raise UserError(f"Tu n'as que {m(acc['wallet'])}.")
            room = acc["bank_limit"] - acc["bank"]
            if room <= 0:
                raise UserError("Ta banque est pleine. Agrandis-la avec `&upgradebank`.")
            amount = min(amount, room)
            acc["wallet"] -= amount
            acc["bank"] += amount
        await ctx.send(embed=result(m, "🏦 Dépôt", f"**{m(amount)}** déposés.", acc))


def setup(bot):
    bot.add_cog(Deposit())
