import discord
from discord.ext import commands

from utils import database, settings
from utils.config import RANKS
from utils.helpers import embed


class Balance(commands.Cog):
    @commands.command(aliases=["bal", "money"])
    async def balance(self, ctx, membre: discord.Member = None):
        """Voir ton argent et ton rang"""
        m = settings.money(ctx.guild.id)
        user = membre or ctx.author
        with database.account(ctx.guild.id, user.id) as acc:
            pass
        total = acc["wallet"] + acc["bank"]
        level = max((i for i, (_, need) in enumerate(RANKS) if total >= need), default=0)
        message = embed(f"💰 {user.display_name}", color=discord.Color.gold())
        message.set_thumbnail(url=user.display_avatar.url)
        message.add_field(name="💵 Portefeuille", value=m(acc["wallet"]))
        message.add_field(name="🏦 Banque", value=f"{m(acc['bank'])} / {m(acc['bank_limit'])}")
        message.add_field(name="💎 Total", value=m(total))
        message.add_field(name="🏆 Rang", value=RANKS[level][0])
        message.add_field(name="⭐ Prestige", value=str(acc["prestige"]))
        if level + 1 < len(RANKS):
            name, need = RANKS[level + 1]
            message.add_field(name="📊 Prochain rang", inline=False,
                              value=f"{name} : encore {m(need - total)} ({max(total, 0) / need:.0%})")
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Balance())
