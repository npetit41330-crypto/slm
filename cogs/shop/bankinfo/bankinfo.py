from discord.ext import commands

from utils import database, settings
from utils.config import get_bank_upgrade_info
from utils.helpers import embed
from utils.shop import bank_level


class Bankinfo(commands.Cog):
    @commands.command(aliases=["infobank"])
    async def bankinfo(self, ctx):
        """Voir les prochaines améliorations de banque"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            pass
        level = bank_level(acc)
        lines = []
        for i in range(level, level + 5):
            step = get_bank_upgrade_info(i)
            lines.append(f"Niveau {i + 1} : +{m(step['upgrade_amount'])} pour {m(step['price'])}")
        message = embed("🏦 Banque", f"Limite : **{m(acc['bank_limit'])}**\nNiveau : **{level}** "
                                    f"({get_bank_upgrade_info(level)['tier_name']})")
        message.add_field(name="Prochains niveaux", value="\n".join(lines))
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Bankinfo())
