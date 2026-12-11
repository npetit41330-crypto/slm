"""Accès SQLite. Toute modification d'argent passe par une transaction (tout ou rien).

Ne jamais faire de `await` à l'intérieur d'un bloc `with` : la base resterait verrouillée.
"""
import json
import os
import sqlite3
from contextlib import contextmanager

DB_FILE = "economy.db"

USER_COLUMNS = [
    "wallet", "bank", "bank_limit", "prestige", "rank_level", "inventory", "pets", "last_work", "last_crime",
    "last_beg", "last_daily", "last_weekly", "daily_streak", "achievements", "total_earned", "total_spent",
    "games_played", "crypto_unlocked", "last_crypto", "last_pet_collect"]
# Colonnes ajoutées après coup : (table, colonne, type). Ajout sans jamais toucher aux données existantes.
NEW_COLUMNS = [
    ("guilds", "embed_role_id", "INTEGER"), ("guilds", "currency_name", "TEXT"),
    ("guilds", "currency_icon", "TEXT"), ("loan_requests", "guild_id", "INTEGER"),
    ("active_loans", "guild_id", "INTEGER")]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY, wallet INTEGER DEFAULT 0, bank INTEGER DEFAULT 0,
    bank_limit INTEGER DEFAULT 10000, prestige INTEGER DEFAULT 0, rank_level INTEGER DEFAULT 0,
    inventory TEXT DEFAULT '{}', pets TEXT DEFAULT '[]', last_work TEXT, last_crime TEXT,
    last_beg TEXT, last_daily TEXT, last_weekly TEXT, daily_streak INTEGER DEFAULT 0,
    achievements TEXT DEFAULT '[]', total_earned INTEGER DEFAULT 0, total_spent INTEGER DEFAULT 0,
    games_played INTEGER DEFAULT 0, crypto_unlocked INTEGER DEFAULT 0, last_crypto TEXT,
    last_pet_collect TEXT);
CREATE TABLE IF NOT EXISTS accounts (
    guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, wallet INTEGER DEFAULT 0, bank INTEGER DEFAULT 0,
    bank_limit INTEGER DEFAULT 10000, prestige INTEGER DEFAULT 0, rank_level INTEGER DEFAULT 0,
    inventory TEXT DEFAULT '{}', pets TEXT DEFAULT '[]', last_work TEXT, last_crime TEXT,
    last_beg TEXT, last_daily TEXT, last_weekly TEXT, daily_streak INTEGER DEFAULT 0,
    achievements TEXT DEFAULT '[]', total_earned INTEGER DEFAULT 0, total_spent INTEGER DEFAULT 0,
    games_played INTEGER DEFAULT 0, crypto_unlocked INTEGER DEFAULT 0, last_crypto TEXT,
    last_pet_collect TEXT, PRIMARY KEY (guild_id, user_id));
CREATE TABLE IF NOT EXISTS command_settings (
    guild_id INTEGER NOT NULL, command TEXT NOT NULL, enabled INTEGER DEFAULT 1, color INTEGER, image TEXT,
    PRIMARY KEY (guild_id, command));
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS embeds (message_id INTEGER PRIMARY KEY, channel_id INTEGER, guild_id INTEGER, author_id INTEGER);
CREATE TABLE IF NOT EXISTS loan_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT, borrower_id INTEGER NOT NULL,
    amount INTEGER NOT NULL, reason TEXT, created_at TEXT NOT NULL, status TEXT DEFAULT 'open');
