"""Outils de modération partagés."""
import re
from datetime import timedelta

from discord.ext import commands

from utils.helpers import UserError, is_staff

UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
MAX_MUTE = timedelta(days=28)  # limite imposée par Discord pour un timeout


def parse_duration(text):
    match = re.fullmatch(r"(\d{1,6})([smhd])", text.lower())
    duration = timedelta(seconds=int(match[1]) * UNITS[match[2]]) if match else None
    if duration is None or not timedelta(0) < duration <= MAX_MUTE:
        raise UserError("Durée invalide. Exemples : `30s`, `10m`, `2h`, `1d` (28 jours maximum).")
    return duration


def staff_only():
    return commands.check(lambda ctx: is_staff(ctx.author))


def check_target(ctx, member):
    """Empêche de sanctionner quelqu'un de plus haut placé que soi (ou que le bot)."""
    if member.id in (ctx.author.id, ctx.guild.owner_id) or member == ctx.guild.me:
        raise UserError("Tu ne peux pas sanctionner cette personne.")
    if ctx.author.id != ctx.guild.owner_id and member.top_role >= ctx.author.top_role:
        raise UserError("Ce membre a un rôle égal ou supérieur au tien.")
    if member.top_role >= ctx.guild.me.top_role:
        raise UserError("Mon rôle est trop bas pour agir sur ce membre.")
