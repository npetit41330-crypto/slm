"""Logique économique partagée par les commandes (délais, gains, résultat)."""
from datetime import datetime, timedelta

import discord

from utils.config import ITEM_BONUSES, SHOP_ITEMS
from utils.helpers import UserError, embed, multiplier, ts

# commande : (colonne en base, délai)
COOLDOWNS = {
    "work": ("last_work", timedelta(hours=1)),
    "crime": ("last_crime", timedelta(hours=2)),
    "beg": ("last_beg", timedelta(minutes=30)),
    "daily": ("last_daily", timedelta(hours=24)),
    "weekly": ("last_weekly", timedelta(days=7)),
}


def ready_at(acc, command):
    column, delay = COOLDOWNS[command]
    if acc[column]:
        moment = datetime.fromisoformat(acc[column]) + delay
        if moment > datetime.now():
            return moment
    return None


def start_cooldown(acc, command):
    moment = ready_at(acc, command)
    if moment:
        raise UserError(f"Patience ! Reviens {ts(moment)}.")
    acc[COOLDOWNS[command][0]] = datetime.now().isoformat()


def gain(acc, base, kind, factor=1.0, extra=0.0):
    """Applique objets, prestige et boost à un gain, le crédite. Retourne (montant, détails)."""
    inventory = acc["inventory"]
    bonus, details = extra, []
    for item, value in ITEM_BONUSES[kind].items():
        if item in inventory:
            bonus += value
            details.append(f"{SHOP_ITEMS[item]['emoji']} +{value:.0%}")
    if factor != 1:
        details.append(f"⭐ Prestige x{factor:g}")
    boost = multiplier(inventory)
    if boost > 1:
        details.append(f"🌪️ Boost x{boost}")
    amount = int(int(base * (1 + bonus)) * factor * boost)
    acc["wallet"] += amount
    acc["total_earned"] += amount
    return amount, details


def robs_today(inventory):
    data = inventory.get("rob_data", {})
    return data.get("count", 0) if data.get("last_reset") == f"{datetime.now():%Y-%m-%d}" else 0


def result(m, title, text, acc, details=(), color=None):
    """m = formateur de montants du serveur (settings.money(guild_id))."""
    message = embed(title, text, color or discord.Color.green())
    if details:
        message.add_field(name="Bonus", value=" • ".join(details), inline=False)
    message.set_footer(text=f"Portefeuille : {m(acc['wallet'])} | Banque : {m(acc['bank'])}")
    return message
