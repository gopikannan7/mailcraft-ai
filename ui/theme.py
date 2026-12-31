"""Brand identity, SVG logo, and Light/Dark theme tokens for MailCraft AI."""

import base64
from typing import Any

ACCENT_PALETTES: dict[str, dict[str, str]] = {
    "Indigo": {"accent": "#4f46e5", "accent_hover": "#4338ca", "accent_soft": "rgba(79, 70, 229, 0.12)"},
    "Cyan": {"accent": "#0891b2", "accent_hover": "#0e7490", "accent_soft": "rgba(8, 145, 178, 0.12)"},
    "Violet": {"accent": "#7c3aed", "accent_hover": "#6d28d9", "accent_soft": "rgba(124, 58, 237, 0.12)"},
    "Emerald": {"accent": "#059669", "accent_hover": "#047857", "accent_soft": "rgba(5, 150, 105, 0.12)"},
}

LIGHT_THEME: dict[str, str] = {
    "mode": "Light",
    "bg": "#f8fafc",
    "surface": "#ffffff",
    "surface_alt": "#f1f5f9",
    "border": "#e2e8f0",
    "text": "#0f172a",
    "text_muted": "#475569",
    "sidebar_bg": "#ffffff",
    "shadow": "0 1px 3px rgba(15, 23, 42, 0.07)",
}

DARK_THEME: dict[str, str] = {
    "mode": "Dark",
    "bg": "#0b1120",
    "surface": "#111827",
    "surface_alt": "#1e293b",
    "border": "#334155",
    "text": "#f1f5f9",
    "text_muted": "#94a3b8",
    "sidebar_bg": "#0f172a",
    "shadow": "0 2px 8px rgba(0, 0, 0, 0.35)",
}


def get_theme_tokens(theme_mode: str = "Light", accent_name: str = "Indigo") -> dict[str, str]:
    """Return merged theme and accent color tokens for Light or Dark mode."""
    base = dict(DARK_THEME if str(theme_mode).strip().lower() == "dark" else LIGHT_THEME)
    accent = ACCENT_PALETTES.get(accent_name, ACCENT_PALETTES["Indigo"])
    base.update(accent)
    return base


def get_brand_logo_svg(size: int = 36, accent_color: str = "#4f46e5") -> str:
    """Return a clean custom SVG logo for MailCraft AI."""
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 40 40" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" aria-label="MailCraft AI Logo">'
        f'<rect width="40" height="40" rx="10" fill="{accent_color}"/>'
        '<path d="M9 13.5C9 12.1193 10.1193 11 11.5 11H28.5C29.8807 11 31 12.1193 31 13.5V26.5'
        'C31 27.8807 29.8807 29 28.5 29H11.5C10.1193 29 9 27.8807 9 26.5V13.5Z" '
        'stroke="white" stroke-width="2.2"/>'
        '<path d="M10 13L20 21L30 13" stroke="white" stroke-width="2.2" stroke-linecap="round" '
        'stroke-linejoin="round"/>'
        '<circle cx="30.5" cy="10.5" r="4" fill="#22d3ee" stroke="white" stroke-width="1.5"/>'
        "</svg>"
    )


def get_brand_logo_img(size: int = 36, accent_color: str = "#4f46e5") -> str:
    """Return an HTML <img> tag with base64-encoded SVG so st.html() never strips it."""
    svg = get_brand_logo_svg(size=size, accent_color=accent_color)
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        f'<img src="data:image/svg+xml;base64,{encoded}" '
        f'width="{size}" height="{size}" alt="MailCraft AI Logo" '
        f'style="border-radius:8px;display:block;flex-shrink:0;" />'
    )


