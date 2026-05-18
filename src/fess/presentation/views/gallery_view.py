"""Evidence-gallery tab — Cohere-flavoured editorial cards.

Snapshots show as rounded image cards on the canvas, with a tiny mono
timestamp underneath. A pill-outline refresh control sits at the
bottom.
"""

from __future__ import annotations

import glob
import logging
from pathlib import Path

import customtkinter as ctk
from PIL import Image

from ..colors import Colors, Fonts

logger = logging.getLogger(__name__)


class GalleryView:
    """Builds and refreshes the Gallery tab."""

    MAX_ITEMS = 20

    def __init__(self, parent, logs_dir: Path) -> None:
        self.logs_dir = Path(logs_dir)
        parent.configure(fg_color=Colors.CANVAS)
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        # Section header in editorial style
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(8, 8))
        ctk.CTkLabel(
            header,
            text="EVIDENCE",
            font=Fonts.mono_label(),
            text_color=Colors.MUTED,
            anchor="w",
        ).pack(side="left", padx=(2, 0))
        self.count_label = ctk.CTkLabel(
            header,
            text="",
            font=Fonts.mono_label(),
            text_color=Colors.MUTED,
        )
        self.count_label.pack(side="right", padx=(0, 2))

        separator = ctk.CTkFrame(parent, fg_color=Colors.HAIRLINE, height=1)
        separator.grid(row=0, column=0, sticky="sew", pady=(0, 0))

        self.scroll_frame = ctk.CTkScrollableFrame(
            parent, fg_color=Colors.CANVAS, corner_radius=0
        )
        self.scroll_frame.grid(row=1, column=0, sticky="nsew", pady=(8, 8))

        # Outlined pill refresh button — Cohere editorial style
        self.refresh_button = ctk.CTkButton(
            parent,
            text="Refresh",
            command=self.refresh,
            font=Fonts.button(),
            height=36,
            fg_color="transparent",
            hover_color=Colors.SOFT_STONE,
            text_color=Colors.PRIMARY,
            border_width=1,
            border_color=Colors.PRIMARY,
            corner_radius=18,
            width=120,
        )
        self.refresh_button.grid(row=2, column=0, pady=(8, 12))

        self.refresh()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        images = sorted(
            glob.glob(str(self.logs_dir / "*.jpg")), reverse=True
        )[: self.MAX_ITEMS]

        self.count_label.configure(
            text=f"{len(images)} ITEM{'S' if len(images) != 1 else ''}"
        )

        if not images:
            empty = ctk.CTkFrame(
                self.scroll_frame, fg_color=Colors.SOFT_STONE,
                corner_radius=8, border_width=0,
            )
            empty.pack(fill="x", pady=12)
            ctk.CTkLabel(
                empty,
                text="No alerts yet — the gallery will fill as breaches occur.",
                font=Fonts.body(),
                text_color=Colors.SLATE,
            ).pack(padx=16, pady=20)
            return

        for img_path in images:
            try:
                pil_img = Image.open(img_path)
                pil_img.thumbnail((280, 220))
                ctk_img = ctk.CTkImage(
                    light_image=pil_img, dark_image=pil_img, size=pil_img.size
                )

                card = ctk.CTkFrame(
                    self.scroll_frame,
                    fg_color=Colors.CANVAS,
                    corner_radius=8,
                    border_width=1,
                    border_color=Colors.HAIRLINE,
                )
                card.pack(pady=6, padx=4, fill="x")

                label = ctk.CTkLabel(card, image=ctk_img, text="")
                label.pack(padx=10, pady=(10, 6))

                # Tiny mono filename
                name = Path(img_path).name
                ctk.CTkLabel(
                    card,
                    text=name.replace("alert_", "").replace(".jpg", ""),
                    font=Fonts.mono_label(),
                    text_color=Colors.MUTED,
                ).pack(pady=(0, 10))
            except Exception:  # noqa: BLE001
                logger.exception("Failed to load gallery image %s", img_path)
