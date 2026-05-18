"""Dashboard tab — Cohere-flavoured editorial layout.

Status badges → soft-stone cards with a coloured stripe.
Stat cards → canvas tiles with hairline borders and large numerals.
Section headers → uppercase mono labels above a thin hairline rule.
Activity log → monospaced, on a soft-stone surface, friendly icons.
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable

import customtkinter as ctk

from ...domain.entities import SystemState
from ...domain.enums import SystemMode, ThreatLevel
from ..colors import Colors, Fonts
from ..widgets.control_bar import ControlBar
from ..widgets.status_badge import StatCard, StatusBadge


class DashboardView:
    def __init__(
        self,
        parent,
        *,
        on_arm: Callable[[], None],
        on_disarm: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> None:
        parent.configure(fg_color=Colors.CANVAS)
        parent.grid_columnconfigure(0, weight=1)

        # ---- System status ------------------------------------------------
        _section_header(parent, "System status")

        status_grid = ctk.CTkFrame(parent, fg_color="transparent")
        status_grid.pack(fill="x", pady=(0, 12))
        status_grid.grid_columnconfigure(0, weight=1)

        self.armed_badge = StatusBadge(
            status_grid, icon=None, label="System mode",
            status_text="Armed",
        )
        self.armed_badge.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.armed_badge.update_status("Armed", Colors.DEEP_GREEN)

        self.telegram_badge = StatusBadge(
            status_grid, icon=None, label="Telegram bot",
            status_text="Offline",
        )
        self.telegram_badge.grid(row=1, column=0, sticky="ew")

        # ---- Statistics ---------------------------------------------------
        _section_header(parent, "Statistics")

        stats_container = ctk.CTkFrame(parent, fg_color="transparent")
        stats_container.pack(fill="x", pady=(0, 12))
        stats_container.grid_columnconfigure((0, 1), weight=1)

        self.stat_detections = StatCard(
            stats_container, label="Detections",
            value="0", color=Colors.PRIMARY,
        )
        self.stat_detections.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))

        self.stat_authorized = StatCard(
            stats_container, label="Authorized",
            value="0", color=Colors.DEEP_GREEN,
        )
        self.stat_authorized.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 4))

        self.stat_intruders = StatCard(
            stats_container, label="Intruders",
            value="0", color=Colors.CORAL,
        )
        self.stat_intruders.grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=0)

        self.stat_alerts = StatCard(
            stats_container, label="Alerts sent",
            value="0", color=Colors.ACTION_BLUE,
        )
        self.stat_alerts.grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=0)

        # ---- Controls -----------------------------------------------------
        _section_header(parent, "Controls")
        self.control_bar = ControlBar(
            parent,
            on_arm=on_arm,
            on_disarm=on_disarm,
            on_exit=on_exit,
        )
        self.control_bar.pack(fill="x", pady=(0, 12))

        # ---- Activity log -------------------------------------------------
        _section_header(parent, "Activity log")
        log_frame = ctk.CTkFrame(
            parent,
            fg_color=Colors.SOFT_STONE,
            corner_radius=6,
            border_width=0,
        )
        log_frame.pack(fill="both", expand=True)
        self.log_box = ctk.CTkTextbox(
            log_frame,
            font=Fonts.mono_body(),
            wrap="word",
            fg_color=Colors.SOFT_STONE,
            text_color=Colors.INK,
            border_width=0,
            corner_radius=0,
            height=120,
        )
        self.log_box.pack(fill="both", expand=True, padx=10, pady=10)

    # ------------------------------------------------------------------
    def apply_state(self, state: SystemState) -> None:
        """Refresh badges + stat cards from a :class:`SystemState`."""
        if state.mode is SystemMode.ARMED:
            self.armed_badge.update_status("Armed", Colors.DEEP_GREEN)
        else:
            self.armed_badge.update_status("Standby", Colors.MUTED)

        self.telegram_badge.update_status(
            "Online" if state.telegram_online else "Offline",
            Colors.DEEP_GREEN if state.telegram_online else Colors.MUTED,
        )

        self.stat_detections.update_value(state.total_detections)
        self.stat_authorized.update_value(state.authorized_count)
        self.stat_intruders.update_value(state.intruder_count)
        self.stat_alerts.update_value(state.alerts_sent)

    # ------------------------------------------------------------------
    def add_log(self, message: str, level: str = "info") -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        color_map = {
            "info": Colors.ACTION_BLUE,
            "success": Colors.DEEP_GREEN,
            "warning": Colors.WARNING,
            "critical": Colors.CORAL,
        }
        prefix_map = {
            "info": "INFO",
            "success": " OK ",
            "warning": "WARN",
            "critical": "CRIT",
        }
        color = color_map.get(level, Colors.INK)
        prefix = prefix_map.get(level, "----")

        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"{timestamp}  ", "timestamp")
        self.log_box.insert("end", f"{prefix}  ", level + "_prefix")
        self.log_box.insert("end", f"{message}\n", level)
        self.log_box.tag_config("timestamp", foreground=Colors.MUTED)
        self.log_box.tag_config(level + "_prefix", foreground=color)
        self.log_box.tag_config(level, foreground=Colors.INK)
        self.log_box.see("end")
        self.log_box.configure(state="disabled")


def _section_header(parent, text: str) -> None:
    header_frame = ctk.CTkFrame(parent, fg_color="transparent", height=22)
    header_frame.pack(fill="x", pady=(10, 4))
    header_frame.pack_propagate(False)
    ctk.CTkLabel(
        header_frame,
        text=text.upper(),
        font=Fonts.mono_label(),
        text_color=Colors.MUTED,
        anchor="w",
    ).pack(side="left", fill="x")
    # Thin hairline under the label — full width.
    separator = ctk.CTkFrame(parent, fg_color=Colors.HAIRLINE, height=1)
    separator.pack(fill="x", pady=(0, 6))


# Re-export ThreatLevel so app.py can use it without an extra import path.
__all__ = ["DashboardView", "ThreatLevel"]
