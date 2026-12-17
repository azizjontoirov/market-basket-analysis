"""Realistic supermarket transaction generator for initial SQLite seeding."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from config.settings import SEED_CONFIG
from database.db_manager import DatabaseManager, LineItemInput, TransactionRecord


@dataclass(frozen=True)
class ProductSpec:
    """Catalog metadata for a supermarket product."""

    name: str
    category: str
    price_uzs: float


@dataclass(frozen=True)
class BasketArchetype:
    """Probabilistic shopping pattern representing real customer buying habits."""

    name: str
    weight: float
    preferred_hours: tuple[int, ...]
    item_probabilities: tuple[tuple[str, float], ...]


PRODUCT_CATALOG: tuple[ProductSpec, ...] = (
    ProductSpec("Non", "Non mahsulotlari", 5000.0),
    ProductSpec("Sut", "Sut mahsulotlari", 14000.0),
    ProductSpec("Sariyog'", "Sut mahsulotlari", 36000.0),
    ProductSpec("Pishloq", "Sut mahsulotlari", 45000.0),
    ProductSpec("Tuxum", "Sut mahsulotlari", 18000.0),
    ProductSpec("Qaymoq", "Sut mahsulotlari", 24000.0),
    ProductSpec("Yogurt", "Sut mahsulotlari", 11000.0),
    ProductSpec("Qora choy", "Choy va shirinliklar", 26000.0),
    ProductSpec("Qahva", "Choy va shirinliklar", 42000.0),
    ProductSpec("Shakar", "Choy va shirinliklar", 15000.0),
    ProductSpec("Pechenye", "Choy va shirinliklar", 17000.0),
    ProductSpec("Shokolad", "Choy va shirinliklar", 19000.0),
    ProductSpec("Makaron", "Oziq-ovqat va bakaleya", 13000.0),
    ProductSpec("Tomat sousi", "Oziq-ovqat va bakaleya", 18500.0),
    ProductSpec("Guruch", "Oziq-ovqat va bakaleya", 25000.0),
    ProductSpec("O'simlik yog'i", "Oziq-ovqat va bakaleya", 22000.0),
    ProductSpec("Tovuq go'shti", "Go'sht mahsulotlari", 48000.0),
    ProductSpec("Pomidor", "Meva va sabzavotlar", 18000.0),
    ProductSpec("Bodring", "Meva va sabzavotlar", 14000.0),
    ProductSpec("Piyoz", "Meva va sabzavotlar", 6500.0),
    ProductSpec("Sabzi", "Meva va sabzavotlar", 7000.0),
    ProductSpec("Olma", "Meva va sabzavotlar", 16000.0),
    ProductSpec("Banan", "Meva va sabzavotlar", 23000.0),
    ProductSpec("Gazlangan ichimlik", "Ichimlik va gazaklar", 12500.0),
    ProductSpec("Chips", "Ichimlik va gazaklar", 15000.0),
    ProductSpec("Kir yuvish kukuni", "Maishiy kimyo", 38000.0),
    ProductSpec("Idish yuvish geli", "Maishiy kimyo", 19500.0),
    ProductSpec("Qog'oz sochiq", "Maishiy kimyo", 14500.0),
    ProductSpec("Sovun", "Gigiyena", 9500.0),
    ProductSpec("Tish pastasi", "Gigiyena", 21000.0),
)

PRODUCT_LOOKUP: dict[str, ProductSpec] = {spec.name: spec for spec in PRODUCT_CATALOG}

BASKET_ARCHETYPES: tuple[BasketArchetype, ...] = (
    BasketArchetype(
        name="Nonushta savati",
        weight=0.20,
        preferred_hours=(8, 9, 10, 11, 18, 19),
        item_probabilities=(
            ("Non", 0.92),
            ("Sariyog'", 0.80),
            ("Sut", 0.84),
            ("Tuxum", 0.56),
            ("Pishloq", 0.48),
            ("Qaymoq", 0.34),
        ),
    ),
    BasketArchetype(
        name="Choyxo'rlik va shirinlik",
        weight=0.15,
        preferred_hours=(10, 11, 14, 15, 16, 18, 19),
        item_probabilities=(
            ("Qora choy", 0.88),
            ("Shakar", 0.84),
            ("Pechenye", 0.78),
            ("Shokolad", 0.46),
            ("Non", 0.32),
        ),
    ),
    BasketArchetype(
        name="Qahva to'plami",
        weight=0.08,
        preferred_hours=(8, 9, 10, 13, 14, 15),
        item_probabilities=(
            ("Qahva", 0.90),
            ("Sut", 0.74),
            ("Shokolad", 0.76),
            ("Pechenye", 0.44),
            ("Shakar", 0.38),
        ),
    ),
    BasketArchetype(
        name="Kechki makaron taomi",
        weight=0.13,
        preferred_hours=(16, 17, 18, 19, 20),
        item_probabilities=(
            ("Makaron", 0.92),
            ("Tomat sousi", 0.85),
            ("Pishloq", 0.78),
            ("Tovuq go'shti", 0.52),
            ("O'simlik yog'i", 0.38),
            ("Non", 0.36),
        ),
    ),
    BasketArchetype(
        name="Milliy taom masalliqlari",
        weight=0.12,
        preferred_hours=(11, 12, 16, 17, 18, 19),
        item_probabilities=(
            ("Guruch", 0.90),
            ("O'simlik yog'i", 0.86),
            ("Sabzi", 0.84),
            ("Piyoz", 0.82),
            ("Non", 0.48),
            ("Tovuq go'shti", 0.30),
        ),
    ),
    BasketArchetype(
        name="Yangi sabzavot salati",
        weight=0.11,
        preferred_hours=(11, 12, 13, 17, 18, 19, 20),
        item_probabilities=(
            ("Pomidor", 0.90),
            ("Bodring", 0.88),
            ("Piyoz", 0.64),
            ("O'simlik yog'i", 0.46),
            ("Non", 0.44),
        ),
    ),
    BasketArchetype(
        name="Meva va yogurt",
        weight=0.07,
        preferred_hours=(9, 10, 12, 13, 15, 16, 17),
        item_probabilities=(
            ("Yogurt", 0.86),
            ("Banan", 0.84),
            ("Olma", 0.80),
            ("Sut", 0.36),
        ),
    ),
    BasketArchetype(
        name="Ichimlik va gazaklar",
        weight=0.07,
        preferred_hours=(14, 15, 18, 19, 20, 21),
        item_probabilities=(
            ("Gazlangan ichimlik", 0.90),
            ("Chips", 0.86),
            ("Shokolad", 0.50),
        ),
    ),
    BasketArchetype(
        name="Maishiy tozalik",
        weight=0.04,
        preferred_hours=(11, 12, 14, 15, 17, 18),
        item_probabilities=(
            ("Kir yuvish kukuni", 0.84),
            ("Idish yuvish geli", 0.86),
            ("Qog'oz sochiq", 0.78),
            ("Sovun", 0.40),
        ),
    ),
    BasketArchetype(
        name="Shaxsiy gigiyena",
        weight=0.03,
        preferred_hours=(10, 12, 15, 17, 18, 19),
        item_probabilities=(
            ("Sovun", 0.88),
            ("Tish pastasi", 0.86),
            ("Qog'oz sochiq", 0.58),
        ),
    ),
)

PAYMENT_METHODS: tuple[str, ...] = ("Karta", "Naqd", "Mobil to'lov")
PAYMENT_WEIGHTS: tuple[float, ...] = (0.56, 0.27, 0.17)

IMPULSE_POOL: tuple[str, ...] = (
    "Non",
    "Sut",
    "Shokolad",
    "Pechenye",
    "Gazlangan ichimlik",
    "Olma",
    "Banan",
    "Qog'oz sochiq",
    "Yogurt",
    "Tuxum",
)


def _sample_timestamp(
    rng: random.Random,
    end_date: datetime,
    days_span: int,
    preferred_hours: tuple[int, ...],
) -> str:
    """Sample a realistic supermarket checkout timestamp with weekend and peak-hour bias."""
    while True:
        offset_days = rng.randint(0, days_span - 1)
        candidate_date = end_date - timedelta(days=offset_days)
        # Weekends (Saturday=5, Sunday=6) have noticeably higher foot traffic
        is_weekend = candidate_date.weekday() >= 5
        if is_weekend or rng.random() < 0.78:
            break

    if rng.random() < 0.78:
        hour = rng.choice(preferred_hours)
    else:
        hour = rng.choices(
            population=list(range(8, 22)),
            weights=[4, 6, 7, 8, 9, 8, 7, 7, 9, 12, 15, 16, 12, 6],
            k=1,
        )[0]

    minute = rng.randint(0, 59)
    second = rng.randint(0, 59)
    dt = candidate_date.replace(hour=hour, minute=minute, second=second, microsecond=0)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def generate_realistic_transactions(
    count: int = SEED_CONFIG.transaction_count,
    days_span: int = SEED_CONFIG.days_span,
    random_seed: int = SEED_CONFIG.random_seed,
) -> list[TransactionRecord]:
    """Generate realistic supermarket receipts with embedded domain associations."""
    rng = random.Random(random_seed)
    archetype_weights = [a.weight for a in BASKET_ARCHETYPES]
    end_date = datetime.now().replace(hour=21, minute=0, second=0, microsecond=0)
    year = end_date.year

    raw_records: list[tuple[str, str, list[str]]] = []

    for _ in range(count):
        primary = rng.choices(BASKET_ARCHETYPES, weights=archetype_weights, k=1)[0]
        selected_products: set[str] = set()

        for product_name, prob in primary.item_probabilities:
            if rng.random() < prob:
                selected_products.add(product_name)

        # Roughly 24% of shoppers combine a second shopping mission in one visit
        if rng.random() < 0.24:
            secondary = rng.choices(BASKET_ARCHETYPES, weights=archetype_weights, k=1)[0]
            if secondary.name != primary.name:
                for product_name, prob in secondary.item_probabilities:
                    if rng.random() < (prob * 0.65):
                        selected_products.add(product_name)

        # Occasional impulse purchases add natural variance
        impulse_roll = rng.random()
        if impulse_roll < 0.28:
            selected_products.add(rng.choice(IMPULSE_POOL))
        if impulse_roll < 0.08:
            selected_products.add(rng.choice(IMPULSE_POOL))

        # Guarantee at least two items on most baskets so receipts look realistic
        if len(selected_products) < 2:
            fallback_items = [name for name, _ in primary.item_probabilities[:2]]
            selected_products.update(fallback_items)

        timestamp = _sample_timestamp(rng, end_date, days_span, primary.preferred_hours)
        payment = rng.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS, k=1)[0]
        raw_records.append((timestamp, payment, sorted(selected_products)))

    # Sort chronologically so receipt numbers align cleanly with dates
    raw_records.sort(key=lambda entry: entry[0])

    records: list[TransactionRecord] = []
    for idx, (timestamp, payment, product_names) in enumerate(raw_records, start=1):
        line_items: list[LineItemInput] = []
        for product_name in product_names:
            spec = PRODUCT_LOOKUP[product_name]
            quantity = 2 if (product_name in {"Non", "Sut", "Yogurt", "Gazlangan ichimlik"} and rng.random() < 0.22) else 1
            line_items.append(
                LineItemInput(
                    product_name=spec.name,
                    category=spec.category,
                    unit_price=spec.price_uzs,
                    quantity=quantity,
                )
            )
        records.append(
            TransactionRecord(
                receipt_no=f"CHK-{year}-{idx:05d}",
                timestamp=timestamp,
                payment_method=payment,
                source="Baza",
                items=tuple(line_items),
            )
        )

    return records


def ensure_database_seeded(db: DatabaseManager, force_reseed: bool = False) -> int:
    """Populate SQLite with realistic supermarket data when empty or when reset is requested."""
    if force_reseed:
        db.clear_all_transactions()
    elif db.count_transactions() > 0:
        return 0

    records = generate_realistic_transactions()
    return db.bulk_insert_transactions(records)
