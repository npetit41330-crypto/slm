import discord
from discord.ext import commands

from utils import database, settings
from utils.config import get_bank_upgrade_info
from utils.helpers import UserError, embed
from utils.shop import bank_level, pay


class Upgradebank(commands.Cog):
    @commands.command(aliases=["upbank"])
    async def upgradebank(self, ctx, nombre: str = "1"):
        """Agrandir la banque : &upgradebank 5 ou max"""
        m = settings.money(ctx.guild.id)
        if nombre.lower() == "max":
            wanted = 100
        elif nombre.isdecimal() and 1 <= int(nombre) <= 100:
            wanted = int(nombre)
        else:
            raise UserError("Nombre de 1 à 100, ou `max`.")
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            level, old_limit, spent, done = bank_level(acc), acc["bank_limit"], 0, 0
            for _ in range(wanted):
                step = get_bank_upgrade_info(level + done)
                if acc["wallet"] < step["price"]:
                    break
                pay(acc, step["price"], m)
                acc["bank_limit"] += step["upgrade_amount"]
                spent += step["price"]
                done += 1
            if not done:
                price = get_bank_upgrade_info(level)["price"]
                raise UserError(f"Prochaine amélioration : {m(price)}, tu as {m(acc['wallet'])}.")
        await ctx.send(embed=embed(
            "✅ Banque agrandie",
            f"{done} niveau(x) pour **{m(spent)}**\nLimite : {m(old_limit)} → **{m(acc['bank_limit'])}**\n"
            f"Niveau {level + done} • suivant : {m(get_bank_upgrade_info(level + done)['price'])}",
            discord.Color.green()))


def setup(bot):
    bot.add_cog(Upgradebank())
