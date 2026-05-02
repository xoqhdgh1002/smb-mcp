"""MCP server 진입점 — naver-booking 도구 등록."""
from __future__ import annotations
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from mcp.server.fastmcp import FastMCP

from . import config
from .imap_client import fetch_recent_bookings
from .models import Booking

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("naver-booking")

mcp = FastMCP("naver-booking")

# 단순 메모리 캐시 (요청별 IMAP 재접속 비용 줄이기)
_CACHE: dict = {"at": None, "bookings": []}
_CACHE_TTL = timedelta(minutes=5)


def _refresh(force: bool = False, days: int = 90) -> List[Booking]:
    now = datetime.now()
    if not force and _CACHE["at"] and now - _CACHE["at"] < _CACHE_TTL:
        return _CACHE["bookings"]
    cfg = config.load()
    bookings = fetch_recent_bookings(cfg, days=days)
    _CACHE["at"] = now
    _CACHE["bookings"] = bookings
    log.info("refreshed: %d bookings", len(bookings))
    return bookings


@mcp.tool()
def list_bookings(days_ahead: int = 30, refresh: bool = False) -> List[dict]:
    """향후 N일 이내 예약 리스트.

    Args:
        days_ahead: 며칠 이내 체크인까지 포함할지 (기본 30일)
        refresh: True 면 IMAP 재페치
    """
    now = datetime.now()
    horizon = now + timedelta(days=days_ahead)
    out = []
    for b in _refresh(force=refresh):
        if b.status != "confirmed":
            continue
        if b.checkin and (b.checkin < now - timedelta(days=1) or b.checkin > horizon):
            continue
        out.append(b.model_dump(mode="json"))
    return out


@mcp.tool()
def get_booking(booking_id: str) -> Optional[dict]:
    """특정 예약 상세."""
    for b in _refresh():
        if b.booking_id == booking_id:
            return b.model_dump(mode="json")
    return None


@mcp.tool()
def search_bookings(query: str) -> List[dict]:
    """게스트명 또는 전화번호로 예약 검색."""
    q = query.strip().lower()
    out = []
    for b in _refresh():
        hay = " ".join(filter(None, [b.guest_name, b.guest_phone, b.memo, b.raw_subject])).lower()
        if q in hay:
            out.append(b.model_dump(mode="json"))
    return out


@mcp.tool()
def today_checkins() -> List[dict]:
    """오늘 체크인 예정 예약."""
    today = datetime.now().date()
    out = []
    for b in _refresh():
        if b.status != "confirmed" or not b.checkin:
            continue
        if b.checkin.date() == today:
            out.append(b.model_dump(mode="json"))
    return out


@mcp.tool()
def summary() -> dict:
    """전체 메일함 상태 요약."""
    items = _refresh()
    upcoming = [b for b in items if b.status == "confirmed" and b.checkin and b.checkin >= datetime.now()]
    return {
        "total": len(items),
        "confirmed": sum(1 for b in items if b.status == "confirmed"),
        "cancelled": sum(1 for b in items if b.status == "cancelled"),
        "upcoming_count": len(upcoming),
        "next_checkin": upcoming[0].summary() if upcoming else None,
    }


def main():
    mcp.run()


if __name__ == "__main__":
    main()
