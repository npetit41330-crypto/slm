from datetime import datetime, timezone

import discord
from discord.ext import commands

from utils import database
from utils.helpers import UserError, embed, ts
from utils.moderation import staff_only


class Warn(commands.Cog):
    @commands.slash_command(name="warn", description="Avertir un membre")
    @staff_only()
    async def warn(self, ctx, member: discord.Member,
                   reason: discord.Option(str, description="Raison", max_length=300)):
        with database.tx() as conn:
            conn.execute("INSERT INTO warns_new (guild_id, user_id, moderator_id, reason, date) "
                         "VALUES (?, ?, ?, ?, ?)",
                         (ctx.guild.id, member.id, ctx.author.id, reason, datetime.now(timezone.utc).isoformat()))
        await ctx.respond(f"⚠️ {member.mention} a reçu un avertissement : {reason}", ephemeral=True)

    @commands.slash_command(name="warnlist", description="Afficher les avertissements d'un membre")
    @staff_only()
    async def warnlist(self, ctx, member: discord.Member):
        warns = database.query("SELECT id, moderator_id, reason, date FROM warns_new "
                               "WHERE guild_id = ? AND user_id = ? ORDER BY date DESC",
                               ctx.guild.id, member.id)
        if not warns:
            return await ctx.respond(f"✅ {member.mention} n'a aucun avertissement.", ephemeral=True)
        lines = [f"`#{w['id']}` {ts(datetime.fromisoformat(w['date']).replace(tzinfo=timezone.utc), 'd')} "
                 f"par <@{w['moderator_id']}> — {w['reason']}" for w in warns[:15]]
        message = embed(f"⚠️ Avertissements de {member.display_name}", "\n".join(lines), discord.Color.orange())
        message.set_footer(text=f"{len(warns)} au total" + (" (15 plus récents affichés)" if len(warns) > 15 else ""))
        await ctx.respond(embed=message, ephemeral=True)

    @commands.slash_command(name="warnremove", description="Supprimer un avertissement")
    @staff_only()
    async def warnremove(self, ctx, member: discord.Member, warn_id: int):
        with database.tx() as conn:
            removed = conn.execute("DELETE FROM warns_new WHERE id = ? AND guild_id = ? AND user_id = ?",
                                   (warn_id, ctx.guild.id, member.id)).rowcount
        if not removed:
            raise UserError(f"Aucun avertissement n°{warn_id} pour {member.mention}.")
        await ctx.respond(f"✅ Avertissement n°{warn_id} de {member.mention} supprimé.", ephemeral=True)


def setup(bot):
    bot.add_cog(Warn())
