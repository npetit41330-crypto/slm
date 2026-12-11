from datetime import datetime

from discord.ext import commands

from utils import database, settings
from utils.helpers import UserError, embed, ts, user_name
from utils.loans import repayment


class Myloans(commands.Cog):
    @commands.slash_command(description="Voir tes prêts en cours")
    async def myloans(self, ctx):
        m = settings.money(ctx.guild.id)
        rows = database.query("SELECT * FROM active_loans WHERE guild_id = ? AND status = 'active' "
                              "AND ? IN (borrower_id, lender_id) ORDER BY due_date LIMIT 20",
                              ctx.guild.id, ctx.author.id)
        if not rows:
            raise UserError("Aucun prêt en cours.")
        await ctx.defer(ephemeral=True)
        lines = []
        for loan in rows:
            mine = loan["borrower_id"] == ctx.author.id
            other = await user_name(ctx.bot, loan["lender_id" if mine else "borrower_id"])
            lines.append(f"{'📥 Tu dois' if mine else '📤 On te doit'} **#{loan['loan_id']}** : "
                         f"{m(repayment(loan['amount'], loan['interest_rate']))} • {other} • "
                         f"échéance {ts(datetime.fromisoformat(loan['due_date']))}")
        await ctx.respond(embed=embed("💼 Tes prêts", "\n".join(lines)), ephemeral=True)


def setup(bot):
    bot.add_cog(Myloans())
