"""Règles du prestige (partagées par ses commandes)."""
from utils.config import CRASH_PRESTIGE, CRYPTO_PRESTIGE, prestige_bank_bonus, prestige_bonus
from utils.helpers import UserError

UNLOCKS = {CRASH_PRESTIGE: "🚀 Jeu Crash", CRYPTO_PRESTIGE: "📈 Crypto"}


def requirement(level):
    return 10_000_000 * 2**level


def do_prestige(acc, target, m):
    """Revérifie tout au moment de la confirmation, puis remet le compte à zéro."""
    if acc["prestige"] != target - 1:
        raise UserError("Cette demande n'est plus valable. Relance `&prestige`.")
    needed = requirement(acc["prestige"])
    if acc["wallet"] + acc["bank"] < needed:
        raise UserError(f"Il faut {m(needed)} (portefeuille + banque).")
    acc.update(wallet=0, bank=0, bank_limit=10_000 + prestige_bank_bonus(target), prestige=target,
               inventory={}, pets=[], crypto_unlocked=int(target >= CRYPTO_PRESTIGE),
               total_earned=0, total_spent=0, games_played=0)


def describe(level, m):
    bonus = prestige_bonus(level)
    text = (f"Work +{bonus['work']:.0%} • Crime +{bonus['crime']:.0%} • Rob +{bonus['rob']:.0%}\n"
            f"Daily x{bonus['daily']:g} • Crypto x{bonus['crypto']:g}\n"
            f"Limite banque de départ : {m(10_000 + prestige_bank_bonus(level))}")
    unlocked = [name for needed, name in UNLOCKS.items() if level >= needed]
    return text + (f"\nDébloqué : {', '.join(unlocked)}" if unlocked else "")
