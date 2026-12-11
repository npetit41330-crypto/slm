import discord
from discord.ext import commands

from utils import database, settings
from utils.helpers import OwnedView, UserError, embed
from utils.prestige import describe, do_prestige, requirement


class Confirm(OwnedView):
    def __init__(self, guild_id, owner_id, m, target):
        super().__init__(owner_id, timeout=60)
        self.guild_id, self.m, self.target = guild_id, m, target

    @discord.ui.button(label="Confirmer", style=discord.ButtonStyle.success, emoji="⭐")
    async def confirm(self, button, interaction):
        with database.account(self.guild_id, self.owner_id) as acc:
            do_prestige(acc, self.target, self.m)
        self.stop()
        await interaction.response.edit_message(view=None, embed=embed(
            f"🎉 Prestige {self.target} !", describe(self.target, self.m), discord.Color.green()))

    @discord.ui.button(label="Annuler", style=discord.ButtonStyle.danger)
    async def cancel(self, button, interaction):
        self.stop()
        await interaction.response.edit_message(embed=embed("❌ Prestige annulé.", color=discord.Color.red()),
                                                view=None)


class Prestige(commands.Cog):
    @commands.command(aliases=["prst"])
    async def prestige(self, ctx):
        """Repartir de zéro avec des bonus"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            pass
        needed, total = requirement(acc["prestige"]), acc["wallet"] + acc["bank"]
        if total < needed:
            raise UserError(f"Il faut {m(needed)}, il te manque {m(needed - total)}.")
        target = acc["prestige"] + 1
        message = embed(f"⭐ Passer Prestige {target} ?", "⚠️ Argent, objets, pets, améliorations de banque et "
                        "statistiques seront **remis à zéro**.", discord.Color.gold())
        message.add_field(name="Tu obtiendras", value=describe(target, m))
        await ctx.send(embed=message, view=Confirm(ctx.guild.id, ctx.author.id, m, target))


def setup(bot):
    bot.add_cog(Prestige())
