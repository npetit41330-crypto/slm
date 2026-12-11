"""Logique de la boutique, des pets et de la banque (les montants sont formatés par `m`, la monnaie du serveur)."""
import unicodedata
from datetime import datetime, timedelta

import discord
from discord.ext import commands

from utils import database
from utils.config import (HOUSE_BANK_BONUS, MAX_PET_CYCLES, PET_COOLDOWN, PETS, SHOP_ITEMS,
                          calculate_upgrades_from_limit, prestige_bank_bonus)
from utils.helpers import OwnedView, UserError, active_until, embed, ts


# ---------------------------------------------------------------- logique
def key_of(text):
    """« Île privée » → « ile_privee »."""
    plain = unicodedata.normalize("NFKD", text.strip().lower()).encode("ascii", "ignore").decode()
    key = "_".join(plain.replace("-", " ").replace("_", " ").split())
    return {"porte_monnaie": "porte_monneye"}.get(key, key)


def label(key):
    return key.replace("_", " ").title()


def pay(acc, price, m):
    if acc["wallet"] < price:
        raise UserError(f"Prix : {m(price)}, tu as {m(acc['wallet'])}.")
    acc["wallet"] -= price
    acc["total_spent"] += price


def buy_item(acc, key, m, quantity=1):
    item = SHOP_ITEMS.get(key)
    if item is None:
        raise UserError("Objet introuvable. Regarde `&shop`.")
    if not 1 <= quantity <= 100:
        raise UserError("Quantité : de 1 à 100.")
    inventory = acc["inventory"]
    if item["type"] == "permanent":
        if key in inventory:
            raise UserError("Tu possèdes déjà cet objet.")
        quantity = 1
    pay(acc, item["price"] * quantity, m)
    if item["type"] == "permanent":
        inventory[key] = True
        if key == "maison":
            acc["bank_limit"] += HOUSE_BANK_BONUS
    else:
        now = datetime.now().isoformat()
        inventory.setdefault(key, []).extend({"bought_at": now} for _ in range(quantity))
    return f"✅ Acheté : {item['emoji']} **{label(key)}** x{quantity} pour **{m(item['price'] * quantity)}**."


def take(inventory, key):
    """Retire un exemplaire."""
    if not inventory.get(key):
        raise UserError("Tu ne possèdes pas cet objet.")
    if isinstance(inventory[key], list):
        inventory[key].pop(0)
        if inventory[key]:
            return
    del inventory[key]


def sell_item(acc, key, m):
    item = SHOP_ITEMS.get(key)
    if item is None:
        raise UserError("Cet objet ne peut pas être vendu.")
    take(acc["inventory"], key)
    price = item["price"] // 2
    acc["wallet"] += price
    if key == "maison":
        acc["bank_limit"] = max(10_000, acc["bank_limit"] - HOUSE_BANK_BONUS)
    return f"💸 Vendu : {item['emoji']} **{label(key)}** pour **{m(price)}**."


def use_item(acc, key):
    item = SHOP_ITEMS.get(key)
    if item is None or item["type"] != "consumable":
        raise UserError("Ce n'est pas un objet utilisable.")
    inventory = acc["inventory"]
    effect = item["effect"]
    take(inventory, key)  # annulé automatiquement si une erreur suit
    if effect in ("reset_daily", "reset_weekly"):
        name = effect.removeprefix("reset_")
        column, delay = f"last_{name}", timedelta(days=1 if name == "daily" else 7)
        last = acc[column]
        if not last or datetime.now() - datetime.fromisoformat(last) >= delay:
            raise UserError(f"`&{name}` est déjà disponible : jeton conservé.")
        # On recule la date (au lieu de l'effacer) pour garder la série.
        acc[column] = (datetime.now() - delay).isoformat()
        return f"{item['emoji']} `&{name}` est disponible !"
    running = active_until(inventory, effect)
    if running:
        raise UserError(f"Cet effet est déjà actif (fin {ts(running)}).")
    expires = datetime.now() + timedelta(seconds=item["duration"])
    inventory[f"active_{effect}"] = {"effect": effect, "expires_at": expires.isoformat()}
    return f"{item['emoji']} **{label(key)}** activé, fin {ts(expires)}."


