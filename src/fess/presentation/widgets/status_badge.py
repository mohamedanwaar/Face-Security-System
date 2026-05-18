"""Status badge + stat card widgets — Cohere-flavoured, COMPACT.

* StatusBadge — thin soft-stone card, one line of mono uppercase label,
  one line of bold status text right under. Vertical coloured stripe on
  the left maps to the status colour. ~60px total height.
* StatCard — compact canvas tile with hairline border and large value.
  ~70px total height.
"""

from __future__ import annotations

import customtkinter as ctk

from ..colors import Colors, Fonts


# ---------------------------------------------------------------------------
class StatusBadge(ctk.CTkFrame):
    """Compact soft-stone card with mono label + bold status text."""

    def __init__(self, master, icon, label, status_text="", **kwargs):
        # Backward-compat: `icon` is accepted but not rendered.
        del icon
        kwargs.setdefault("height", 64)
        super().__init__(
            master,
            fg_color=Colors.SOFT_STONE,
            corner_radius=6,
            border_width=0,
            **kwargs,
        )
        self.grid_propagate(False)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Left coloured stripe — full row height, 3px wide
        self._stripe = ctk.CTkFrame(
            self, fg_color=Colors.PRIMARY, width=3, corner_radius=1
        )
        self._stripe.grid(row=0, column=0, rowspan=2, sticky="nsw",
                          padx=(10, 10), pady=10)

        self.label = ctk.CTkLabel(
            self,
            text=str(label).upper(),
            font=Fonts.mono_label(),
            text_color=Colors.MUTED,
            anchor="w",
        )
        self.label.grid(row=0, column=1, sticky="sw", padx=(0, 12), pady=(10, 0))

        self.status_label = ctk.CTkLabel(
            self,
            text=status_text,
            font=Fonts.feature(),
            text_color=Colors.PRIMARY,
            anchor="w",
        )
        self.status_label.grid(row=1, column=1, sticky="nw", padx=(0, 12), pady=(0, 10))

    # ------------------------------------------------------------------
    def update_status(self, text, color=Colors.PRIMARY):
        self.status_label.configure(text=str(text), text_color=color)
        self._stripe.configure(fg_color=color)


# ---------------------------------------------------------------------------
class StatCard(ctk.CTkFrame):
    """Compact canvas tile: mono uppercase label above, large value below."""

    def __init__(self, master, label, value="0", icon="", color=Colors.ACTION_BLUE, **kwargs):
        del icon  # unused in the new design
        kwargs.setdefault("height", 72)
        super().__init__(
            master,
            fg_color=Colors.CANVAS,
            corner_radius=6,
            border_width=1,
            border_color=Colors.HAIRLINE,
            **kwargs,
        )
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self,
            text=str(label).upper(),
            font=Fonts.mono_label(),
            text_color=Colors.MUTED,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 0))

        self.value_label = ctk.CTkLabel(
            self,
            text=str(value),
            font=Fonts.section(),
            text_color=Colors.PRIMARY,
            anchor="w",
        )
        self.value_label.grid(row=1, column=0, sticky="nw", padx=12, pady=(0, 8))

        self._accent_color = color

    def update_value(self, value):
        self.value_label.configure(text=str(value))
