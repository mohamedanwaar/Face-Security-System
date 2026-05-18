"""Telegram notifier — runs an asyncio event loop on its own thread.

Direct port of the legacy ``TelegramBot`` class. Lifecycle and
threading model are preserved exactly: a daemon thread owns a new
asyncio loop, the bot's polling and outgoing alerts both run on that
loop, and ``send_alert`` schedules the coroutine from any thread via
``asyncio.run_coroutine_threadsafe``.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import Sequence

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Concrete :class:`NotifierPort` adapter backed by python-telegram-bot."""

    def __init__(
        self,
        token: str,
        chat_id: str,
        allowed_user_ids: Sequence[int] = (),
        on_armed_changed=None,
    ) -> None:
        self.token = token
        self.chat_id = chat_id
        self.allowed_user_ids = tuple(allowed_user_ids)
        self._on_armed_changed = on_armed_changed

        self._is_armed = False
        self.application = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.thread: threading.Thread | None = None
        self.running = False

    # ------------------------------------------------------------------
    @property
    def is_online(self) -> bool:
        return bool(self.loop and self.loop.is_running())

    @property
    def is_armed(self) -> bool:
        return self._is_armed

    @is_armed.setter
    def is_armed(self, value: bool) -> None:
        self._is_armed = bool(value)

    # ------------------------------------------------------------------
    def start(self) -> None:
        if not self.token or self.token == "your_token_here":
            logger.error("Invalid Telegram Token. Bot disabled.")
            return

        self.running = True
        self.thread = threading.Thread(target=self._thread_entry, daemon=True)
        self.thread.start()
        logger.info("Telegram Bot thread started.")

    def stop(self) -> None:
        # Daemon thread will die with the process; matches legacy behaviour.
        self.running = False

    # ------------------------------------------------------------------
    def _thread_entry(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self.loop = loop
        try:
            while True:
                try:
                    loop.run_until_complete(self._init_bot())
                    break
                except Exception as exc:  # noqa: BLE001
                    logger.error("Bot init failed (Network Issue?): %s. Retrying in 5s...", exc)
                    time.sleep(5)
            loop.run_forever()
        except Exception:  # noqa: BLE001
            logger.exception("Telegram Bot Thread Crashed")
        finally:
            try:
                loop.run_until_complete(self._shutdown_bot())
            except Exception:  # noqa: BLE001
                pass
            loop.close()
            logger.info("Telegram Bot loop closed.")

    async def _init_bot(self) -> None:
        from telegram import Update
        from telegram.ext import Application, CommandHandler

        logger.info("Initializing Telegram Bot...")
        self.application = Application.builder().token(self.token).build()
        self.application.add_handler(CommandHandler("start", self._start_cmd))
        self.application.add_handler(CommandHandler("arm", self._arm_cmd))
        self.application.add_handler(CommandHandler("disarm", self._disarm_cmd))

        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        logger.info("Telegram Bot is Online and Polling!")

    async def _shutdown_bot(self) -> None:
        if self.application:
            logger.info("Stopping Telegram Bot...")
            try:
                await self.application.updater.stop()
                await self.application.stop()
                await self.application.shutdown()
            except Exception:  # noqa: BLE001
                pass

    # ---- Command handlers --------------------------------------------
    def _unauthorized(self, user_id: int) -> bool:
        return bool(self.allowed_user_ids) and user_id not in self.allowed_user_ids

    async def _start_cmd(self, update, context):  # noqa: D401
        if self._unauthorized(update.effective_user.id):
            logger.warning("Unauthorized access attempt from ID: %s", update.effective_user.id)
            await update.message.reply_text("Unauthorized Access.")
            return
        await update.message.reply_text(
            "Falcon Eye Security System (FESS)\n\n"
            "Commands:\n"
            "/arm - Enable Detection Alerts\n"
            "/disarm - Disable Alerts (Monitoring Only)",
            parse_mode="Markdown",
        )

    async def _arm_cmd(self, update, context):  # noqa: D401
        if self._unauthorized(update.effective_user.id):
            logger.warning("Unauthorized ARM attempt from ID: %s", update.effective_user.id)
            return
        self.is_armed = True
        if self._on_armed_changed:
            try:
                self._on_armed_changed(True)
            except Exception:  # noqa: BLE001
                logger.exception("on_armed_changed callback failed")
        await update.message.reply_text(
            "*System ARMED.* Monitoring for intruders.", parse_mode="Markdown"
        )
        logger.info("System Armed via Telegram by %s", update.effective_user.first_name)

    async def _disarm_cmd(self, update, context):  # noqa: D401
        if self._unauthorized(update.effective_user.id):
            logger.warning("Unauthorized DISARM attempt from ID: %s", update.effective_user.id)
            return
        self.is_armed = False
        if self._on_armed_changed:
            try:
                self._on_armed_changed(False)
            except Exception:  # noqa: BLE001
                logger.exception("on_armed_changed callback failed")
        await update.message.reply_text(
            "*System DISARMED.* Alerts paused.", parse_mode="Markdown"
        )
        logger.info("System Disarmed via Telegram by %s", update.effective_user.first_name)

    # ---- Alert plumbing ----------------------------------------------
    async def _send_alert_coroutine(self, image_path: str, message: str) -> None:
        try:
            if not self.chat_id:
                logger.warning("Cannot send alert: CHAT_ID not set.")
                return
            with open(image_path, "rb") as photo:
                await self.application.bot.send_photo(
                    chat_id=self.chat_id, photo=photo, caption=message
                )
            logger.info("Alert sent to %s", self.chat_id)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to send Telegram alert")

    def send_alert(self, image_path: str, message: str) -> None:
        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._send_alert_coroutine(image_path, message), self.loop
            )
        else:
            logger.warning("Telegram Bot loop is not running. Alert skipped.")
