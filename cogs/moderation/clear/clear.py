from discord.ext import commands

from utils.helpers import UserError
from utils.moderation import staff_only


class Clear(commands.Cog):
    @commands.command()
    @staff_only()
    async def clear(self, ctx, nombre: int):
        """Supprime les derniers messages (1 à 500)"""
        if not 1 <= nombre <= 500:
            raise UserError("Choisis un nombre entre 1 et 500.")
        deleted = await ctx.channel.purge(limit=nombre + 1)  # +1 : le message de la commande
        await ctx.send(f"✅ {len(deleted) - 1} message(s) supprimé(s).", delete_after=3)


def setup(bot):
    bot.add_cog(Clear())
