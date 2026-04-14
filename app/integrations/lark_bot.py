"""Lark / Feishu (飞书) bot integration.

Handles incoming messages from Lark via webhook, sends replies back
using the Lark Open API. Works with both Feishu (China) and Lark (international).

Setup guide:
1. Create an app at https://open.feishu.cn/ (or open.larksuite.com)
2. Enable "Bot" capability
3. Subscribe to "Message Received" event (im.message.receive_v1)
4. Set the webhook URL to: https://your-domain/webhook/lark
5. Copy App ID, App Secret, Verification Token into .env
"""

import hashlib
import logging
import time
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Feishu API base (use open.larksuite.com for international Lark)
FEISHU_API = "https://open.feishu.cn/open-apis"


class LarkBot:
    """Manages Lark bot authentication and message sending."""

    def __init__(self) -> None:
        self._app_id = settings.LARK_APP_ID
        self._app_secret = settings.LARK_APP_SECRET
        self._tenant_token: str = ""
        self._token_expires_at: float = 0

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def _refresh_token(self) -> None:
        """Obtain a tenant_access_token from Lark."""
        resp = httpx.post(
            f"{FEISHU_API}/auth/v3/tenant_access_token/internal",
            json={"app_id": self._app_id, "app_secret": self._app_secret},
            timeout=10,
        )
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"Lark auth failed: {data}")
        self._tenant_token = data["tenant_access_token"]
        self._token_expires_at = time.time() + data.get("expire", 7200) - 300

    @property
    def token(self) -> str:
        if time.time() >= self._token_expires_at:
            self._refresh_token()
        return self._tenant_token

    # ------------------------------------------------------------------
    # Sending messages
    # ------------------------------------------------------------------

    def reply(self, message_id: str, text: str) -> dict:
        """Reply to a specific message in the conversation."""
        resp = httpx.post(
            f"{FEISHU_API}/im/v1/messages/{message_id}/reply",
            headers={"Authorization": f"Bearer {self.token}"},
            json={
                "msg_type": "text",
                "content": f'{{"text": "{text}"}}',
            },
            timeout=15,
        )
        return resp.json()

    def send_to_chat(self, chat_id: str, text: str) -> dict:
        """Send a message to a chat (group or direct)."""
        resp = httpx.post(
            f"{FEISHU_API}/im/v1/messages",
            headers={"Authorization": f"Bearer {self.token}"},
            params={"receive_id_type": "chat_id"},
            json={
                "receive_id": chat_id,
                "msg_type": "text",
                "content": f'{{"text": "{text}"}}',
            },
            timeout=15,
        )
        return resp.json()

    # ------------------------------------------------------------------
    # Webhook verification
    # ------------------------------------------------------------------

    @staticmethod
    def parse_event(body: dict[str, Any]) -> dict[str, Any] | None:
        """Extract a user message from a Lark event callback.

        Returns None for non-message events (e.g. url_verification).
        """
        # Lark sends a challenge on first setup
        if body.get("type") == "url_verification":
            return None

        event = body.get("event", {})
        message = event.get("message", {})
        if not message:
            return None

        # Only handle text messages
        msg_type = message.get("message_type")
        if msg_type != "text":
            logger.info("Ignoring non-text Lark message type: %s", msg_type)
            return None

        import json
        content = json.loads(message.get("content", "{}"))

        return {
            "message_id": message.get("message_id", ""),
            "chat_id": message.get("chat_id", ""),
            "text": content.get("text", ""),
            "sender_id": event.get("sender", {}).get("sender_id", {}).get("open_id", ""),
        }


# Module-level singleton
lark_bot = LarkBot()
