import random

from discord.ext import commands

from utils.helpers import embed

ANSWERS = ["Oui, sans aucun doute.", "Très probablement.", "Tout indique que oui.", "Demande plus tard.",
           "Impossible à dire.", "Je ne préfère pas répondre.", "N'y compte pas.", "Ma réponse est non.",
           "Très improbable."]


class Eightball(commands.Cog):
    @commands.command(name="8ball", aliases=["eightball", "boule"])
    async def eightball(self, ctx, *, question: str):
        """Pose une question à la boule magique"""
        await ctx.send(embed=embed("🎱 Boule magique", f"**{question[:200]}**\n{random.choice(ANSWERS)}"))


def setup(bot):
    bot.add_cog(Eightball())
