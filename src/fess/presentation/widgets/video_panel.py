"""Video display panel.

Receives an annotated BGR frame (overlays already drawn by the
surveillance service), converts to RGB, performs an
aspect-ratio-preserving resize, and renders via CustomTkinter. No cv2
or other AI-stack imports live here.
"""

from __future__ import annotations

import customtkinter as ctk
import numpy as np
from PIL import Image

from ..colors import Colors


class VideoPanel(ctk.CTkFrame):
    """A CTk frame that displays the live feed."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=Colors.BG_CARD, corner_radius=10, **kwargs)
        self.label = ctk.CTkLabel(self, text="")
        self.label.pack(expand=True, fill="both", padx=0, pady=0)

    # ------------------------------------------------------------------
    def render(self, frame: np.ndarray) -> None:
        """Display the (already-annotated) BGR frame."""
        # BGR -> RGB via numpy slicing (no cv2 dependency).
        rgb_frame = frame[:, :, ::-1]
        pil_image = Image.fromarray(rgb_frame)

        display_w = self.winfo_width()
        display_h = self.winfo_height()
        if display_w > 10 and display_h > 10:
            frame_h, frame_w = rgb_frame.shape[:2]
            frame_ratio = frame_w / frame_h
            widget_ratio = display_w / display_h
            if frame_ratio > widget_ratio:
                new_w = display_w
                new_h = int(display_w / frame_ratio)
            else:
                new_h = display_h
                new_w = int(display_h * frame_ratio)
            pil_image = pil_image.resize((new_w, new_h), Image.Resampling.LANCZOS)

        ctk_image = ctk.CTkImage(
            light_image=pil_image, dark_image=pil_image, size=pil_image.size
        )
        self.label.configure(image=ctk_image)
        # Hold a reference to defeat GC.
        self.label.image = ctk_image  # type: ignore[attr-defined]
