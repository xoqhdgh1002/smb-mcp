"""IMAP 메일함 접속 + 네이버 예약 메일 페치."""
from __future__ import annotations
import email
import imaplib
import logging
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Iterator, List

from .config import ImapConfig
from .models import Booking
from .parser import parse_email

log = logging.getLogger(__name__)


@contextmanager
def _connect(cfg: ImapConfig) -> Iterator[imaplib.IMAP4_SSL]:
    conn = imaplib.IMAP4_SSL(cfg.host, cfg.port)
    try:
        conn.login(cfg.user, cfg.password)
        conn.select(cfg.mailbox)
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass
        try:
            conn.logout()
        except Exception:
            pass


def fetch_recent_bookings(cfg: ImapConfig, days: int = 90) -> List[Booking]:
    """최근 N일 메일 중 네이버 예약 알림만 추출."""
    since = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
    bookings: List[Booking] = []

    with _connect(cfg) as conn:
        # IMAP SEARCH — UTF-8 charset 으로 한글 SUBJECT 검색은 서버에 따라 다름.
        # 안정 우선: SINCE 만 적용하고 본 측에서 필터.
        typ, data = conn.search(None, f"(SINCE {since})")
        if typ != "OK" or not data or not data[0]:
            return bookings

        ids = data[0].split()
        for msg_id in ids:
            typ, msg_data = conn.fetch(msg_id, "(RFC822)")
            if typ != "OK" or not msg_data:
                continue
            for part in msg_data:
                if not isinstance(part, tuple) or len(part) < 2:
                    continue
                raw = part[1]
                if not raw:
                    continue
                msg = email.message_from_bytes(raw)
                booking = parse_email(msg)
                if booking:
                    bookings.append(booking)

    bookings.sort(key=lambda b: b.checkin or b.received_at)
    return bookings
