import discord
from discord.ext import commands

from utils import database, settings
from utils.config import CRYPTO, CRYPTO_PRESTIGE, PRESTIGE, prestige_bonus
from utils.helpers import embed


class Cryptoinfo(commands.Cog):
    @commands.command(aliases=["incrypto", "cryptostats", "cryptost"])
    async def cryptoinfo(self, ctx, membre: discord.Member = None):
        """Règles et boost crypto"""
        m = settings.money(ctx.guild.id)
        user = membre or ctx.author
        with database.account(ctx.guild.id, user.id) as acc:
            pass
        level = acc["prestige"]
        boost = prestige_bonus(level)["crypto"]
        low, high = CRYPTO["return"]
        swing = CRYPTO["volatility"]
        message = embed(f"📊 Crypto — {user.display_name}", color=discord.Color.gold())
        message.add_field(name="Statut", value="🔓 Débloquée" if level >= CRYPTO_PRESTIGE
                          else f"🔒 Prestige {CRYPTO_PRESTIGE} requis (actuel : {level})")
        message.add_field(name="Boost", value=f"x{boost}")
        message.add_field(name="Mise", value=f"{m(CRYPTO['min'])} à {m(CRYPTO['max'])}")
        message.add_field(name="Variation possible",
                          value=f"{max((low - swing) * boost, -1):+.0%} à {(high + swing) * boost:+.0%}")
        message.add_field(name="Délai", value=f"{CRYPTO['hours']}h")
        message.add_field(name="Boosts", inline=False, value="\n".join(
            f"{'✅' if level >= n else '🔒'} Prestige {n} : x{row[5]}"
            for n, row in PRESTIGE.items() if n >= CRYPTO_PRESTIGE))
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Cryptoinfo())
