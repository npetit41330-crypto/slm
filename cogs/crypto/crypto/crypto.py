import random
from datetime import datetime, timedelta

import discord
from discord.ext import commands

from utils import database, settings
from utils.config import CRYPTO, CRYPTO_PRESTIGE, prestige_bonus
from utils.helpers import UserError, embed, parse_amount, ts


class Crypto(commands.Cog):
    @commands.command(aliases=["invest"])
    async def crypto(self, ctx, montant: str):
        """Investir (Prestige 3, toutes les 6h)"""
        m = settings.money(ctx.guild.id)
        with database.account(ctx.guild.id, ctx.author.id) as acc:
            if acc["prestige"] < CRYPTO_PRESTIGE:
                raise UserError(f"La crypto demande le Prestige {CRYPTO_PRESTIGE}.")
            if acc["last_crypto"]:
                ready = datetime.fromisoformat(acc["last_crypto"]) + timedelta(hours=CRYPTO["hours"])
                if ready > datetime.now():
                    raise UserError(f"Prochain investissement {ts(ready)}.")
            amount = parse_amount(montant, min(acc["wallet"], CRYPTO["max"]))
            if not CRYPTO["min"] <= amount <= CRYPTO["max"]:
                raise UserError(f"Mise entre {m(CRYPTO['min'])} et {m(CRYPTO['max'])}.")
            if amount > acc["wallet"]:
                raise UserError(f"Tu n'as que {m(acc['wallet'])}.")
            boost = prestige_bonus(acc["prestige"])["crypto"]
            swing = CRYPTO["volatility"]
            change = (random.uniform(*CRYPTO["return"]) + random.uniform(-swing, swing)) * boost
            returned = max(0, amount + int(amount * change))
            acc["wallet"] += returned - amount
            acc["last_crypto"] = datetime.now().isoformat()
        won = returned > amount
        message = embed("📈 Profit !" if won else "📉 Perte", color=discord.Color.green() if won else discord.Color.red())
        message.add_field(name="Investi", value=m(amount))
        message.add_field(name="Variation", value=f"{max(change, -1):+.1%} (boost x{boost})")
        message.add_field(name="Retour", value=m(returned))
        message.set_footer(text=f"Solde : {m(acc['wallet'])}")
        await ctx.send(embed=message)


def setup(bot):
    bot.add_cog(Crypto())
