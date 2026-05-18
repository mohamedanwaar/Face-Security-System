"""Main CustomTkinter window — Cohere-flavoured light theme.

White editorial canvas, a slim top bar with the wordmark and a mono
timestamp, a generous video panel on the left, and a tabbed
control surface on the right with editorial spacing.
"""

from __future__ import annotations

import logging
from datetime import datetime

import customtkinter as ctk

from ..application.events import (
    TOPIC_ERROR,
    TOPIC_LOG,
    TOPIC_STATE,
)
from ..container import Container
from ..domain.enums import SystemMode
from .colors import Brand, Colors, Fonts
from .view_models import TkEventBridge
from .views.dashboard_view import DashboardView
from .views.gallery_view import GalleryView
from .views.settings_view import SettingsView
from .widgets.video_panel import VideoPanel

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
class FESSApp(ctk.CTk):
    """Top-level window. One per process."""

    def __init__(self, container: Container) -> None:
        super().__init__()
        self.container = container
        self.settings = container.settings
        self.surveillance = container.surveillance

        # ---- Window setup ------------------------------------------------
        self.title(f"{Brand.WORDMARK}  —  {Brand.TAGLINE}")
        window_width, window_height = 1240, 760
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        cx = int((screen_width - window_width) / 2)
        cy = int((screen_height - window_height) / 2)
        self.geometry(f"{window_width}x{window_height}+{cx}+{cy}")
        self.bind("<Escape>", lambda e: self.attributes("-fullscreen", False))

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=Colors.CANVAS)

        # ---- Run flag ----------------------------------------------------
        self.running = True

        # ---- Build UI ----------------------------------------------------
        self._build_ui()

        # ---- Wire event bus to widgets ----------------------------------
        self._bridge = TkEventBridge(self, container.event_bus)
        self._bridge.on(TOPIC_STATE, self._on_state)
        self._bridge.on(TOPIC_LOG, self._on_log)
        self._bridge.on(TOPIC_ERROR, self._on_error)

        # ---- Initial badges + log lines ---------------------------------
        self._refresh_initial_state()

        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        logger.info("%s — dashboard ready.", Brand.WORDMARK)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=7)
        self.grid_columnconfigure(1, weight=3)

        # ---- Announcement bar (slim near-black) -------------------------
        announcement = ctk.CTkFrame(
            self, fg_color=Colors.BLACK, height=28, corner_radius=0
        )
        announcement.grid(row=0, column=0, columnspan=2, sticky="ew")
        announcement.grid_propagate(False)
        ctk.CTkLabel(
            announcement,
            text="AI-POWERED SURVEILLANCE   ·   ALPHA",
            font=Fonts.mono_label(),
            text_color=Colors.ON_DARK,
        ).pack(pady=6)

        # ---- Header bar (white, hairline underline) ---------------------
        header = ctk.CTkFrame(
            self, fg_color=Colors.CANVAS, height=72, corner_radius=0
        )
        header.grid(row=1, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)

        # Brand
        brand_frame = ctk.CTkFrame(header, fg_color="transparent")
        brand_frame.pack(side="left", padx=28, pady=16)
        ctk.CTkLabel(
            brand_frame,
            text=Brand.WORDMARK,
            font=Fonts.display(),
            text_color=Colors.PRIMARY,
        ).pack(side="left")
        ctk.CTkLabel(
            brand_frame,
            text=Brand.TAGLINE,
            font=Fonts.body(),
            text_color=Colors.MUTED,
        ).pack(side="left", padx=(14, 0), pady=(10, 0))

        # Timestamp on the right
        self.time_label = ctk.CTkLabel(
            header,
            text=datetime.now().strftime("%a  %d %b  %H:%M:%S"),
            font=Fonts.mono_label(),
            text_color=Colors.MUTED,
        )
        self.time_label.pack(side="right", padx=28)

        # Hairline underline below header
        hairline = ctk.CTkFrame(self, fg_color=Colors.HAIRLINE, height=1)
        hairline.grid(row=1, column=0, columnspan=2, sticky="sew")

        # ---- Left: video feed --------------------------------------------
        video_container = ctk.CTkFrame(self, fg_color=Colors.CANVAS)
        video_container.grid(row=2, column=0, padx=(16, 8), pady=(12, 16), sticky="nsew")
        video_container.grid_rowconfigure(1, weight=1)
        video_container.grid_columnconfigure(0, weight=1)

        # Video card header — uppercase mono label + hairline below
        video_header = ctk.CTkFrame(video_container, fg_color="transparent", height=32)
        video_header.grid(row=0, column=0, sticky="ew")
        video_header.grid_propagate(False)
        ctk.CTkLabel(
            video_header,
            text="LIVE FEED",
            font=Fonts.mono_label(),
            text_color=Colors.MUTED,
            anchor="w",
        ).pack(side="left")
        self.recording_indicator = ctk.CTkLabel(
            video_header,
            text="",
            font=Fonts.mono_label(),
            text_color=Colors.CORAL,
        )
        self.recording_indicator.pack(side="right")
        hr = ctk.CTkFrame(video_container, fg_color=Colors.HAIRLINE, height=1)
        hr.grid(row=0, column=0, sticky="sew", pady=(0, 0))

        # Rounded video panel container — soft-stone for letterbox bars
        video_card = ctk.CTkFrame(
            video_container,
            fg_color=Colors.SOFT_STONE,
            corner_radius=16,
            border_width=0,
        )
        video_card.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        video_card.grid_rowconfigure(0, weight=1)
        video_card.grid_columnconfigure(0, weight=1)
        self.video_panel = VideoPanel(video_card)
        self.video_panel.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # ---- Right: tabs -------------------------------------------------
        tabs_container = ctk.CTkFrame(self, fg_color=Colors.CANVAS)
        tabs_container.grid(row=2, column=1, padx=(8, 16), pady=(12, 16), sticky="nsew")
        tabs_container.grid_rowconfigure(0, weight=1)
        tabs_container.grid_columnconfigure(0, weight=1)

        # Tabs: selected = canvas-white pill with PRIMARY text and a 1px
        # hairline shadow via segmented_button_fg_color (which acts as the
        # tab-bar background). Unselected = soft-stone with PRIMARY text.
        # This keeps text always visible on both states.
        self.tab_view = ctk.CTkTabview(
            tabs_container,
            fg_color=Colors.CANVAS,
            segmented_button_fg_color=Colors.SOFT_STONE,
            segmented_button_selected_color=Colors.CANVAS,
            segmented_button_selected_hover_color=Colors.CANVAS,
            segmented_button_unselected_color=Colors.SOFT_STONE,
            segmented_button_unselected_hover_color=Colors.HAIRLINE,
            text_color=Colors.PRIMARY,
            text_color_disabled=Colors.MUTED,
            border_width=0,
            corner_radius=18,
        )
        self.tab_view.grid(row=0, column=0, sticky="nsew")

        tab_controls = self.tab_view.add("Controls")
        tab_gallery = self.tab_view.add("Gallery")
        tab_settings = self.tab_view.add("Settings")

        self.dashboard = DashboardView(
            tab_controls,
            on_arm=self._arm,
            on_disarm=self._disarm,
            on_exit=self.on_closing,
        )
        self.gallery = GalleryView(tab_gallery, logs_dir=self.settings.logs_dir)
        self.settings_view = SettingsView(
            tab_settings,
            camera=self.container.camera,
            face_recognizer=self.container.face_recognizer,
            known_faces_dir=self.settings.known_faces_dir,
            initial_sound_enabled=True,
            initial_confidence=self.settings.confidence_threshold,
            initial_cooldown=self.settings.alert_cooldown,
            on_sound_toggle=self.surveillance.set_sound_enabled,
            on_confidence_change=self.surveillance.set_confidence_threshold,
            on_cooldown_change=self.surveillance.set_cooldown,
            on_log=self.dashboard.add_log,
        )

    # ------------------------------------------------------------------
    def _refresh_initial_state(self) -> None:
        self.dashboard.add_log("System ready.", "success")
        self.dashboard.add_log("Camera connected and streaming.", "success")
        if self.container.face_recognizer.is_available:
            known = len(getattr(self.container.face_recognizer, "_names", []))
            self.dashboard.add_log(
                f"Face recognition online — {known} known face(s).",
                "success",
            )
        else:
            self.dashboard.add_log(
                "Face recognition unavailable — using null recognizer.",
                "warning",
            )

        if self.container.notifier.is_online:
            self.dashboard.add_log("Telegram bot connected.", "success")
        else:
            self.dashboard.add_log("Telegram bot offline.", "warning")

        self.dashboard.add_log(
            "Auto-armed — actively monitoring for intrusions.", "info"
        )
        self.dashboard.apply_state(self.surveillance.state)

    # ------------------------------------------------------------------
    # Loop + actions
    # ------------------------------------------------------------------
    def start_system(self) -> None:
        """Begin the per-tick video update loop. Called after PIN unlock."""
        self.update_frame()

    def update_frame(self) -> None:
        if not self.running:
            return
        try:
            self.time_label.configure(
                text=datetime.now().strftime("%a  %d %b  %H:%M:%S")
            )
            frame = self.surveillance.process_once()
            if frame is not None:
                self.video_panel.render(frame)
        except Exception:  # noqa: BLE001
            logger.exception("Error in update_frame loop")
        if self.running:
            self.after(10, self.update_frame)

    # ------------------------------------------------------------------
    def _arm(self) -> None:
        self.surveillance.arm()
        self.dashboard.add_log("Armed — active monitoring enabled.", "success")

    def _disarm(self) -> None:
        self.surveillance.disarm()
        self.dashboard.add_log("Disarmed — passive monitoring only.", "info")

    def on_closing(self) -> None:
        logger.info("Closing application...")
        self.running = False
        self.container.shutdown()
        try:
            self.destroy()
        except Exception:  # noqa: BLE001
            pass
        logger.info("Application closed.")

    # ------------------------------------------------------------------
    # Event-bus handlers (already marshalled onto the Tk thread)
    # ------------------------------------------------------------------
    def _on_state(self, state) -> None:
        self.dashboard.apply_state(state)
        # Show / hide the live REC indicator dot on the video header.
        if state.is_recording:
            self.recording_indicator.configure(
                text="● REC", text_color=Colors.CORAL
            )
        else:
            self.recording_indicator.configure(text="")
        # Refresh gallery whenever a new alert is stored.
        if state.alerts_sent and state.alerts_sent != getattr(self, "_last_alert_count", 0):
            self._last_alert_count = state.alerts_sent
            try:
                self.gallery.refresh()
            except Exception:  # noqa: BLE001
                logger.exception("Gallery refresh failed")

    def _on_log(self, payload) -> None:
        if not payload:
            return
        message, level = payload
        self.dashboard.add_log(message, level)

    def _on_error(self, message: str) -> None:
        self.dashboard.add_log(message, "critical")


