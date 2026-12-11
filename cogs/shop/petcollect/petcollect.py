from datetime import datetime

import discord
from discord.ext import commands

from utils import database, settings
from utils.helpers import UserError, embed
from utils.shop import collect_pets


class Petcollect(commands.Cog):
    @commands.command(aliases=["petcol"])
    async def petcollect(self, ctx):
        """Récupérer l'argent des pets (30h maximum)"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            if not acc["pets"]:
                raise UserError("Tu n'as aucun pet (`&petshop`).")
            total, lines = collect_pets(acc, datetime.now(), m)
        if not total:
            raise UserError("Aucun pet n'a encore fini un cycle (`&cooldowns`).")
        await ctx.send(embed=embed(f"🐾 Collecte : +{m(total)}", "\n".join(lines), discord.Color.green()))


def setup(bot):
    bot.add_cog(Petcollect())
