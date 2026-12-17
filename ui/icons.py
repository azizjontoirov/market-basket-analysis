"""Corporate monochrome and two-tone inline SVG logos and icons."""

from __future__ import annotations

import base64

from config.settings import PALETTE


def _svg_to_img_tag(svg_markup: str, *, width: int, height: int) -> str:
    """Wrap raw SVG markup in a base64 img tag so Streamlit's HTML sanitizer preserves vector icons."""
    encoded = base64.b64encode(svg_markup.encode("utf-8")).decode("ascii")
    return (
        f'<img src="data:image/svg+xml;base64,{encoded}" '
        f'width="{width}" height="{height}" alt="" '
        'style="display:block;flex-shrink:0;" />'
    )


def _svg_wrap(paths: str, *, size: int = 18, color: str = "currentColor") -> str:
    svg_markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round">'
        f"{paths}</svg>"
    )
    return _svg_to_img_tag(svg_markup, width=size, height=size)


_ICON_PATHS: dict[str, str] = {
    "receipt": (
        '<path d="M4 3v18l2.5-1.5L9 21l3-1.5L15 21l2.5-1.5L20 21V3l-2.5 1.5L15 3l-3 1.5L9 3 6.5 4.5 4 3Z"/>'
        '<path d="M8 9h8M8 13h6M8 17h4"/>'
    ),
    "basket": (
        '<path d="M5 10h14l-1.4 8.2A2 2 0 0 1 15.6 20H8.4a2 2 0 0 1-2-1.8L5 10Z"/>'
        '<path d="M8.5 10 11 4.5M15.5 10 13 4.5M3 10h18"/>'
    ),
    "cube": (
        '<path d="M12 2.5 20.5 7v10L12 21.5 3.5 17V7L12 2.5Z"/>'
        '<path d="M12 12 20.5 7M12 12v9.5M12 12 3.5 7"/>'
    ),
    "currency": (
        '<rect x="2.5" y="6" width="19" height="12" rx="2"/>'
        '<circle cx="12" cy="12" r="2.6"/>'
        '<path d="M6 9.5h.01M18 14.5h.01"/>'
    ),
    "layers": (
        '<path d="M12 3 2.5 8 12 13l9.5-5L12 3Z"/>'
        '<path d="M2.5 12.5 12 17.5l9.5-5M2.5 16.5 12 21.5l9.5-5"/>'
    ),
    "network": (
        '<circle cx="6" cy="6" r="2.5"/>'
        '<circle cx="18" cy="6" r="2.5"/>'
        '<circle cx="12" cy="18" r="2.5"/>'
        '<path d="M8.2 7.2 10.8 15.8M15.8 7.2 13.2 15.8M8.5 6h7"/>'
    ),
    "trending": (
        '<path d="M3 17 9 11l4 4 8-8"/>'
        '<path d="M15 7h6v6"/>'
    ),
    "target": (
        '<circle cx="12" cy="12" r="9"/>'
        '<circle cx="12" cy="12" r="5"/>'
        '<circle cx="12" cy="12" r="1.5"/>'
    ),
    "database": (
        '<ellipse cx="12" cy="5.5" rx="7.5" ry="2.8"/>'
        '<path d="M4.5 5.5v13c0 1.55 3.36 2.8 7.5 2.8s7.5-1.25 7.5-2.8v-13"/>'
        '<path d="M4.5 12c0 1.55 3.36 2.8 7.5 2.8s7.5-1.25 7.5-2.8"/>'
    ),
    "spreadsheet": (
        '<path d="M14 2.5H6a2 2 0 0 0-2 2v15a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8.5L14 2.5Z"/>'
        '<path d="M14 2.5v6h6M8 13h8M8 17h8M12 11v8"/>'
    ),
    "insight": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 8v4l2.8 1.8"/>'
    ),
    "chart": (
        '<path d="M4 19.5h16"/>'
        '<rect x="6" y="11" width="3" height="8.5" rx="0.6"/>'
        '<rect x="10.5" y="7" width="3" height="12.5" rx="0.6"/>'
        '<rect x="15" y="4.5" width="3" height="15" rx="0.6"/>'
    ),
    "card": (
        '<rect x="2.5" y="5.5" width="19" height="13" rx="2"/>'
        '<path d="M2.5 10h19M6.5 14.5h4"/>'
    ),
    "phone": (
        '<rect x="6.5" y="2.5" width="11" height="19" rx="2.2"/>'
        '<path d="M11 18h2"/>'
    ),
    "check": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="m8.5 12.2 2.4 2.4 4.8-5.1"/>'
    ),
    "bread": (
        '<path d="M5 12a7 6 0 0 1 14 0v5a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-5Z"/>'
        '<path d="M9.5 8.5 8.5 12M14.5 8.5 13.5 12"/>'
    ),
    "dairy": (
        '<path d="M9 3h6l1 4v12a2 2 0 0 1-2 2h-4a2 2 0 0 1-2-2V7l1-4Z"/>'
        '<path d="M8 11h8"/>'
    ),
    "cup": (
        '<path d="M4 9h12v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4V9Z"/>'
        '<path d="M16 10.5h2a2.2 2.2 0 0 1 0 4.4h-2M8 5.5v1.5M12 4.5v2.5"/>'
    ),
    "leaf": (
        '<path d="M19 5c-6.5 0-12 3.8-12 10.5 0 1.4.4 2.5 1 3.5 6.8 0 11-4.8 11-14Z"/>'
        '<path d="M6 19c2.5-3.2 5.2-5.6 9-7.5"/>'
    ),
    "bottle": (
        '<path d="M10 3h4v3.2l2.5 3.3V19a2 2 0 0 1-2 2h-5a2 2 0 0 1-2-2V9.5L10 6.2V3Z"/>'
        '<path d="M7.5 13.5h9"/>'
    ),
    "clean": (
        '<path d="M10 4h5v3h-5zM9 7h7l1.5 3.5V19a2 2 0 0 1-2 2h-6a2 2 0 0 1-2-2v-8.5L9 7Z"/>'
        '<path d="M15 5.5h3.5l1 1.5"/>'
    ),
    "shield": (
        '<path d="M12 3 4.5 6v5.5c0 4.8 3.2 8.4 7.5 9.5 4.3-1.1 7.5-4.7 7.5-9.5V6L12 3Z"/>'
        '<path d="M9.5 12h5M12 9.5v5"/>'
    ),
    "meat": (
        '<ellipse cx="12" cy="12.5" rx="8" ry="5.5"/>'
        '<circle cx="9.5" cy="12.5" r="1.6"/>'
    ),
    "grain": (
        '<rect x="4" y="6" width="16" height="14" rx="2"/>'
        '<path d="M8 6V4h8v2M9 12h6M9 15.5h4"/>'
    ),
}

