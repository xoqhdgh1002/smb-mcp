"""네이버 예약/스마트플레이스 알림 메일 파서.

실제 메일 포맷은 시기에 따라 가변적이므로 휴리스틱 + 폴백 구조.
실 데이터로 테스트하면서 정규식·키워드를 점진적으로 보강한다.
"""
from __future__ import annotations
import email
import email.message
import re
from datetime import datetime
from typing import Optional

from .models import Booking


# 네이버 예약 / 스마트플레이스 알림 메일 식별 키워드
_SUBJECT_HINTS = (
    "네이버 예약",
    "스마트플레이스",
    "예약 신청",
    "예약 확정",
    "예약이 접수",
    "[NAVER]",
)

# 본문에서 자주 등장하는 라벨
_LABEL_NAME = re.compile(r"(?:예약자|이름|성함)\s*[:：]\s*([^\n\r]{1,20})")
_LABEL_PHONE = re.compile(r"(?:연락처|전화|휴대폰|연락)\s*[:：]\s*([0-9\-\s]{9,20})")
_LABEL_PARTY = re.compile(r"(?:인원|이용인원|예약인원)\s*[:：]\s*(\d+)")
_LABEL_PLACE = re.compile(r"(?:업소|업체|장소|매장)\s*[:：]\s*([^\n\r]{1,40})")
_LABEL_MEMO = re.compile(r"(?:요청|요청사항|메모)\s*[:：]\s*([^\n\r]{1,200})")

# 날짜·시간 라벨 (체크인 / 방문 / 예약 일시)
_LABEL_CHECKIN = re.compile(
    r"(?:체크인|방문일시|예약일시|이용일시|이용 일시)\s*[:：]\s*"
    r"(\d{4}[\-\.년/]\s*\d{1,2}[\-\.월/]\s*\d{1,2}\s*(?:[일]\s*)?(?:[\(（][월화수목금토일][\)）])?\s*"
    r"(?:오전|오후)?\s*\d{1,2}\s*[시:]\s*\d{0,2})"
)
_LABEL_CHECKOUT = re.compile(
    r"(?:체크아웃|퇴실)\s*[:：]\s*"
    r"(\d{4}[\-\.년/]\s*\d{1,2}[\-\.월/]\s*\d{1,2}\s*(?:[일]\s*)?(?:[\(（][월화수목금토일][\)）])?\s*"
    r"(?:오전|오후)?\s*\d{1,2}\s*[시:]\s*\d{0,2})"
)


def is_naver_booking(msg: email.message.Message) -> bool:
    """메일이 네이버 예약 알림인지 판정."""
    subject = msg.get("Subject", "") or ""
    decoded = _decode_header(subject)
    return any(hint in decoded for hint in _SUBJECT_HINTS)


def _decode_header(raw: str) -> str:
    """email.header.decode_header 결과를 플레인 str로."""
    if not raw:
        return ""
    parts = email.header.decode_header(raw)
    out = []
    for txt, enc in parts:
        if isinstance(txt, bytes):
            try:
                out.append(txt.decode(enc or "utf-8", errors="replace"))
            except (LookupError, UnicodeDecodeError):
                out.append(txt.decode("utf-8", errors="replace"))
        else:
            out.append(txt)
    return "".join(out)


def _extract_body(msg: email.message.Message) -> str:
    """multipart 메일에서 text/plain (없으면 html → 태그제거) 본문 추출."""
    if msg.is_multipart():
        # text/plain 먼저 시도
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    return _decode_bytes(payload, part.get_content_charset())
        # 폴백: text/html
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                payload = part.get_payload(decode=True)
                if payload:
                    html = _decode_bytes(payload, part.get_content_charset())
                    return _strip_tags(html)
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            text = _decode_bytes(payload, msg.get_content_charset())
            ctype = msg.get_content_type()
            return _strip_tags(text) if ctype == "text/html" else text
    return ""


