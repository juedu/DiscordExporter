"""Theme configuration for the application."""

# Color palette (Discord-inspired dark theme)
COLORS = {
    "bg_dark": "#1e1f22",
    "bg_medium": "#2b2d31",
    "bg_light": "#313338",
    "bg_lighter": "#383a40",
    "bg_input": "#1e1f22",

    "text_primary": "#f2f3f5",
    "text_secondary": "#b5bac1",
    "text_muted": "#949ba4",
    "text_link": "#00a8fc",

    "accent_blue": "#5865f2",
    "accent_blue_hover": "#4752c4",
    "accent_green": "#57f287",
    "accent_yellow": "#fee75c",
    "accent_red": "#ed4245",
    "accent_orange": "#f0b232",

    "border": "#3f4147",
    "border_light": "#4e5058",

    "sidebar_bg": "#1e1f22",
    "sidebar_active": "#404249",
    "sidebar_hover": "#35373c",

    "card_bg": "#2b2d31",
    "card_border": "#3f4147",

    "progress_bg": "#4e5058",
    "progress_fill": "#5865f2",

    "success": "#57f287",
    "warning": "#fee75c",
    "error": "#ed4245",
    "info": "#5865f2",
}

# Fonts
FONTS = {
    "heading": ("Segoe UI", 18, "bold"),
    "subheading": ("Segoe UI", 14, "bold"),
    "body": ("Segoe UI", 13),
    "body_small": ("Segoe UI", 11),
    "mono": ("Consolas", 12),
    "mono_small": ("Consolas", 10),
    "button": ("Segoe UI", 13, "bold"),
    "sidebar": ("Segoe UI", 12),
    "sidebar_active": ("Segoe UI", 12, "bold"),
    "label": ("Segoe UI", 11),
    "log": ("Consolas", 11),
}

# Dimensions
DIMS = {
    "window_width": 1280,
    "window_height": 800,
    "window_min_width": 900,
    "window_min_height": 600,
    "sidebar_width": 180,
    "log_panel_height": 160,
    "card_corner_radius": 8,
    "button_corner_radius": 6,
    "input_corner_radius": 6,
    "padding": 16,
    "padding_small": 8,
    "padding_large": 24,
    "indent_size": 28,
}