CREATE TABLE IF NOT EXISTS loan_offers (
    offer_id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER NOT NULL,
    lender_id INTEGER NOT NULL, interest_rate REAL NOT NULL, duration_days INTEGER NOT NULL,
    created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS active_loans (
    loan_id INTEGER PRIMARY KEY AUTOINCREMENT, borrower_id INTEGER NOT NULL,
    lender_id INTEGER NOT NULL, amount INTEGER NOT NULL, interest_rate REAL NOT NULL,
    duration_days INTEGER NOT NULL, due_date TEXT NOT NULL, created_at TEXT NOT NULL,
    status TEXT DEFAULT 'active');
CREATE TABLE IF NOT EXISTS guilds (guild_id INTEGER PRIMARY KEY, admin_role_id INTEGER);
CREATE TABLE IF NOT EXISTS warns_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
    moderator_id INTEGER NOT NULL, reason TEXT NOT NULL, date TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS privvoc (
    guild_id INTEGER, channel_id INTEGER, owner_id INTEGER, config TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS privvoc_config (
    guild_id INTEGER PRIMARY KEY, trigger_channel_id INTEGER NOT NULL, category_id INTEGER NOT NULL);
"""


def _connect():
    conn = sqlite3.connect(DB_FILE, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    backup = f"{DB_FILE}.avant-v2.bak"
    if os.path.exists(DB_FILE) and not os.path.exists(backup):
        source, target = sqlite3.connect(DB_FILE), sqlite3.connect(backup)
        source.backup(target)
        source.close()
        target.close()
    conn = _connect()
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    for table, column, kind in NEW_COLUMNS:
        if column not in {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
    conn.close()
    _import_old_warns()


def _import_old_warns():
    """L'ancien module de modération écrivait dans `warns` : on les recopie, sans rien supprimer."""
    with tx() as conn:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(warns)")}
        if "guild_id" not in columns:
            return
        conn.execute("INSERT INTO warns_new (guild_id, user_id, moderator_id, reason, date) "
                     "SELECT guild_id, user_id, moderator_id, reason, date FROM warns")
        conn.execute("ALTER TABLE warns RENAME TO warns_imported")


@contextmanager
def tx():
    conn = _connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def query(sql, *params):
    """Lecture seule (SELECT)."""
    conn = _connect()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def load(conn, guild_id, user_id):
    conn.execute("INSERT OR IGNORE INTO accounts (guild_id, user_id) VALUES (?, ?)", (guild_id, user_id))
    acc = dict(conn.execute("SELECT * FROM accounts WHERE guild_id = ? AND user_id = ?",
                            (guild_id, user_id)).fetchone())
    acc["inventory"] = json.loads(acc["inventory"] or "{}")
    acc["pets"] = json.loads(acc["pets"] or "[]")
    return acc


def save(conn, acc):
    columns = [c for c in acc if c not in ("guild_id", "user_id")]
    values = [json.dumps(acc[c]) if c in ("inventory", "pets") else acc[c] for c in columns]
    assignments = ", ".join(f"{c} = ?" for c in columns)
    conn.execute(f"UPDATE accounts SET {assignments} WHERE guild_id = ? AND user_id = ?",
                 (*values, acc["guild_id"], acc["user_id"]))


@contextmanager
def accounts(guild_id, *user_ids):
    """Charge des comptes (de CE serveur), puis les enregistre ensemble. Une exception annule tout."""
    with tx() as conn:
        loaded = [load(conn, guild_id, uid) for uid in user_ids]
        yield loaded
        for acc in loaded:
            save(conn, acc)


@contextmanager
def account(guild_id, user_id):
    with accounts(guild_id, user_id) as (acc,):
        yield acc


def import_legacy(guild_id):
    """Recopie les anciens comptes (une économie commune à tous les serveurs) dans CE serveur.
    Une seule fois. Retourne le nombre de comptes, ou None si c'était déjà fait."""
    with tx() as conn:
        if conn.execute("SELECT 1 FROM meta WHERE key = 'legacy_guild'").fetchone():
            return None
        old = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        columns = ", ".join(c for c in USER_COLUMNS if c in old)
        count = conn.execute(f"INSERT OR IGNORE INTO accounts (guild_id, user_id, {columns}) "
                             f"SELECT ?, user_id, {columns} FROM users", (guild_id,)).rowcount
        for table in ("loan_requests", "active_loans"):
            conn.execute(f"UPDATE {table} SET guild_id = ? WHERE guild_id IS NULL", (guild_id,))
        conn.execute("INSERT INTO meta (key, value) VALUES ('legacy_guild', ?)", (str(guild_id),))
    return count