def _decode_bytes(b: bytes, charset: Optional[str]) -> str:
    for enc in (charset, "utf-8", "euc-kr", "cp949"):
        if not enc:
            continue
        try:
            return b.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return b.decode("utf-8", errors="replace")


_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t]+")


def _strip_tags(html: str) -> str:
    text = _TAG_RE.sub("\n", html)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    return _WS_RE.sub(" ", text)


_DATE_PATTERNS = [
    re.compile(r"(\d{4})[\-\.년/]\s*(\d{1,2})[\-\.월/]\s*(\d{1,2})\s*[일]?\s*"
               r"(?:[\(（][월화수목금토일][\)）])?\s*"
               r"(?:(오전|오후)\s*)?(\d{1,2})\s*[시:]\s*(\d{1,2})?"),
    re.compile(r"(\d{4})[\-\.년/]\s*(\d{1,2})[\-\.월/]\s*(\d{1,2})"),
]


def _parse_korean_datetime(s: str) -> Optional[datetime]:
    """한국어 표기 날짜·시간을 datetime 으로."""
    s = s.strip()
    for pat in _DATE_PATTERNS:
        m = pat.search(s)
        if not m:
            continue
        groups = m.groups()
        try:
            y, mo, d = int(groups[0]), int(groups[1]), int(groups[2])
            hour, minute = 0, 0
            if len(groups) >= 6:
                ampm = groups[3]
                hour = int(groups[4]) if groups[4] else 0
                minute = int(groups[5]) if groups[5] else 0
                if ampm == "오후" and hour < 12:
                    hour += 12
                elif ampm == "오전" and hour == 12:
                    hour = 0
            return datetime(y, mo, d, hour, minute)
        except (ValueError, IndexError):
            continue
    return None


def parse_email(msg: email.message.Message) -> Optional[Booking]:
    """메일에서 Booking 추출. 실패 시 None."""
    if not is_naver_booking(msg):
        return None

    subject = _decode_header(msg.get("Subject", ""))
    body = _extract_body(msg)

    received_str = msg.get("Date") or ""
    try:
        received_at = email.utils.parsedate_to_datetime(received_str)
    except (TypeError, ValueError):
        received_at = datetime.now()

    booking_id = (msg.get("Message-ID") or "").strip("<>") or f"unknown-{received_at.isoformat()}"

    text = f"{subject}\n{body}"

    name = _first_match(_LABEL_NAME, text)
    phone = _normalize_phone(_first_match(_LABEL_PHONE, text))
    party = _first_int_match(_LABEL_PARTY, text)
    place = _first_match(_LABEL_PLACE, text)
    memo = _first_match(_LABEL_MEMO, text)

    checkin_raw = _first_match(_LABEL_CHECKIN, text)
    checkin = _parse_korean_datetime(checkin_raw) if checkin_raw else None
    checkout_raw = _first_match(_LABEL_CHECKOUT, text)
    checkout = _parse_korean_datetime(checkout_raw) if checkout_raw else None

    status = "cancelled" if any(k in subject for k in ("취소", "거절")) else "confirmed"

    return Booking(
        booking_id=booking_id,
        received_at=received_at,
        guest_name=name,
        guest_phone=phone,
        party_size=party,
        checkin=checkin,
        checkout=checkout,
        place_name=place,
        memo=memo,
        status=status,
        raw_subject=subject,
    )


def _first_match(pat: re.Pattern, text: str) -> Optional[str]:
    m = pat.search(text)
    if not m:
        return None
    return m.group(1).strip()


def _first_int_match(pat: re.Pattern, text: str) -> Optional[int]:
    s = _first_match(pat, text)
    try:
        return int(s) if s else None
    except (TypeError, ValueError):
        return None


def _normalize_phone(s: Optional[str]) -> Optional[str]:
    if not s:
        return None
    digits = re.sub(r"[^0-9]", "", s)
    if len(digits) == 11 and digits.startswith("010"):
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    if len(digits) == 10:
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    return s.strip()
