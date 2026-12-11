import discord
from discord.ext import commands

from utils import database, settings
from utils.helpers import embed
from utils.prestige import describe, requirement


class Prestigeinfo(commands.Cog):
    @commands.command(aliases=["pinfo"])
    async def prestigeinfo(self, ctx):
        """Progression et bonus de prestige"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            pass
        level, total = acc["prestige"], max(acc["wallet"] + acc["bank"], 0)
        needed = requirement(level)
        filled = min(20, int(20 * total / needed))
        message = embed(f"⭐ Prestige {level}", f"`{'█' * filled}{'░' * (20 - filled)}` "
                        f"{min(total / needed, 1):.0%}\n{m(total)} / {m(needed)}", discord.Color.gold())
        message.add_field(name="Bonus actuels", value=describe(level, m), inline=False)
        message.add_field(name=f"Au Prestige {level + 1}", value=describe(level + 1, m), inline=False)
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Prestigeinfo())
