# 한국형 SMB MCP 커넥터 키트

소상공인이 자주 쓰는 한국 플랫폼들을 MCP(Model Context Protocol) 서버로 묶어, Claude/Agent SDK 기반 자동화에서 표준 인터페이스로 접근할 수 있게 한다.

## 배경

- 한국 디지털 정보 접근 회색지대 → 공식 API 부재 영역이 많음 (`research/ai-data-regulation/`)
- 그러나 우회 경로(이메일 알림, 공개 API, RPA)는 존재
- MCP 표준화 흐름 (2026 Q2 엔터프라이즈 78% 채택, `research/ai-trends-2026q2/`)
- 소상공인 자동화 진입 장벽 낮추기 = 봉호 사업의 1번 후보

## 타겟 커넥터 (우선순위)

| # | 커넥터 | 인터페이스 | 우선순위 | 용도 |
|---|---|---|---|---|
| 1 | **naver-booking** | IMAP (이메일 파싱) | ★★★ | 5/16 어머님 미팅 직결 |
| 2 | **kakao-biz** (알림톡) | 공식 API | ★★ | 고객 안내 자동 발송 |
| 3 | **naver-store** (스마트스토어) | 커머스 API | ★★ | 쇼핑몰 자동화 |
| 4 | **toss-pay** | 공식 API | ★ | 결제 링크·정산 |
| 5 | baemin (배민) | DLL/RPA | 보류 | 약관 회색지대 |

## 디렉토리 구조

```
smb-mcp/
├── README.md
├── connectors/
│   ├── naver-booking/        # 1번 — 진행 중
│   │   ├── src/              # 서버 코드
│   │   ├── tests/
│   │   ├── pyproject.toml
│   │   └── README.md
│   ├── kakao-biz/            # 예정
│   ├── naver-store/          # 예정
│   └── toss-pay/             # 예정
└── shared/                   # 공통 유틸 (auth, schema 등)
```

## 기술 스택

- **언어**: Python 3.10+
- **MCP SDK**: `mcp` (Anthropic 공식)
- **테스트**: pytest
- **빌드/패키징**: uv 또는 pip

## 개발 순서

1. naver-booking PoC (이번 주) — 어머님 미팅 데모용
2. kakao-biz 알림톡 (다음 주) — 1번과 묶어서 "예약 → 자동 안내" 데모
3. naver-store + toss-pay (이후)

## 라이선스

진행 중. 검토 후 결정 (MIT 또는 Apache-2.0 후보).
