import discord
from discord.ext import commands

from utils import database, settings
from utils.config import PETS
from utils.helpers import UserError, embed
from utils.shop import label


class Mypets(commands.Cog):
    @commands.command(aliases=["mesPets"])
    async def mypets(self, ctx, membre: discord.Member = None):
        """Voir des pets et leurs revenus"""
        m = settings.money(ctx.guild.id)
        user = membre or ctx.author
        with database.account(ctx.guild.id, user.id) as acc:
            pass
        names = [p["name"] for p in acc["pets"] if p["name"] in PETS]
        if not names:
            raise UserError(f"{user.display_name} n'a aucun pet (`&petshop`).")
        lines = [f"{PETS[n]['emoji']} {label(n)} — {m(PETS[n]['income'])}" for n in names]
        per_cycle = sum(PETS[n]["income"] for n in names)
        message = embed(f"🐾 Pets de {user.display_name}", "\n".join(lines))
        message.add_field(name="Par cycle (6h)", value=m(per_cycle))
        message.add_field(name="Par jour", value=m(per_cycle * 4))
        message.add_field(name="Valeur", value=m(sum(PETS[n]["price"] for n in names)))
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Mypets())
