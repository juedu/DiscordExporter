# Discord Log Exporter

Discord 서버의 채팅 로그를 추출하고, AI 프롬프트에 최적화된 형태로 내보내는 데스크톱 도구입니다.  
TRPG(탁상 롤플레잉) 세션 기록 정리에 특화되어 있으며, 범용 로그 백업에도 사용할 수 있습니다.

## 주요 기능

- **Discord API 연결** — 봇 토큰 또는 유저 토큰으로 서버/채널 목록 자동 로드
- **파일 가져오기** — DiscordChatExporter의 JSON/HTML 내보내기 파일 직접 지원
- **서버/채널 트리 선택** — 카테고리별 계층 구조로 내보낼 채널을 선택
- **필터 파이프라인** — 6종 필터를 순서대로 적용하여 메시지 정리
  - 봇 필터 (RP 봇 유지 옵션)
  - OOC(잡담) 필터 (정규식 패턴)
  - TRPG 시스템 필터 (VTT 시스템 메시지 라인 단위 제거)
  - 날짜 범위 필터
  - 사용자 필터 (포함/제외)
  - 콘텐츠 필터 (봇 명령어, 커스텀 패턴)
- **다중 내보내기 형식** — AI-Prompt, JSON, TXT, Markdown
- **스마트 청킹** — 대화 인식 / 고정 크기 / 시간 기반 3가지 전략
- **모델별 토큰 최적화** — Claude, GPT, Gemini 모델별 컨텍스트 윈도우에 맞춘 자동 청크 크기 제안
- **토큰 카운팅** — tiktoken 기반 정확한 토큰 수 계산

## 스크린샷

```
┌─────────┬──────────────────────────────────┐
│  1 연결  │                                  │
│  2 소스  │         메인 콘텐츠 영역           │
│  3 필터  │                                  │
│  4 내보내기│                                  │
├─────────┴──────────────────────────────────┤
│  LOG  준비  ████████████████████  0%  Clear │
└────────────────────────────────────────────┘
```

4단계 사이드바 네비게이션 (연결 → 소스 → 필터 → 내보내기)과 하단 로그 패널로 구성됩니다.

## 요구 사항

- Python 3.11+
- Windows / macOS / Linux

## 설치 및 실행

```bash
# 저장소 클론
git clone https://github.com/juedu/DiscordExporter.git
cd DiscordExporter

# 의존성 설치
pip install -r requirements.txt

# 실행
python main.py
```

## 의존성

| 패키지 | 용도 |
|--------|------|
| `customtkinter` | GUI 프레임워크 (다크 테마) |
| `requests` | Discord API 통신 |
| `tiktoken` | OpenAI 토크나이저 (토큰 카운팅) |
| `beautifulsoup4` | HTML 파일 파싱 |
| `lxml` | HTML 파서 백엔드 |
| `Pillow` | 이미지 처리 |

## 프로젝트 구조

```
DiscordExporter/
├── main.py                 # 진입점
├── app.py                  # 앱 오케스트레이터 (MVP Presenter)
├── gui/
│   ├── app_window.py       # 메인 윈도우 (페이지 라우팅)
│   ├── theme.py            # 색상, 폰트, 치수 정의
│   ├── pages/              # 4개 페이지 (연결, 소스, 필터, 내보내기)
│   └── widgets/            # 사이드바, 채널트리, 필터카드, 로그패널
├── core/
│   ├── discord_client.py   # Discord API 클라이언트
│   ├── rate_limiter.py     # 429 백오프 처리
│   ├── filters/            # FilterBase ABC → 파이프라인 체인
│   ├── exporters/          # ExporterBase ABC → JSON, TXT, MD, AI-Prompt
│   ├── importers/          # JSON/HTML 파일 임포터
│   └── tokenizer/          # 토큰 카운터 + 스마트 청커
├── state/
│   ├── store.py            # Observable 상태 저장소
│   └── models.py           # Guild, Channel, Message 데이터 모델
├── config/
│   └── profiles/           # 필터 프로필 프리셋 (TRPG, 기본, 전체보관)
└── utils/
    ├── constants.py        # API URL, 모델 토큰 한도, 기본 패턴
    └── threading_helper.py # 워커 스레드 + Queue 유틸리티
```

## 아키텍처

- **MVP 패턴** — Model(state) / View(gui) / Presenter(app.py)
- **Observable Store** — 상태 변경 시 subscribe/notify로 UI 자동 갱신
- **Pipeline 패턴** — 필터를 체인으로 연결하여 순차 적용
- **Worker Thread** — API 호출과 내보내기를 백그라운드에서 처리, Queue + `after(50)` 폴링으로 tkinter 스레드 안전성 보장

## 사용법

1. **연결** — 봇 토큰 또는 유저 토큰을 입력하고 "검증 및 연결" 클릭
2. **소스** — 트리에서 내보낼 채널을 선택
3. **필터** — 필요한 필터를 활성화하고 옵션 설정 (프로필 프리셋 제공)
4. **내보내기** — 출력 형식과 모델을 선택하고 "내보내기 시작" 클릭

## 라이선스

MIT License
