"""Settings tab — Cohere-flavoured form layout.

Mono uppercase section labels, thin hairline dividers, sliders with
captioned values, and a Capture-and-Add row styled as a contact form.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable

import customtkinter as ctk

from ...application.ports import CameraPort, FaceRecognizerPort
from ..colors import Colors, Fonts

logger = logging.getLogger(__name__)


class SettingsView:
    def __init__(
        self,
        parent,
        *,
        camera: CameraPort,
        face_recognizer: FaceRecognizerPort,
        known_faces_dir: Path,
        initial_sound_enabled: bool,
        initial_confidence: float,
        initial_cooldown: int,
        on_sound_toggle: Callable[[bool], None],
        on_confidence_change: Callable[[float], None],
        on_cooldown_change: Callable[[int], None],
        on_log: Callable[[str, str], None],
    ) -> None:
        self.camera = camera
        self.face_recognizer = face_recognizer
        self.known_faces_dir = Path(known_faces_dir)

        self.on_sound_toggle = on_sound_toggle
        self.on_confidence_change = on_confidence_change
        self.on_cooldown_change = on_cooldown_change
        self.on_log = on_log

        parent.configure(fg_color=Colors.CANVAS)
        parent.grid_columnconfigure(0, weight=1)

        # ---- Audio alarm -------------------------------------------------
        _section_header(parent, "Audio alarm")
        self.sound_switch = ctk.CTkSwitch(
            parent,
            text="Play siren on critical alerts",
            command=self._toggle_sound,
            onvalue=True,
            offvalue=False,
            font=Fonts.body(),
            text_color=Colors.INK,
            progress_color=Colors.DEEP_GREEN,
            button_color=Colors.CANVAS,
            fg_color=Colors.HAIRLINE,
        )
        if initial_sound_enabled:
            self.sound_switch.select()
        self.sound_switch.pack(pady=(4, 16), anchor="w", padx=4)

        # ---- Sensitivity -------------------------------------------------
        _section_header(parent, "Sensitivity")

        self.conf_value_label = ctk.CTkLabel(
            parent,
            text=f"Detection confidence — {initial_confidence:.2f}",
            font=Fonts.body(),
            text_color=Colors.INK,
        )
        self.conf_value_label.pack(anchor="w", padx=4, pady=(4, 4))
        self.conf_slider = ctk.CTkSlider(
            parent,
            from_=0.1,
            to=1.0,
            number_of_steps=9,
            command=self._update_conf,
            progress_color=Colors.PRIMARY,
            button_color=Colors.PRIMARY,
            button_hover_color=Colors.BLACK,
            fg_color=Colors.HAIRLINE,
        )
        self.conf_slider.set(initial_confidence)
        self.conf_slider.pack(fill="x", padx=4, pady=(0, 18))

        self.cooldown_value_label = ctk.CTkLabel(
            parent,
            text=f"Alert cooldown — {int(initial_cooldown)}s between phone alerts",
            font=Fonts.body(),
            text_color=Colors.INK,
        )
        self.cooldown_value_label.pack(anchor="w", padx=4, pady=(4, 4))
        self.cooldown_slider = ctk.CTkSlider(
            parent,
            from_=5,
            to=60,
            number_of_steps=11,
            command=self._update_cooldown,
            progress_color=Colors.PRIMARY,
            button_color=Colors.PRIMARY,
            button_hover_color=Colors.BLACK,
            fg_color=Colors.HAIRLINE,
        )
        self.cooldown_slider.set(initial_cooldown)
        self.cooldown_slider.pack(fill="x", padx=4, pady=(0, 20))

        # ---- Add face ----------------------------------------------------
        _section_header(parent, "Add authorized person")

        form_card = ctk.CTkFrame(
            parent,
            fg_color=Colors.SOFT_STONE,
            corner_radius=12,
            border_width=0,
        )
        form_card.pack(fill="x", padx=0, pady=(4, 8))

        ctk.CTkLabel(
            form_card,
            text="Name",
            font=Fonts.mono_label(),
            text_color=Colors.MUTED,
            anchor="w",
        ).pack(fill="x", padx=18, pady=(16, 4))
        self.new_person_name = ctk.CTkEntry(
            form_card,
            placeholder_text="e.g. Mariam",
            font=Fonts.body(),
            text_color=Colors.INK,
            fg_color=Colors.CANVAS,
            border_color=Colors.HAIRLINE,
            border_width=1,
            corner_radius=4,
            height=36,
        )
        self.new_person_name.pack(fill="x", padx=18, pady=(0, 12))

        ctk.CTkButton(
            form_card,
            text="Capture & add",
            font=Fonts.button(),
            command=self._capture_new_face,
            height=40,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.BLACK,
            text_color=Colors.ON_DARK,
            border_width=0,
            corner_radius=20,
        ).pack(fill="x", padx=18, pady=(0, 8))

        ctk.CTkLabel(
            form_card,
            text="Tip: stand in front of the camera and look straight ahead.",
            font=Fonts.caption(),
            text_color=Colors.SLATE,
            anchor="w",
            justify="left",
        ).pack(fill="x", padx=18, pady=(0, 16))

    # ------------------------------------------------------------------
    def _toggle_sound(self) -> None:
        enabled = bool(self.sound_switch.get())
        self.on_sound_toggle(enabled)
        self.on_log(
            f"Siren {'enabled' if enabled else 'disabled'}.", "info"
        )

    def _update_conf(self, value: float) -> None:
        v = float(value)
        self.conf_value_label.configure(text=f"Detection confidence — {v:.2f}")
        self.on_confidence_change(v)

    def _update_cooldown(self, value: float) -> None:
        seconds = int(value)
        self.cooldown_value_label.configure(
            text=f"Alert cooldown — {seconds}s between phone alerts"
        )
        self.on_cooldown_change(seconds)

    def _capture_new_face(self) -> None:
        name = self.new_person_name.get().strip()
        if not name:
            self.on_log("Please enter a name first.", "warning")
            return

        frame = self.camera.read()
        if frame is None:
            self.on_log("Camera not ready — try again in a second.", "critical")
            return

        try:
            self.face_recognizer.save_known_face(frame, name)
            self.on_log(f"Saved photo for {name}.", "success")
            self.on_log(f"{name} is now authorized.", "success")
            self.new_person_name.delete(0, "end")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to add face")
            self.on_log(f"Error adding face: {exc}", "critical")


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
    ).pack(side="left", padx=(2, 0))
    separator = ctk.CTkFrame(parent, fg_color=Colors.HAIRLINE, height=1)
    separator.pack(fill="x", pady=(0, 6))
