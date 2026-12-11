import discord
from discord.ext import commands

from utils import database, settings
from utils.economy import result
from utils.helpers import UserError, parse_amount


class Give(commands.Cog):
    @commands.command(aliases=["pay"])
    async def give(self, ctx, membre: discord.Member, montant: str):
        """Donner de l'argent à un joueur"""
        m = settings.money(ctx.guild.id)
        if membre == ctx.author or membre.bot:
            raise UserError("Choisis un autre joueur (ni toi, ni un bot).")
        with database.accounts(ctx.guild.id, ctx.author.id, membre.id) as (giver, receiver):
            amount = parse_amount(montant, giver["wallet"])
            if amount > giver["wallet"]:
                raise UserError(f"Tu n'as que {m(giver['wallet'])}.")
            giver["wallet"] -= amount
            receiver["wallet"] += amount
        await ctx.send(embed=result(m, "💸 Don", f"{ctx.author.mention} a donné **{m(amount)}** à "
                                    f"{membre.mention}.", giver))


def setup(bot):
    bot.add_cog(Give())
