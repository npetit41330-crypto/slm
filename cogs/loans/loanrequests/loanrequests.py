import discord
from discord.ext import commands

from utils import database, settings
from utils.helpers import UserError, embed, user_name


class Loanrequests(commands.Cog):
    @commands.slash_command(description="Voir les demandes de prêt ouvertes")
    async def loanrequests(self, ctx):
        m = settings.money(ctx.guild.id)
        rows = database.query(
            "SELECT r.*, (SELECT COUNT(*) FROM loan_offers o WHERE o.request_id = r.request_id) AS offers "
            "FROM loan_requests r WHERE guild_id = ? AND status = 'open' ORDER BY created_at DESC LIMIT 10",
            ctx.guild.id)
        if not rows:
            raise UserError("Aucune demande ouverte.")
        await ctx.defer()
        lines = []
        for r in rows:
            reason = f"\n*{discord.utils.escape_markdown(r['reason'][:200])}*" if r["reason"] else ""
            lines.append(f"**#{r['request_id']}** — {await user_name(ctx.bot, r['borrower_id'])} : "
                         f"{m(r['amount'])} ({r['offers']} offre(s)){reason}")
        await ctx.respond(embed=embed("💼 Demandes ouvertes", "\n".join(lines)))


def setup(bot):
    bot.add_cog(Loanrequests())
