"""Central configuration for the Market Basket Analysis application."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
DB_PATH: Path = DATA_DIR / "market_basket.db"


@dataclass(frozen=True)
class AppMetadata:
    """Static branding and page metadata."""

    app_title: str = "Savat Analitikasi"
    app_subtitle: str = "Supermarket xarid savatlarini tahlil qilish va bashorat qilish tizimi"
    organization_label: str = "Data Mining — Assotsiatsiya Qoidalari"
    currency_symbol: str = "so'm"


@dataclass(frozen=True)
class AprioriDefaults:
    """Default hyperparameters and slider bounds for Apriori analysis."""

    min_support: float = 0.03
    min_confidence: float = 0.35
    min_lift: float = 1.20
    max_len: int = 4

    support_min: float = 0.005
    support_max: float = 0.30
    support_step: float = 0.005

    confidence_min: float = 0.05
    confidence_max: float = 1.00
    confidence_step: float = 0.05

    lift_min: float = 0.50
    lift_max: float = 5.00
    lift_step: float = 0.10


@dataclass(frozen=True)
class SeedConfig:
    """Parameters controlling automatic database seeding."""

    transaction_count: int = 1800
    days_span: int = 90
    random_seed: int = 42


@dataclass(frozen=True)
class ThemePalette:
    """Corporate light color palette shared across UI components and Plotly charts."""

    background: str = "#FFFFFF"
    surface: str = "#F8FAFC"
    surface_alt: str = "#F1F5F9"
    border: str = "#E2E8F0"
    text_primary: str = "#0F172A"
    text_secondary: str = "#475569"
    text_muted: str = "#64748B"
    primary: str = "#1E3A8A"
    primary_light: str = "#3B82F6"
    primary_soft: str = "#EFF6FF"
    accent: str = "#0F766E"
    accent_light: str = "#14B8A6"
    accent_soft: str = "#F0FDFA"
    warning: str = "#B45309"
    danger: str = "#B91C1C"
    grid: str = "#E2E8F0"
    chart_sequence: tuple[str, ...] = (
        "#1E3A8A",
        "#0F766E",
        "#334155",
        "#0284C7",
        "#B45309",
        "#475569",
        "#0369A1",
    )


APP_META = AppMetadata()
APRIORI_DEFAULTS = AprioriDefaults()
SEED_CONFIG = SeedConfig()
PALETTE = ThemePalette()