# ---------------------------------------------------------------------------
class PinDialog(ctk.CTkToplevel):
    """A friendly, on-brand PIN dialog."""

    def __init__(self, parent, pin: str) -> None:
        super().__init__(parent)
        self.expected_pin = pin
        self.title(f"{Brand.WORDMARK} — sign in")
        self.geometry("360x260")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color=Colors.CANVAS)

        # Wordmark
        ctk.CTkLabel(
            self,
            text=Brand.WORDMARK,
            font=Fonts.display(),
            text_color=Colors.PRIMARY,
        ).pack(pady=(28, 4))
        ctk.CTkLabel(
            self,
            text="Enter your PIN to unlock.",
            font=Fonts.body(),
            text_color=Colors.SLATE,
        ).pack(pady=(0, 18))

        self.pin_entry = ctk.CTkEntry(
            self,
            show="•",
            width=220,
            justify="center",
            font=Fonts.card(),
            fg_color=Colors.CANVAS,
            text_color=Colors.INK,
            border_color=Colors.HAIRLINE,
            border_width=1,
            corner_radius=4,
            height=40,
        )
        self.pin_entry.pack(pady=(0, 14))
        self.pin_entry.focus()
        self.pin_entry.bind("<Return>", lambda e: self.check_pin())

        self.submit_btn = ctk.CTkButton(
            self,
            text="Unlock",
            command=self.check_pin,
            font=Fonts.button(),
            height=40,
            width=140,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.BLACK,
            text_color=Colors.ON_DARK,
            corner_radius=20,
        )
        self.submit_btn.pack(pady=(0, 16))

        self.success = False
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def check_pin(self) -> None:
        if self.pin_entry.get() == self.expected_pin:
            self.success = True
            self.destroy()
        else:
            self.pin_entry.configure(border_color=Colors.CORAL)
            self.pin_entry.delete(0, "end")


# ---------------------------------------------------------------------------
def run_app(container: Container) -> None:
    """Build the window and enter the Tk main loop (with PIN gate)."""
    app = FESSApp(container)
    app.withdraw()

    def show_pin_dialog() -> None:
        dialog = PinDialog(app, pin=container.settings.gui_pin)
        app.wait_window(dialog)
        if dialog.success:
            app.deiconify()
            try:
                app.state("zoomed")
            except Exception:  # noqa: BLE001
                pass
            app.after(200, app.start_system)
        else:
            app.destroy()

    app.after(300, show_pin_dialog)
    app.mainloop()
