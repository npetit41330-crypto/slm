from discord.ext import commands

from utils.helpers import UserError
from utils.moderation import staff_only


class Slowmode(commands.Cog):
    @commands.command(aliases=["slow"])
    @staff_only()
    async def slowmode(self, ctx, secondes: int):
        """Mode lent du salon (0 pour l'enlever, 21600 max)"""
        if not 0 <= secondes <= 21600:
            raise UserError("Choisis un nombre de secondes entre 0 et 21600.")
        await ctx.channel.edit(slowmode_delay=secondes)
        await ctx.send(f"🐌 Mode lent : {secondes} s." if secondes else "🐇 Mode lent désactivé.")


def setup(bot):
    bot.add_cog(Slowmode())
