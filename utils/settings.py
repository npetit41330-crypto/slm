"""Réglages propres à chaque serveur : rôles, monnaie, et par commande (activée, couleur, image).

Mis en cache : le bot ne tourne qu'en une seule instance, et toute écriture passe par ici.
"""
from utils import database
from utils.config import format_money

GUILD_DEFAULTS = {"admin_role_id": None, "embed_role_id": None, "currency_name": "euros", "currency_icon": "€"}
COMMAND_FIELDS = ("enabled", "color", "image")
_guilds, _commands = {}, {}


def guild(guild_id):
    if guild_id not in _guilds:
        data = dict(GUILD_DEFAULTS)
        for row in database.query("SELECT * FROM guilds WHERE guild_id = ?", guild_id):
            data.update({k: row[k] for k in GUILD_DEFAULTS if row[k] is not None})
        _guilds[guild_id] = data
    return _guilds[guild_id]


def set_guild(guild_id, **fields):
    assert set(fields) <= set(GUILD_DEFAULTS), fields
    with database.tx() as conn:
        conn.execute("INSERT OR IGNORE INTO guilds (guild_id) VALUES (?)", (guild_id,))
        for column, value in fields.items():  # les noms de colonnes viennent du code, jamais de l'utilisateur
            conn.execute(f"UPDATE guilds SET {column} = ? WHERE guild_id = ?", (value, guild_id))
    _guilds.pop(guild_id, None)


def command(guild_id, name):
    key = (guild_id, name)
    if key not in _commands:
        rows = database.query("SELECT enabled, color, image FROM command_settings WHERE guild_id = ? AND command = ?",
                              guild_id, name)
        _commands[key] = dict(rows[0]) if rows else {"enabled": 1, "color": None, "image": None}
    return _commands[key]


def set_commands(guild_id, names, **fields):
    """Change des réglages pour une ou plusieurs commandes (None = valeur par défaut)."""
    assert set(fields) <= set(COMMAND_FIELDS), fields
    with database.tx() as conn:
        for name in names:
            conn.execute("INSERT OR IGNORE INTO command_settings (guild_id, command) VALUES (?, ?)", (guild_id, name))
            for column, value in fields.items():
                conn.execute(f"UPDATE command_settings SET {column} = ? WHERE guild_id = ? AND command = ?",
                             (value, guild_id, name))
            _commands.pop((guild_id, name), None)


def money(guild_id):
    """Fonction de formatage des montants avec l'icône de la monnaie de ce serveur."""
    icon = guild(guild_id)["currency_icon"]
    return lambda amount: format_money(amount, icon)
