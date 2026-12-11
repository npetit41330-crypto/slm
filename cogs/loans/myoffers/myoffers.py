from discord.ext import commands

from utils import database, settings
from utils.helpers import UserError, embed, user_name


class Myoffers(commands.Cog):
    @commands.slash_command(description="Voir les offres que tu as faites")
    async def myoffers(self, ctx):
        m = settings.money(ctx.guild.id)
        rows = database.query(
            "SELECT o.*, r.amount, r.borrower_id, r.status FROM loan_offers o JOIN loan_requests r "
            "USING (request_id) WHERE o.lender_id = ? AND r.guild_id = ? ORDER BY o.created_at DESC LIMIT 10",
            ctx.author.id, ctx.guild.id)
        if not rows:
            raise UserError("Tu n'as fait aucune offre.")
        await ctx.defer(ephemeral=True)
        lines = [f"{'🟢 En attente' if o['status'] == 'open' else '✅ Acceptée'} • **#{o['offer_id']}** pour "
                 f"{await user_name(ctx.bot, o['borrower_id'])} : {m(o['amount'])} à "
                 f"{o['interest_rate']:.1%} sur {o['duration_days']} j" for o in rows]
        await ctx.respond(embed=embed("💼 Tes offres", "\n".join(lines)), ephemeral=True)


def setup(bot):
    bot.add_cog(Myoffers())