CATEGORY_ICON_MAP: dict[str, str] = {
    "Non mahsulotlari": "bread",
    "Sut mahsulotlari": "dairy",
    "Choy va shirinliklar": "cup",
    "Oziq-ovqat va bakaleya": "grain",
    "Go'sht mahsulotlari": "meat",
    "Meva va sabzavotlar": "leaf",
    "Ichimlik va gazaklar": "bottle",
    "Maishiy kimyo": "clean",
    "Gigiyena": "shield",
    "Boshqa": "cube",
    "Yuklangan": "spreadsheet",
}

PAYMENT_ICON_MAP: dict[str, str] = {
    "Karta": "card",
    "Naqd": "currency",
    "Mobil to'lov": "phone",
}


def get_icon_svg(name: str, *, size: int = 18, color: str = PALETTE.primary) -> str:
    """Return a clean corporate SVG icon string by semantic name."""
    paths = _ICON_PATHS.get(name, _ICON_PATHS["cube"])
    return _svg_wrap(paths, size=size, color=color)


def get_category_icon_svg(category: str, *, size: int = 15, color: str = PALETTE.primary) -> str:
    """Return the corporate vector emblem associated with a supermarket category."""
    icon_name = CATEGORY_ICON_MAP.get(category, "cube")
    return get_icon_svg(icon_name, size=size, color=color)


def get_payment_icon_svg(payment_method: str, *, size: int = 16, color: str = PALETTE.primary) -> str:
    """Return the corporate vector icon associated with a payment method."""
    icon_name = PAYMENT_ICON_MAP.get(payment_method, "card")
    return get_icon_svg(icon_name, size=size, color=color)


def get_brand_mark_svg(size: int = 34) -> str:
    """Return the corporate geometric brand mark image tag for sidebar and report headers."""
    svg_markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        'viewBox="0 0 36 36" fill="none">'
        f'<rect x="1" y="1" width="34" height="34" rx="8" fill="{PALETTE.primary}"/>'
        '<path d="M10 14.5H26L24.3 23.4C24.15 24.2 23.45 24.8 22.63 24.8H13.37'
        'C12.55 24.8 11.85 24.2 11.7 23.4L10 14.5Z" '
        'stroke="#FFFFFF" stroke-width="1.75" stroke-linejoin="round"/>'
        '<path d="M13.6 14.5L16.1 10M22.4 14.5L19.9 10" '
        'stroke="#93C5FD" stroke-width="1.65" stroke-linecap="round"/>'
        '<circle cx="15.3" cy="19.5" r="1.45" fill="#5EEAD4"/>'
        '<circle cx="20.7" cy="19.5" r="1.45" fill="#FFFFFF"/>'
        '<line x1="16.75" y1="19.5" x2="19.25" y2="19.5" '
        'stroke="#5EEAD4" stroke-width="1.45" stroke-linecap="round"/>'
        "</svg>"
    )
    return _svg_to_img_tag(svg_markup, width=size, height=size)


def build_inline_sparkline_svg(
    values: list[float],
    *,
    width: int = 64,
    height: int = 20,
    stroke_color: str = PALETTE.primary,
) -> str:
    """Generate a minimalist vector sparkline image tag for executive KPI cards."""
    if len(values) < 2:
        return ""

    min_v = min(values)
    max_v = max(values)
    span = max_v - min_v if max_v != min_v else 1.0
    pad_x = 2.0
    pad_y = 3.0
    usable_w = width - 2 * pad_x
    usable_h = height - 2 * pad_y

    coords: list[tuple[float, float]] = []
    step = usable_w / (len(values) - 1)
    for idx, val in enumerate(values):
        x = pad_x + idx * step
        y = pad_y + usable_h * (1.0 - (val - min_v) / span)
        coords.append((x, y))

    polyline_points = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    area_points = (
        f"{coords[0][0]:.1f},{height:.1f} "
        + polyline_points
        + f" {coords[-1][0]:.1f},{height:.1f}"
    )
    last_x, last_y = coords[-1]

    svg_markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none">'
        f'<polygon points="{area_points}" fill="{stroke_color}" fill-opacity="0.12"/>'
        f'<polyline points="{polyline_points}" stroke="{stroke_color}" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.2" fill="{stroke_color}"/>'
        "</svg>"
    )
    return _svg_to_img_tag(svg_markup, width=width, height=height)
