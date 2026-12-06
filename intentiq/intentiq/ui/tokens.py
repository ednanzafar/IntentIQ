"""Platinum White design tokens. Every colour used by the UI is defined here and nowhere else."""

COLORS = {
    "surface": "#FFFFFF",          # Pure White: cards, inputs, tables, dialogs
    "background": "#F7F8FA",       # Porcelain White: app background, sidebar
    "platinum": "#E9EBEF",         # Platinum Silver: tertiary buttons, tracks, hover/selected fills
    "border": "#D9DCE1",           # Metallic Border: 1 px borders, dividers
    "text_secondary": "#777E89",   # Titanium Grey: icons, captions (13 px and larger only)
    "text_primary": "#202329",     # Charcoal Black: text, primary buttons, logo tile
}
# Darker step of Titanium Grey for text below 13 px (about 5.9:1 on white; #777E89 is about 4.1:1).
TEXT_SECONDARY_SMALL = "#5F6672"

# Soft tinted chips: the only decorative hues in the interface.
INTENT_CHIPS = {
    "informational": ("#EAF0FD", "#3B5BA9"),
    "commercial": ("#FDF0DC", "#8F6119"),
    "transactional": ("#E3F3E8", "#2F7A4B"),
    "navigational": ("#EDE8F7", "#6B4FA3"),
}
# Meaningful state colours (status pills, validation messages).
STATES = {
    "success": ("#E3F3E8", "#2F7A4B"),
    "warning": ("#FDF0DC", "#8F6119"),
    "error": ("#FBE9E7", "#A8322A"),
}

FONT_STACK = '"Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif'
RADIUS_CARD = 14
RADIUS_CAPSULE = 18      # half of the 36 px control height
CONTROL_HEIGHT = 36
SIDEBAR_WIDTH = 248
SIDEBAR_COLLAPSED_WIDTH = 68


def allowed_hex() -> set[str]:
    out = set(COLORS.values()) | {TEXT_SECONDARY_SMALL}
    for bg, fg in [*INTENT_CHIPS.values(), *STATES.values()]:
        out |= {bg, fg}
    return {c.upper() for c in out}