def buy_pet(acc, name, m):
    pet = PETS.get(name)
    if pet is None:
        raise UserError("Pet introuvable. Regarde `&petshop`.")
    if any(p["name"] == name for p in acc["pets"]):
        raise UserError("Tu possèdes déjà ce pet.")
    pay(acc, pet["price"], m)
    acc["pets"].append({"name": name, "bought_at": datetime.now().isoformat(), "last_collect": None})
    return f"✅ Tu as adopté {pet['emoji']} **{label(name)}** : {m(pet['income'])} toutes les 6h."


def collect_pets(acc, now, m):
    """Crédite les cycles complets ; le temps du cycle en cours est conservé."""
    total, lines = 0, []
    for owned in acc["pets"]:
        pet = PETS.get(owned["name"])
        if pet is None:
            continue
        reference = datetime.fromisoformat(owned.get("last_collect") or owned.get("bought_at") or now.isoformat())
        cycles = int((now - reference).total_seconds() // PET_COOLDOWN)
        if cycles < 1:
            continue
        paid = min(cycles, MAX_PET_CYCLES)
        owned["last_collect"] = (now if cycles > MAX_PET_CYCLES
                                 else reference + timedelta(seconds=paid * PET_COOLDOWN)).isoformat()
        income = pet["income"] * paid
        total += income
        capped = " (plafond)" if paid == MAX_PET_CYCLES else ""
        lines.append(f"{pet['emoji']} {label(owned['name'])} : +{m(income)}{capped}")
    acc["wallet"] += total
    acc["total_earned"] += total
    return total, lines


def bank_level(acc):
    base = acc["bank_limit"] - prestige_bank_bonus(acc["prestige"])
    if "maison" in acc["inventory"]:
        base -= HOUSE_BANK_BONUS
    return calculate_upgrades_from_limit(base)


# ---------------------------------------------------------------- menus
class Catalog(OwnedView):
    """Un menu de catégories, un menu d'achat."""

    def __init__(self, guild_id, owner_id, m, title, categories, buy):
        super().__init__(owner_id)
        self.guild_id, self.m, self.title, self.categories, self.buy = guild_id, m, title, categories, buy
        self.current = next(iter(categories))
        self.build()

    def build(self):
        self.clear_items()
        choose = discord.ui.Select(row=0, options=[
            discord.SelectOption(label=name, default=name == self.current) for name in self.categories])
        # shortcut: 25 choix maximum par catégorie (limite Discord), paginer au-delà.
        purchase = discord.ui.Select(row=1, placeholder="🛒 Acheter...", options=[
            discord.SelectOption(label=label(key), value=key, emoji=emoji, description=self.m(price))
            for key, emoji, price, _ in self.categories[self.current]])

        async def change(interaction):
            self.current = choose.values[0]
            self.build()
            await interaction.response.edit_message(embed=self.page(), view=self)

        async def confirm(interaction):
            with database.account(self.guild_id, self.owner_id) as acc:
                text = self.buy(acc, purchase.values[0], self.m)
            self.build()
            await interaction.response.edit_message(view=self)
            await interaction.followup.send(embed=embed(description=text), ephemeral=True)

        choose.callback, purchase.callback = change, confirm
        self.add_item(choose)
        self.add_item(purchase)

    def page(self):
        lines = [f"{emoji} **{label(key)}** — {self.m(price)}\n└ {text}"
                 for key, emoji, price, text in self.categories[self.current]]
        return embed(f"{self.title} • {self.current}", "\n".join(lines), discord.Color.gold())


def shop_categories():
    return {name: [(k, i["emoji"], i["price"], i["description"]) for k, i in SHOP_ITEMS.items() if i["type"] == kind]
            for name, kind in (("🔧 Permanents", "permanent"), ("⚡ Consommables", "consumable"))}


def pet_categories(m):
    tiers = (("🌱 Débutant", 50_000), ("💼 Intermédiaire", 200_000), ("💎 Avancé", 10**6),
             ("🌟 Expert", 3 * 10**6), ("👑 Légendaire", float("inf")))
    categories, low = {}, 0
    for name, high in tiers:
        categories[name] = [(k, p["emoji"], p["price"], f"{m(p['income'])} / 6h")
                            for k, p in PETS.items() if low <= p["price"] < high]
        low = high
    return categories
