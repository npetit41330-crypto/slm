import discord
from discord.ext import commands

from utils import database, settings
from utils.helpers import OwnedView, UserError, embed, user_name
from utils.loans import accept_offer, repayment


class Myrequest(commands.Cog):
    @commands.slash_command(description="Voir tes demandes et accepter une offre")
    async def myrequest(
        self, ctx,
        request_id: discord.Option(int, "Numéro de la demande", required=False, default=None),
    ):
        m = settings.money(ctx.guild.id)
        if request_id is None:
            rows = database.query("SELECT * FROM loan_requests WHERE guild_id = ? AND borrower_id = ? "
                                  "AND status = 'open'", ctx.guild.id, ctx.author.id)
            if not rows:
                raise UserError("Tu n'as aucune demande ouverte.")
            if len(rows) > 1:
                lines = [f"**#{r['request_id']}** : {m(r['amount'])}" for r in rows]
                return await ctx.respond(embed=embed("💼 Tes demandes", "\n".join(lines) +
                                                     "\n\nDétail : `/myrequest request_id:`"), ephemeral=True)
            request_id = rows[0]["request_id"]
        rows = database.query(
            "SELECT o.*, r.amount FROM loan_offers o JOIN loan_requests r USING (request_id) "
            "WHERE o.request_id = ? AND r.borrower_id = ? AND r.guild_id = ? AND r.status = 'open' "
            "ORDER BY interest_rate LIMIT 10", request_id, ctx.author.id, ctx.guild.id)
        if not rows:
            raise UserError("Aucune offre pour cette demande (ou elle n'est pas à toi).")
        await ctx.defer(ephemeral=True)
        lines, options = [], []
        for o in rows:
            name = await user_name(ctx.bot, o["lender_id"])
            total = m(repayment(o["amount"], o["interest_rate"]))
            summary = f"{o['interest_rate']:.1%} • {o['duration_days']} j • à rendre {total}"
            lines.append(f"**Offre #{o['offer_id']}** — {name} : {summary}")
            options.append(discord.SelectOption(label=f"Offre #{o['offer_id']}", value=str(o["offer_id"]),
                                                description=summary[:100]))
        view = OwnedView(ctx.author.id)
        select = discord.ui.Select(placeholder="✅ Accepter une offre...", options=options)

        async def accept(interaction):
            text = accept_offer(ctx.guild.id, m, int(select.values[0]), interaction.user.id)
            await interaction.response.send_message(embed=embed(description=text))

        select.callback = accept
        view.add_item(select)
        await ctx.respond(embed=embed(f"📋 Offres pour #{request_id}", "\n".join(lines)), view=view, ephemeral=True)


def setup(bot):
    bot.add_cog(Myrequest())
