"""Logique des prêts entre joueurs, séparée par serveur (m = formateur de montants du serveur)."""
from datetime import datetime, timedelta

import discord
from discord.ext import commands

from utils import database
from utils.helpers import UserError, ts

MAX_OPEN = 3  # demandes ouvertes, et prêts en cours, par emprunteur


def repayment(amount, rate):
    return int(amount * (1 + rate))


def _count(conn, table, guild_id, user_id, status):
    return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE guild_id = ? AND borrower_id = ? AND status = ?",
                        (guild_id, user_id, status)).fetchone()[0]


def create_request(guild_id, borrower_id, amount, reason):
    with database.tx() as conn:
        if _count(conn, "loan_requests", guild_id, borrower_id, "open") >= MAX_OPEN:
            raise UserError(f"Tu as déjà {MAX_OPEN} demandes ouvertes.")
        if _count(conn, "active_loans", guild_id, borrower_id, "active") >= MAX_OPEN:
            raise UserError(f"Tu as déjà {MAX_OPEN} prêts en cours.")
        return conn.execute("INSERT INTO loan_requests (guild_id, borrower_id, amount, reason, created_at) "
                            "VALUES (?, ?, ?, ?, ?)",
                            (guild_id, borrower_id, amount, reason, datetime.now().isoformat())).lastrowid


def create_offer(guild_id, m, request_id, lender_id, rate_percent, days):
    with database.tx() as conn:
        request = conn.execute("SELECT * FROM loan_requests WHERE request_id = ? AND guild_id = ? AND status = 'open'",
                               (request_id, guild_id)).fetchone()
        if request is None:
            raise UserError("Demande introuvable ou fermée.")
        if request["borrower_id"] == lender_id:
            raise UserError("Tu ne peux pas répondre à ta propre demande.")
        if database.load(conn, guild_id, lender_id)["wallet"] < request["amount"]:
            raise UserError(f"Il faut {m(request['amount'])} dans ton portefeuille.")
        if conn.execute("SELECT 1 FROM loan_offers WHERE request_id = ? AND lender_id = ?",
                        (request_id, lender_id)).fetchone():
            raise UserError("Tu as déjà fait une offre sur cette demande.")
        return conn.execute("INSERT INTO loan_offers (request_id, lender_id, interest_rate, duration_days, "
                            "created_at) VALUES (?, ?, ?, ?, ?)",
                            (request_id, lender_id, rate_percent / 100, days, datetime.now().isoformat())).lastrowid


def accept_offer(guild_id, m, offer_id, borrower_id):
    """Vérifications et transfert dans une seule transaction."""
    with database.tx() as conn:
        offer = conn.execute(
            "SELECT o.*, r.amount, r.borrower_id FROM loan_offers o JOIN loan_requests r USING (request_id) "
            "WHERE o.offer_id = ? AND r.borrower_id = ? AND r.guild_id = ? AND r.status = 'open'",
            (offer_id, borrower_id, guild_id)).fetchone()
        if offer is None:
            raise UserError("Offre introuvable, déjà traitée, ou pas à toi.")
        if _count(conn, "active_loans", guild_id, borrower_id, "active") >= MAX_OPEN:
            raise UserError(f"Tu as déjà {MAX_OPEN} prêts en cours.")
        lender = database.load(conn, guild_id, offer["lender_id"])
        borrower = database.load(conn, guild_id, borrower_id)
        if lender["wallet"] < offer["amount"]:
            raise UserError("Le prêteur n'a plus assez d'argent.")
        lender["wallet"] -= offer["amount"]
        borrower["wallet"] += offer["amount"]
        database.save(conn, lender)
        database.save(conn, borrower)
        now = datetime.now()
        due = now + timedelta(days=offer["duration_days"])
        conn.execute("INSERT INTO active_loans (guild_id, borrower_id, lender_id, amount, interest_rate, "
                     "duration_days, due_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     (guild_id, borrower_id, offer["lender_id"], offer["amount"], offer["interest_rate"],
                      offer["duration_days"], due.isoformat(), now.isoformat()))
        conn.execute("UPDATE loan_requests SET status = 'accepted' WHERE request_id = ?", (offer["request_id"],))
        conn.execute("DELETE FROM loan_offers WHERE request_id = ? AND offer_id != ?",
                     (offer["request_id"], offer_id))
    return (f"✅ Prêt accepté : **{m(offer['amount'])}** reçus de <@{offer['lender_id']}>. "
            f"À rembourser : **{m(repayment(offer['amount'], offer['interest_rate']))}** avant le {ts(due, 'd')}.")


def repay(guild_id, m, loan_id, borrower_id):
    with database.tx() as conn:
        loan = conn.execute("SELECT * FROM active_loans WHERE loan_id = ? AND borrower_id = ? AND guild_id = ? "
            "AND status = 'active'", (loan_id, borrower_id, guild_id)).fetchone()
        if loan is None:
            raise UserError("Prêt introuvable, déjà remboursé, ou pas à toi.")
        total = repayment(loan["amount"], loan["interest_rate"])
        borrower = database.load(conn, guild_id, borrower_id)
        lender = database.load(conn, guild_id, loan["lender_id"])
        if borrower["wallet"] < total:
            raise UserError(f"Il te faut {m(total)} dans ton portefeuille.")
        borrower["wallet"] -= total
        lender["wallet"] += total
        database.save(conn, borrower)
        database.save(conn, lender)
        conn.execute("UPDATE active_loans SET status = 'repaid' WHERE loan_id = ?", (loan_id,))
    return f"✅ **{m(total)}** remboursés à <@{loan['lender_id']}>."


def cancel_request(guild_id, request_id, borrower_id):
    with database.tx() as conn:
        deleted = conn.execute("DELETE FROM loan_requests WHERE request_id = ? AND borrower_id = ? AND guild_id = ? "
                               "AND status = 'open'", (request_id, borrower_id, guild_id)).rowcount
        if not deleted:
            raise UserError("Demande introuvable, déjà acceptée, ou pas à toi.")
        conn.execute("DELETE FROM loan_offers WHERE request_id = ?", (request_id,))
