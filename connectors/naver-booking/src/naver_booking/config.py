"""Configuration loader — IMAP credentials from secrets.json or env."""
from __future__ import annotations
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class ImapConfig:
    host: str
    port: int
    user: str
    password: str
    mailbox: str = "INBOX"


_SECRETS_PATH = Path("~/.openclaw/secrets.json").expanduser()
_SECRETS_KEY = "naver_booking_imap"


def load() -> ImapConfig:
    """secrets.json 우선, 없으면 환경변수."""
    if _SECRETS_PATH.exists():
        try:
            data = json.loads(_SECRETS_PATH.read_text(encoding="utf-8"))
            block = data.get(_SECRETS_KEY)
            if block:
                return ImapConfig(
                    host=block["host"],
                    port=int(block.get("port", 993)),
                    user=block["user"],
                    password=block["password"],
                    mailbox=block.get("mailbox", "INBOX"),
                )
        except (json.JSONDecodeError, KeyError):
            pass

    host = os.environ.get("NAVER_BOOKING_IMAP_HOST")
    user = os.environ.get("NAVER_BOOKING_IMAP_USER")
    password = os.environ.get("NAVER_BOOKING_IMAP_PASSWORD")
    if not (host and user and password):
        raise RuntimeError(
            "naver-booking IMAP 설정 없음. "
            f"{_SECRETS_PATH} 에 'naver_booking_imap' 키를 추가하거나 "
            "NAVER_BOOKING_IMAP_HOST/_USER/_PASSWORD 환경변수를 설정하세요."
        )
    return ImapConfig(
        host=host,
        port=int(os.environ.get("NAVER_BOOKING_IMAP_PORT", "993")),
        user=user,
        password=password,
        mailbox=os.environ.get("NAVER_BOOKING_IMAP_MAILBOX", "INBOX"),
    )
