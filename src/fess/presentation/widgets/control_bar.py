"""ARM / DISARM / EXIT controls — Cohere-style pill buttons.

* ARM    → primary near-black pill button (highest-priority action).
* DISARM → outlined pill button, transparent fill.
* EXIT   → muted text link, no fill, no border (secondary).
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from ..colors import Colors, Fonts


class ControlBar(ctk.CTkFrame):
    def __init__(
        self,
        master,
        *,
        on_arm: Callable[[], None],
        on_disarm: Callable[[], None],
        on_exit: Callable[[], None],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)

        # Primary CTA — near-black pill, 16px corner_radius (CTk pseudo-pill)
        self.arm_button = ctk.CTkButton(
            self,
            text="Arm system",
            font=Fonts.button(),
            height=44,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.BLACK,
            text_color=Colors.ON_DARK,
            border_width=0,
            corner_radius=22,   # pill
            command=on_arm,
        )
        self.arm_button.pack(fill="x", pady=(0, 10))

        # Secondary CTA — outlined pill, transparent fill
        self.disarm_button = ctk.CTkButton(
            self,
            text="Disarm",
            font=Fonts.button(),
            height=44,
            fg_color="transparent",
            hover_color=Colors.SOFT_STONE,
            text_color=Colors.PRIMARY,
            border_width=1,
            border_color=Colors.PRIMARY,
            corner_radius=22,
            command=on_disarm,
        )
        self.disarm_button.pack(fill="x", pady=(0, 12))

        # Tertiary action — text link
        self.exit_button = ctk.CTkButton(
            self,
            text="Exit application",
            font=Fonts.body(),
            height=28,
            fg_color="transparent",
            hover_color=Colors.CARD_BORDER,
            text_color=Colors.MUTED,
            border_width=0,
            corner_radius=4,
            command=on_exit,
        )
        self.exit_button.pack(fill="x")