def build_theme_css(tokens: dict[str, Any], compact: bool = False) -> str:
    """Generate responsive SaaS CSS from active theme tokens."""
    pad = "0.9rem 1.1rem" if compact else "1.25rem 1.5rem"
    return f"""
    <style>
    :root {{
        --mc-bg: {tokens['bg']};
        --mc-surface: {tokens['surface']};
        --mc-surface-alt: {tokens['surface_alt']};
        --mc-border: {tokens['border']};
        --mc-text: {tokens['text']};
        --mc-muted: {tokens['text_muted']};
        --mc-accent: {tokens['accent']};
        --mc-accent-hover: {tokens['accent_hover']};
        --mc-accent-soft: {tokens['accent_soft']};
        --mc-shadow: {tokens['shadow']};
    }}
    .stApp {{
        background-color: var(--mc-bg);
        color: var(--mc-text);
        transition: background-color 0.2s ease, color 0.2s ease;
    }}
    [data-testid="stHeader"] {{
        background-color: var(--mc-bg) !important;
        color: var(--mc-text) !important;
    }}
    section[data-testid="stSidebar"] {{
        background-color: {tokens['sidebar_bg']} !important;
        border-right: 1px solid var(--mc-border);
        color: var(--mc-text) !important;
    }}
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stCaption {{
        color: var(--mc-text) !important;
    }}
    .stMarkdown, .stMarkdown p, .stMarkdown li,
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4,
    [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {{
        color: var(--mc-text) !important;
    }}
    [data-testid="stExpander"] {{
        background-color: var(--mc-surface) !important;
        border: 1px solid var(--mc-border) !important;
        border-radius: 10px !important;
    }}
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p {{
        background-color: var(--mc-surface-alt) !important;
        color: var(--mc-text) !important;
    }}
    section[data-testid="stSidebar"] button[kind="secondary"],
    [data-testid="stAlert"] {{
        background-color: var(--mc-surface-alt) !important;
        color: var(--mc-text) !important;
        border: 1px solid var(--mc-border) !important;
    }}
    .mc-header {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.65rem 0 1rem 0;
        border-bottom: 1px solid var(--mc-border);
        margin-bottom: 1.25rem;
        gap: 1rem;
        flex-wrap: wrap;
    }}
    .mc-brand {{
        display: flex;
        align-items: center;
        gap: 0.85rem;
    }}
    .mc-title {{
        font-size: 1.65rem;
        font-weight: 700;
        color: var(--mc-text);
        margin: 0;
        line-height: 1.2;
    }}
    .mc-subtitle {{
        font-size: 0.92rem;
        color: var(--mc-muted);
        margin: 0.15rem 0 0 0;
    }}
    .mc-card, .email-card {{
        background-color: var(--mc-surface);
        border: 1px solid var(--mc-border);
        border-radius: 12px;
        padding: {pad};
        box-shadow: var(--mc-shadow);
        margin-bottom: 1rem;
        color: var(--mc-text);
    }}
    .mc-kpi-card {{
        background-color: var(--mc-surface);
        border: 1px solid var(--mc-border);
        border-radius: 12px;
        padding: 1rem 1.15rem;
        box-shadow: var(--mc-shadow);
        transition: transform 0.15s ease, border-color 0.15s ease;
    }}
    .mc-kpi-card:hover {{
        border-color: var(--mc-accent);
        transform: translateY(-1px);
    }}
    .mc-kpi-label {{
        font-size: 0.8rem;
        font-weight: 600;
        color: var(--mc-muted);
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }}
    .mc-kpi-value {{
        font-size: 1.35rem;
        font-weight: 700;
        color: var(--mc-text);
        margin-top: 0.25rem;
    }}
    .mc-empty-state {{
        background-color: var(--mc-surface);
        border: 1px dashed var(--mc-border);
        border-radius: 12px;
        padding: 2rem 1.5rem;
        text-align: center;
        color: var(--mc-muted);
        margin: 1rem 0;
    }}
    .email-meta {{
        border-bottom: 1px solid var(--mc-border);
        padding-bottom: 0.75rem;
        margin-bottom: 1rem;
        font-size: 0.92rem;
        color: var(--mc-muted);
    }}
    .email-subject {{
        font-size: 1.05rem;
        font-weight: 600;
        color: var(--mc-text);
        margin-bottom: 0.25rem;
    }}
    .email-body {{
        font-size: 0.96rem;
        line-height: 1.65;
        color: var(--mc-text);
        white-space: normal;
    }}
    .email-cta-box {{
        display: inline-block;
        margin: 1rem 0;
        padding: 0.55rem 1.15rem;
        background-color: var(--mc-accent);
        color: #ffffff;
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.92rem;
        text-decoration: none;
    }}
    .email-signature {{
        border-top: 1px solid var(--mc-border);
        padding-top: 0.75rem;
        margin-top: 0.5rem;
        font-size: 0.9rem;
        color: var(--mc-muted);
    }}
    .badge {{
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
    }}
    .badge-low {{ background-color: #dcfce7; color: #166534; }}
    .badge-medium {{ background-color: #fef9c3; color: #854d0e; }}
    .badge-high {{ background-color: #fee2e2; color: #991b1b; }}
    .badge-accent {{ background-color: var(--mc-accent-soft); color: var(--mc-accent); }}
    @media (max-width: 768px) {{
        .mc-title {{ font-size: 1.35rem; }}
        .mc-card, .email-card {{ padding: 0.95rem 1rem; }}
    }}
    </style>
    """
