import discord
from discord.ext import commands

from utils import database, settings
from utils.config import RANKS, SHOP_ITEMS
from utils.helpers import embed


class Stats(commands.Cog):
    @commands.command()
    async def stats(self, ctx, membre: discord.Member = None):
        """Statistiques d'un joueur"""
        m = settings.money(ctx.guild.id)
        user = membre or ctx.author
        with database.account(ctx.guild.id, user.id) as acc:
            pass
        total = acc["wallet"] + acc["bank"]
        rank = next((name for name, need in reversed(RANKS) if total >= need), RANKS[0][0])
        items = sum(1 for k, v in acc["inventory"].items() if k in SHOP_ITEMS and v is True)
        message = embed(f"📊 {user.display_name}")
        message.set_thumbnail(url=user.display_avatar.url)
        message.add_field(name="💰 Finances", value=f"Total : {m(total)}\nPortefeuille : {m(acc['wallet'])}\n"
                                                   f"Banque : {m(acc['bank'])}")
        message.add_field(name="🏆 Progression", value=f"Prestige : {acc['prestige']}\nRang : {rank}\n"
                                                      f"Série : {acc['daily_streak']} j")
        message.add_field(name="🎒 Collection", value=f"Objets : {items}\nPets : {len(acc['pets'])}")
        message.add_field(name="📈 Activité", value=f"Gagné : {m(acc['total_earned'])}\n"
                                                   f"Dépensé : {m(acc['total_spent'])}\n"
                                                   f"Parties : {acc['games_played']}")
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Stats())
