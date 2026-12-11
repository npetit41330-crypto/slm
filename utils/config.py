"""Tous les réglages du jeu : prix, gains, limites."""

# Dossier de cogs/ -> nom affiché dans l'aide et dans !menu (l'ordre est celui de l'affichage).
CATEGORIES = {
    "economy": "💰 Économie", "games": "🎮 Jeux", "shop": "🛒 Boutique", "crypto": "📈 Crypto",
    "prestige": "⭐ Prestige", "loans": "💼 Prêts", "stats": "🏆 Classements", "moderation": "🛡️ Modération",
    "vocal": "🎵 Vocal", "util": "🧰 Utilitaires", "fun": "🎭 Fun", "config": "⚙️ Configuration",
}
# Toujours actives : sans elles, impossible de réparer une mauvaise configuration.
ALWAYS_ON = {"menu", "setup", "help", "aide"}

DAILY_LIMITS = {"blackjack": 8, "roulette": 5, "crash": 5, "dice": 10, "pfc": 20, "coinflip": 20}
ROBS_PER_DAY = 3
HOUSE_BANK_BONUS = 100_000
PET_COOLDOWN = 6 * 3600
MAX_PET_CYCLES = 5
CRYPTO = {"min": 1000, "max": 500_000, "return": (-0.3, 0.5), "volatility": 0.1, "hours": 6}


def format_money(amount, icon="€"):
    amount = int(amount or 0)
    for size, suffix in ((10**12, "T"), (10**9, "B"), (10**6, "M"), (10**3, "k")):
        if abs(amount) >= size:
            return f"{amount / size:.1f}{suffix}{icon}"
    return f"{amount}{icon}"


RANKS = [
    ("🥉 Sans-abri", 0), ("🏚️ Mendiant", 2500), ("🪙 Vagabond", 10_000), ("🏠 Travailleur", 25_000),
    ("👔 Employé", 50_000), ("🏘️ Professionnel", 100_000), ("🏢 Cadre", 250_000),
    ("💼 Manager", 500_000), ("📊 Directeur", 10**6), ("🏆 Entrepreneur", 2_500_000),
    ("💎 Investisseur", 5 * 10**6), ("🏦 Banquier", 10**7), ("🌟 Millionnaire", 25 * 10**6),
    ("💰 Multi-millionnaire", 5 * 10**7), ("👑 Magnat", 10**8), ("🚀 Industriel", 25 * 10**7),
    ("💎 Milliardaire", 5 * 10**8), ("🔱 Oligarque", 10**9), ("🌍 Titan", 25 * 10**8),
    ("⭐ Légende", 5 * 10**9), ("🏛️ Empereur Économique", 10**10), ("👽 Extraterrestre", 25 * 10**9),
    ("🌌 Maître Galactique", 5 * 10**10), ("🔮 Dieu de l'Économie", 10**11), ("♾️ Infini", 10**12),
]


def _item(price, emoji, description, duration=None, effect=None):
    item = {"price": price, "emoji": emoji, "description": description,
            "type": "permanent" if effect is None else "consumable"}
    if effect:
        item.update(duration=duration, effect=effect)
    return item


# Les clés (dont « porte_monneye ») sont enregistrées dans les inventaires : ne pas les renommer.
SHOP_ITEMS = {
    "ordinateur": _item(8000, "💻", "+25% sur &work"),
    "lockpick": _item(5000, "🔓", "Succès &crime à 70%"),
    "coffre": _item(15_000, "🔒", "Divise par 2 ce qu'on te vole"),
    "telephone": _item(3000, "📱", "+10% sur &work"),
    "montre": _item(12_000, "⌚", "+30% sur &beg"),
    "console": _item(20_000, "🎮", "+15% sur &work"),
    "moto": _item(50_000, "🏍️", "+20% sur &crime"),
    "voiture": _item(75_000, "🚗", "Amende de &crime divisée par 2"),
    "piscine": _item(150_000, "🏊", "+15% sur &rob"),
    "maison": _item(400_000, "🏡", "+100k de banque et +20% sur &daily"),
    "yacht": _item(2_000_000, "🛥️", "+25% sur &weekly"),
    "jet_prive": _item(10_000_000, "✈️", "+50% sur &weekly"),
    "ile_privee": _item(100_000_000, "🏝️", "+100% sur &weekly"),
    "boost_2x": _item(25_000, "⚡", "x2 sur tes gains pendant 1h", 3600, "boost_2x"),
    "multiplicateur_5x": _item(150_000, "💥", "x5 sur tes gains pendant 30min", 1800, "boost_5x"),
    "boost_10x": _item(800_000, "🌪️", "x10 sur tes gains pendant 15min", 900, "boost_10x"),
    "protection_vol": _item(20_000, "🛡️", "Impossible de te voler pendant 24h", 86400, "protection"),
    "invisibilite": _item(60_000, "👻", "Impossible de te voler pendant 12h", 43200, "invisible"),
    "potion_crime": _item(35_000, "🧪", "Succès &crime à 90% pendant 2h", 7200, "crime_boost"),
    "potion_travail": _item(40_000, "💊", "+50% sur &work pendant 3h", 10800, "work_boost"),
    "porte_monneye": _item(80_000, "👛", "Vol maximum porté à 25k pendant 4h", 14400, "rob_boost"),
    "token_daily": _item(30_000, "🎫", "Rend &daily disponible", 0, "reset_daily"),
    "token_weekly": _item(200_000, "🎟️", "Rend &weekly disponible", 0, "reset_weekly"),
}

