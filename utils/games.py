"""Mise et résultat communs aux jeux d'argent."""
from datetime import datetime, timezone

import discord

from utils import database
from utils.config import DAILY_LIMITS
from utils.helpers import UserError, embed, parse_amount


def place_bet(guild_id, user_id, m, game, text, minimum):
    """Vérifie tout, puis débite la mise et compte la partie. Retourne (mise, « 2/8 »)."""
    with database.account(guild_id, user_id) as acc:
        bet = parse_amount(text, acc["wallet"])
        if bet < minimum:
            raise UserError(f"Mise minimum : {m(minimum)}.")
        if bet > acc["wallet"]:
            raise UserError(f"Tu n'as que {m(acc['wallet'])}.")
        today = f"{datetime.now(timezone.utc):%Y-%m-%d}"
        plays = acc["inventory"].get("game_plays", {})
        if plays.get("last_reset") != today:
            plays = {"last_reset": today}
        limit = DAILY_LIMITS[game]
        if plays.get(game, 0) >= limit:
            raise UserError(f"Limite atteinte ({limit}/{limit}). Reviens après 00:00 UTC.")
        plays[game] = plays.get(game, 0) + 1
        acc["inventory"]["game_plays"] = plays
        acc["wallet"] -= bet
        acc["games_played"] += 1
    return bet, f"{plays[game]}/{limit} aujourd'hui"


def settle(guild_id, user_id, m, bet, won, title, text, info):
    """Crédite `won` (0 = perdu, bet = remboursé) et construit le résultat."""
    with database.account(guild_id, user_id) as acc:
        acc["wallet"] += won
    if won > bet:
        outcome, color = f"🎉 **Gagné : +{m(won)}**", discord.Color.green()
    elif won == bet:
        outcome, color = f"🤝 **Égalité** : mise rendue ({m(won)})", discord.Color.gold()
    else:
        outcome, color = f"😔 **Perdu : {m(bet)}**", discord.Color.red()
    message = embed(title, f"{text}\n\n{outcome}", color)
    message.set_footer(text=f"Solde : {m(acc['wallet'])} • {info}")
    return message
