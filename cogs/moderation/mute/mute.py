import discord
from discord.ext import commands

from utils.moderation import check_target, parse_duration, staff_only


class Mute(commands.Cog):
    @commands.command()
    @staff_only()
    async def mute(self, ctx, membre: discord.Member, duree: str, *, raison: str = None):
        """Rend muet un membre (ex : 10m, 2h, 1d — 28 jours max)"""
        check_target(ctx, membre)
        await membre.timeout_for(parse_duration(duree), reason=raison or f"Mute par {ctx.author}")
        await ctx.send(f"🔇 {membre.mention} est muet pendant {duree}.")

    @commands.command()
    @staff_only()
    async def unmute(self, ctx, membre: discord.Member):
        """Rend la parole à un membre"""
        await membre.remove_timeout()
        # Ancien système : rôle « Muted » créé par l'ancienne version du bot.
        old_role = discord.utils.get(ctx.guild.roles, name="Muted")
        if old_role in membre.roles:
            await membre.remove_roles(old_role)
        await ctx.send(f"🔊 {membre.mention} peut de nouveau parler.")


def setup(bot):
    bot.add_cog(Mute())
