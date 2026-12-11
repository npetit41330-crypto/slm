from discord.ext import commands

from utils.helpers import UserError, embed

NUMBERS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]


class Poll(commands.Cog):
    @commands.command(aliases=["sondage"])
    async def poll(self, ctx, *, texte: str):
        """Sondage : &poll Question | choix 1 | choix 2 (sans choix : 👍/👎)"""
        question, *choices = [part.strip() for part in texte.split("|") if part.strip()]
        if len(choices) == 1 or len(choices) > len(NUMBERS):
            raise UserError(f"Mets entre 2 et {len(NUMBERS)} choix séparés par `|`, ou aucun pour un oui/non.")
        emojis = NUMBERS[:len(choices)] if choices else ["👍", "👎"]
        lines = [f"{e} {c}" for e, c in zip(emojis, choices)]
        message = await ctx.send(embed=embed(f"📊 {question[:250]}", "\n".join(lines) or None))
        for emoji in emojis:
            await message.add_reaction(emoji)


def setup(bot):
    bot.add_cog(Poll())
