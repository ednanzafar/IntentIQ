"""Application-wide constants and filesystem locations."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "IntentIQ"
TAGLINE = "SEO Intelligence Studio"
DASHBOARD_TAGLINE = "Turn keyword research into actionable business opportunities."
KEYRING_SERVICE = "IntentIQ"

WEBSITE_TYPES = [
    "Niche website", "Blog", "Affiliate website", "SaaS website", "E-commerce website",
    "Software download website", "Local business website", "Custom website",
]
COUNTRIES = [
    "International", "United States", "United Kingdom", "Canada", "Australia", "India",
    "Pakistan", "Germany", "France", "Spain", "Italy", "Netherlands", "Brazil", "Mexico",
    "Argentina", "Turkey", "Indonesia", "Philippines", "Vietnam", "Thailand", "Japan",
    "South Korea", "Saudi Arabia", "United Arab Emirates", "Egypt", "Nigeria", "South Africa",
    "Poland", "Sweden", "Russia", "Ireland", "New Zealand", "Singapore", "Malaysia",
]
LANGUAGES = [
    "English", "German", "French", "Spanish", "Italian", "Portuguese", "Dutch", "Polish",
    "Turkish", "Russian", "Arabic", "Urdu", "Hindi", "Indonesian", "Vietnamese", "Thai",
    "Japanese", "Korean", "Swedish", "Chinese",
]


def data_dir() -> Path:
    """User data directory (override with INTENTIQ_HOME, used by the tests)."""
    env = os.environ.get("INTENTIQ_HOME")
    if env:
        path = Path(env)
    elif sys.platform.startswith("win"):
        path = Path(os.environ.get("APPDATA", str(Path.home()))) / APP_NAME
    else:
        path = Path.home() / ".local" / "share" / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def models_dir() -> Path:
    return data_dir() / "models"


def logs_dir() -> Path:
    p = data_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p
