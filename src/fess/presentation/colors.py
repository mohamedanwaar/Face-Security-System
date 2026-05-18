"""Centralised colour palette + typography presets for the GUI.

Inspired by Cohere's 2026 editorial design system: stark white canvas,
near-black ink, soft-stone neutrals, a deep-green product band, and
coral / action-blue accents for editorial taxonomy and links.
"""

from __future__ import annotations

import sys
import customtkinter as ctk


class Colors:
    # ---- Surface ----------------------------------------------------------
    CANVAS = "#ffffff"           # page background
    SOFT_STONE = "#eeece7"       # warm neutral card surface
    PALE_GREEN = "#edfce9"       # subtle highlight band
    PALE_BLUE = "#f1f5ff"        # alternative highlight band
    CARD_BORDER = "#f2f2f2"      # softest containment line
    HAIRLINE = "#d9d9dd"         # default rule / divider
    BORDER_LIGHT = "#e5e7eb"     # secondary rule

    # ---- Ink (text) -------------------------------------------------------
    INK = "#212121"              # default body text
    PRIMARY = "#17171c"          # CTAs, headlines
    BLACK = "#000000"            # announcement bar, anchors
    MUTED = "#93939f"            # metadata, footer links
    SLATE = "#75758a"            # tertiary text
    BODY_MUTED = "#616161"       # de-emphasised body
    ON_DARK = "#ffffff"          # text on dark surfaces

    # ---- Brand / product bands -------------------------------------------
    DEEP_GREEN = "#003c33"       # ARMED / product band
    DARK_NAVY = "#071829"        # secondary product band

    # ---- Accent ----------------------------------------------------------
    ACTION_BLUE = "#1863dc"      # links, secondary emphasis
    FOCUS_BLUE = "#4c6ee6"       # focus ring
    CORAL = "#ff7759"            # critical / taxonomy chips
    CORAL_SOFT = "#ffad9b"       # pale chip border
    ERROR = "#b30000"            # validation
    FORM_FOCUS = "#9b60aa"       # input focus border

    # ---- Semantic aliases used across the app ---------------------------
    # These map old names to the new palette so existing call-sites keep working.
    SUCCESS = DEEP_GREEN
    WARNING = "#9a6300"          # warm dark gold on light canvas (good contrast)
    CRITICAL = CORAL
    INFO = ACTION_BLUE

    # Legacy aliases (still referenced from code we don't want to churn).
    BG_DARK = CANVAS
    BG_CARD = SOFT_STONE
    BG_CARD_LIGHT = CARD_BORDER
    ACCENT_BLUE = ACTION_BLUE
    ACCENT_CYAN = DEEP_GREEN
    ACCENT_GREEN = DEEP_GREEN
    ACCENT_RED = CORAL
    ACCENT_ORANGE = CORAL_SOFT
    ACCENT_PURPLE = ACTION_BLUE
    TEXT_PRIMARY = INK
    TEXT_SECONDARY = SLATE
    TEXT_MUTED = MUTED


# ---------------------------------------------------------------------------
# Typography presets
#
# CustomTkinter accepts a font family string; on Windows we fall back to
# system faces that visually approximate the Cohere stack:
#   * UI: "Segoe UI" (close to Unica77 in feel).
#   * Display: "Helvetica Neue" or "Segoe UI" with extra-tight tracking.
#   * Mono labels: "Consolas".
# CTkFont does not support letter-spacing, so we lean on size + weight only.
# ---------------------------------------------------------------------------

_UI_FAMILY = "Segoe UI"
_MONO_FAMILY = "Consolas"


class Fonts:
    """Factory helpers — call inside an active Tk root."""

    @staticmethod
    def hero() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=44, weight="normal")

    @staticmethod
    def display() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=32, weight="normal")

    @staticmethod
    def section() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=22, weight="normal")

    @staticmethod
    def card() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=18, weight="normal")

    @staticmethod
    def feature() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=15, weight="normal")

    @staticmethod
    def body_large() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=14, weight="normal")

    @staticmethod
    def body() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=13, weight="normal")

    @staticmethod
    def button() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=13, weight="bold")

    @staticmethod
    def caption() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=12, weight="normal")

    @staticmethod
    def mono_label() -> ctk.CTkFont:
        return ctk.CTkFont(family=_MONO_FAMILY, size=11, weight="normal")

    @staticmethod
    def mono_body() -> ctk.CTkFont:
        return ctk.CTkFont(family=_MONO_FAMILY, size=11, weight="normal")

    @staticmethod
    def micro() -> ctk.CTkFont:
        return ctk.CTkFont(family=_UI_FAMILY, size=10, weight="normal")


# ---------------------------------------------------------------------------
# Brand
# ---------------------------------------------------------------------------
class Brand:
    NAME = "clowns"
    TAGLINE = "a friendly eye on what matters"
    WORDMARK = "clowns."
    # Lowercase, period-suffixed wordmark — editorial / Cohere-style.
