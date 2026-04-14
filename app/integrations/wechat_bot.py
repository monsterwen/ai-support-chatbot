"""WeChat Work (企业微信) bot integration.

Handles message callbacks from WeChat Work and sends replies via the
WeChat Work API.

Setup guide:
1. Register at https://work.weixin.qq.com/
2. Create an "Self-built Application" (自建应用)
3. Enable "Receive Messages" API and set callback URL to:
   https://your-domain/webhook/wechat
4. Copy Corp ID, Corp Secret, Agent ID, Token, EncodingAESKey into .env
"""

import hashlib
import logging
import time
import xml.etree.ElementTree as ET
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

WECHAT_API = "https://qyapi.weixin.qq.com/cgi-bin"


class WeChatBot:
    """Manages WeChat Work bot authentication and messaging."""

    def __init__(self) -> None:
        self._corp_id = settings.WECHAT_CORP_ID
        self._corp_secret = settings.WECHAT_CORP_SECRET
        self._agent_id = settings.WECHAT_AGENT_ID
        self._access_token: str = ""
        self._token_expires_at: float = 0

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def _refresh_token(self) -> None:
        """Obtain an access_token from WeChat Work API."""
        resp = httpx.get(
            f"{WECHAT_API}/gettoken",
            params={"corpid": self._corp_id, "corpsecret": self._corp_secret},
            timeout=10,
        )
        data = resp.json()
        if data.get("errcode") != 0:
            raise RuntimeError(f"WeChat Work auth failed: {data}")
        self._access_token = data["access_token"]
        self._token_expires_at = time.time() + data.get("expires_in", 7200) - 300

    @property
    def token(self) -> str:
        if time.time() >= self._token_expires_at:
            self._refresh_token()
        return self._access_token

    # ------------------------------------------------------------------
    # Sending messages
    # ------------------------------------------------------------------

    def send_text(self, user_id: str, text: str) -> dict:
        """Send a text message to a user."""
        resp = httpx.post(
            f"{WECHAT_API}/message/send",
            params={"access_token": self.token},
            json={
                "touser": user_id,
                "msgtype": "text",
                "agentid": int(self._agent_id),
                "text": {"content": text},
            },
            timeout=15,
        )
        return resp.json()

    # ------------------------------------------------------------------
    # Webhook verification & parsing
    # ------------------------------------------------------------------

    @staticmethod
    def verify_signature(
        token: str, timestamp: str, nonce: str, signature: str
    ) -> bool:
        """Verify the callback signature from WeChat Work."""
        parts = sorted([token, timestamp, nonce])
        computed = hashlib.sha1("".join(parts).encode()).hexdigest()
        return computed == signature

    @staticmethod
    def parse_xml_message(xml_body: str) -> dict[str, Any] | None:
        """Parse a WeChat Work XML callback into a dict.

        Returns None if the message is not a text type.
        """
        try:
            root = ET.fromstring(xml_body)
        except ET.ParseError:
            logger.error("Failed to parse WeChat XML body")
            return None

        msg_type = root.findtext("MsgType", "")
        if msg_type != "text":
            logger.info("Ignoring non-text WeChat message type: %s", msg_type)
            return None

        return {
            "from_user": root.findtext("FromUserName", ""),
            "to_user": root.findtext("ToUserName", ""),
            "content": root.findtext("Content", ""),
            "msg_id": root.findtext("MsgId", ""),
            "create_time": root.findtext("CreateTime", ""),
        }


# Module-level singleton
wechat_bot = WeChatBot()
