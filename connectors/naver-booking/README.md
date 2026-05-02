# naver-booking MCP 서버

네이버 예약 / 스마트플레이스 예약 알림 이메일을 파싱하여 MCP 도구로 노출.

공식 API가 일반 사업자에게 공개되지 않은 영역(`research/ai-data-regulation/2026-05-02_initial.md` 5.2 사례)을 우회하는 PoC.

## 동작 방식

1. 사업자 메일함(IMAP)에 접속
2. 네이버 예약/스마트플레이스 발송 이메일 필터링
3. 본문 파싱하여 구조화된 예약 데이터로 변환
4. MCP 서버 도구로 노출

## 노출 도구

- `list_bookings(days_ahead: int = 30)` — 향후 N일 예약 리스트
- `get_booking(booking_id: str)` — 단일 예약 상세
- `search_bookings(query: str)` — 게스트명/전화번호 검색
- `today_checkins()` — 오늘 체크인 예정 건수·리스트

## 설정

`~/.openclaw/secrets.json` 안에 다음 키 추가:

```json
{
  "naver_booking_imap": {
    "host": "imap.naver.com",
    "port": 993,
    "user": "your_id@naver.com",
    "password": "your_app_password"
  }
}
```

또는 환경변수: `NAVER_BOOKING_IMAP_HOST`, `_USER`, `_PASSWORD`.

## 실행

```bash
cd test/smb-mcp/connectors/naver-booking
pip install -e .
python -m naver_booking.server
```

Claude Code MCP 등록:

```json
{
  "mcpServers": {
    "naver-booking": {
      "command": "python",
      "args": ["-m", "naver_booking.server"]
    }
  }
}
```

## 한계 (정직한 PoC 표시)

- 네이버 이메일 포맷 변경 시 파서 수정 필요
- IMAP은 push 알림 없음 → 실시간성 떨어짐 (폴링 필요)
- 답글 발송은 미지원 (별도 톡톡 챗봇 API 사용 필요)
- 공식 API가 아니므로 약관 검토 필요 (사업자 본인 메일 접근은 일반적으로 허용)
