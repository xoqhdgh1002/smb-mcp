"""parser.py 단위 테스트 — 합성 이메일 fixture 사용."""
import email
from email.mime.text import MIMEText

from naver_booking.parser import is_naver_booking, parse_email


def _make_msg(subject: str, body: str, charset: str = "utf-8") -> email.message.Message:
    msg = MIMEText(body, _charset=charset)
    msg["Subject"] = email.header.Header(subject, charset).encode()
    msg["From"] = "no-reply@naver.com"
    msg["To"] = "owner@example.com"
    msg["Date"] = "Sat, 02 May 2026 16:25:00 +0900"
    msg["Message-ID"] = "<test-001@naver.com>"
    return email.message_from_bytes(msg.as_bytes())


def test_subject_filter_positive():
    msg = _make_msg("[네이버 예약] 신청 알림", "본문")
    assert is_naver_booking(msg) is True


def test_subject_filter_negative():
    msg = _make_msg("일반 메일", "본문")
    assert is_naver_booking(msg) is False


def test_parse_basic_booking():
    body = (
        "예약자: 홍길동\n"
        "연락처: 010-1234-5678\n"
        "인원: 2\n"
        "체크인: 2026-05-16 14:00\n"
        "체크아웃: 2026-05-17 11:00\n"
        "업소: 제주 한라산 펜션\n"
        "요청사항: 늦은 체크인 예정\n"
    )
    msg = _make_msg("[네이버 예약] 예약 신청 알림", body)
    booking = parse_email(msg)

    assert booking is not None
    assert booking.guest_name == "홍길동"
    assert booking.guest_phone == "010-1234-5678"
    assert booking.party_size == 2
    assert booking.checkin is not None
    assert booking.checkin.year == 2026 and booking.checkin.month == 5 and booking.checkin.day == 16
    assert booking.checkin.hour == 14
    assert booking.checkout is not None
    assert booking.checkout.day == 17
    assert booking.place_name == "제주 한라산 펜션"
    assert booking.memo == "늦은 체크인 예정"
    assert booking.status == "confirmed"


def test_parse_korean_date_with_ampm():
    body = (
        "예약자: 김철수\n"
        "연락처: 01098765432\n"
        "체크인: 2026년 6월 1일 (월) 오후 3시 30분\n"
    )
    msg = _make_msg("[네이버 예약] 신청", body)
    booking = parse_email(msg)
    assert booking is not None
    assert booking.checkin.year == 2026
    assert booking.checkin.month == 6
    assert booking.checkin.day == 1
    assert booking.checkin.hour == 15
    assert booking.checkin.minute == 30


def test_phone_normalization():
    body = "예약자: 박영희\n연락처: 01012345678\n"
    msg = _make_msg("[네이버 예약] 알림", body)
    booking = parse_email(msg)
    assert booking is not None
    assert booking.guest_phone == "010-1234-5678"


def test_cancellation_status():
    body = "예약자: 이순신\n연락처: 010-0000-0000\n"
    msg = _make_msg("[네이버 예약] 예약 취소 알림", body)
    booking = parse_email(msg)
    assert booking is not None
    assert booking.status == "cancelled"


def test_html_body_fallback():
    html = (
        "<html><body>"
        "<table><tr><td>예약자:</td><td>최민경</td></tr>"
        "<tr><td>연락처:</td><td>010-9999-8888</td></tr>"
        "<tr><td>체크인:</td><td>2026-07-04 10:00</td></tr>"
        "</table></body></html>"
    )
    msg = MIMEText(html, "html", _charset="utf-8")
    msg["Subject"] = email.header.Header("[네이버 예약] HTML 알림", "utf-8").encode()
    msg["From"] = "no-reply@naver.com"
    msg["To"] = "owner@example.com"
    msg["Date"] = "Sat, 02 May 2026 16:25:00 +0900"
    msg["Message-ID"] = "<html-001@naver.com>"
    parsed = email.message_from_bytes(msg.as_bytes())

    booking = parse_email(parsed)
    assert booking is not None
    assert booking.guest_name == "최민경"
    assert booking.guest_phone == "010-9999-8888"
    assert booking.checkin is not None and booking.checkin.day == 4


def test_non_naver_returns_none():
    msg = _make_msg("일반 광고 메일", "...")
    assert parse_email(msg) is None