# Bonus de gains des objets permanents, par commande (ils s'additionnent).
ITEM_BONUSES = {
    "work": {"ordinateur": 0.25, "console": 0.15, "telephone": 0.10},
    "crime": {"moto": 0.20},
    "beg": {"montre": 0.30},
    "daily": {"maison": 0.20},
    "weekly": {"yacht": 0.25, "jet_prive": 0.50, "ile_privee": 1.00},
    "rob": {"piscine": 0.15},
}

# nom: (emoji, prix, revenu par cycle de 6h)
PETS = {name: {"emoji": emoji, "price": price, "income": income} for name, (emoji, price, income) in {
    "souris": ("🐭", 5000, 1000), "chat": ("🐱", 15_000, 3000), "chien": ("🐶", 25_000, 5000),
    "lapin": ("🐰", 35_000, 7000), "hamster": ("🐹", 40_000, 8000), "renard": ("🦊", 55_000, 12_000),
    "koala": ("🐨", 70_000, 15_000), "perroquet": ("🦜", 85_000, 18_000),
    "raton_laveur": ("🦝", 100_000, 22_000), "hibou": ("🦉", 120_000, 28_000),
    "paresseux": ("🦥", 140_000, 35_000), "panda": ("🐼", 160_000, 42_000),
    "pingouin": ("🐧", 200_000, 55_000), "loutre": ("🦦", 250_000, 70_000),
    "singe": ("🐵", 300_000, 85_000), "loup": ("🐺", 350_000, 100_000),
    "zebre": ("🦓", 400_000, 120_000), "girafe": ("🦒", 480_000, 145_000),
    "elephant": ("🐘", 550_000, 170_000), "lion": ("🦁", 650_000, 200_000),
    "tigre": ("🐯", 800_000, 250_000), "ours": ("🐻", 10**6, 320_000),
    "gorille": ("🦍", 1_200_000, 400_000), "aigle": ("🦅", 1_500_000, 500_000),
    "requin": ("🦈", 1_800_000, 650_000), "licorne": ("🦄", 2_500_000, 900_000),
    "dragon": ("🐉", 4 * 10**6, 1_500_000), "phenix": ("🔥", 6 * 10**6, 2_500_000),
    "griffon": ("🦅", 10**7, 4 * 10**6), "leviathan": ("🐋", 2 * 10**7, 8 * 10**6),
}.items()}

# Banque : un palier tous les 10 niveaux (nom, +limite, prix de base, multiplicateur de prix)
BANK_TIERS = [
    ("🌱 Débutant", 25_000, 15_000, 1.12), ("💼 Apprenti", 75_000, 50_000, 1.15),
    ("🏢 Professionnel", 200_000, 150_000, 1.18), ("💎 Expert", 500_000, 400_000, 1.20),
    ("🌟 Maître", 10**6, 800_000, 1.22), ("👑 Millionnaire", 2_500_000, 2 * 10**6, 1.25),
    ("🚀 Multi-Millionnaire", 5 * 10**6, 5 * 10**6, 1.27), ("💰 Riche", 10**7, 12 * 10**6, 1.30),
    ("🔱 Milliardaire", 25 * 10**6, 3 * 10**7, 1.32), ("🌌 Multi-Milliardaire", 5 * 10**7, 8 * 10**7, 1.35),
    ("♾️ Trillionnaire", 25 * 10**7, 3 * 10**8, 1.38),
]


def get_bank_upgrade_info(level):
    name, amount, base, multiplier = BANK_TIERS[min(level // 10, len(BANK_TIERS) - 1)]
    return {"tier_name": name, "upgrade_amount": amount, "price": int(base * multiplier ** (level % 10))}


def calculate_upgrades_from_limit(limit):
    upgrades, total = 0, 10_000
    while total < limit and upgrades <= 200:
        total += get_bank_upgrade_info(upgrades)["upgrade_amount"]
        upgrades += 1
    return upgrades


# niveau: (limite banque ajoutée, bonus work, crime, rob, multiplicateur daily, boost crypto)
PRESTIGE = {
    1: (50_000, 0.10, 0.10, 0.10, 1, 1.0), 2: (100_000, 0.20, 0.15, 0.15, 1, 1.0),
    3: (200_000, 0.30, 0.20, 0.20, 1, 1.2), 4: (500_000, 0.40, 0.30, 0.25, 1, 1.4),
    5: (10**6, 0.50, 0.40, 0.30, 1, 1.6), 6: (2 * 10**6, 0.60, 0.50, 0.35, 2, 1.8),
    7: (5 * 10**6, 0.75, 0.60, 0.40, 2.5, 2.0), 8: (10**7, 1.00, 0.75, 0.50, 3, 2.5),
    9: (25 * 10**6, 1.25, 0.90, 0.60, 4, 3.0), 10: (10**8, 1.50, 1.00, 0.75, 5, 4.0),
}
CRASH_PRESTIGE = 1
CRYPTO_PRESTIGE = 3


def prestige_bonus(level):
    _, work, crime, rob, daily, crypto = PRESTIGE.get(min(level, 10), (0, 0, 0, 0, 1, 1.0))
    return {"work": work, "crime": crime, "rob": rob, "daily": daily, "crypto": crypto}


def prestige_bank_bonus(level):
    return sum(PRESTIGE[i][0] for i in range(1, min(level, 10) + 1))
