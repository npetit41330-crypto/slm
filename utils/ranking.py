"""Classements d'un serveur."""
from utils import database
from utils.helpers import user_name


async def ranking(bot, guild_id, column, render, limit=5):
    """`column` vient uniquement du code, jamais d'un utilisateur."""
    rows = database.query(f"SELECT user_id, {column} AS value FROM accounts WHERE guild_id = ? AND {column} > 0 "
                          f"ORDER BY value DESC LIMIT ?", guild_id, limit)
    medals = ["🥇", "🥈", "🥉"]
    return [f"{medals[i] if i < 3 else f'`#{i + 1}`'} **{await user_name(bot, r['user_id'])}** — {render(r['value'])}"
            for i, r in enumerate(rows)]


def totals(guild_id):
    return database.query("SELECT COUNT(*) FILTER (WHERE wallet + bank > 0) AS players, "
                          "COALESCE(SUM(wallet + bank), 0) AS money, "
                          "COALESCE(SUM(games_played), 0) AS games FROM accounts WHERE guild_id = ?", guild_id)[0]
