# AI 현황 (일간 + 주간) — 설계서

참고 형식: https://ganghee1461-lang.github.io/claude-weekly/ (pc.html = 화살표로 넘기는 장표, phone.html = 세로 한 장).
내용 구성·상호작용은 이 참고 사이트를 따르고, 디자인(색·글꼴)은 아래 우리 것으로 한다. 참고 사이트의 문구·코드를 그대로 복사하지 않는다.

- **일간**: 매일 아침 7시(KST, 주말 포함). 전날(00:00~24:00 KST) AI 소식 중 2~3개 주제를 골라 "무슨 일 + 어떻게 쓰나 + 프롬프트"로.
- **주간**: 매주 월요일. 지난주(월~일) 일간들을 바탕으로 큰 주제 5개를 골라 다시 정리.
- 일간·주간 모두 **PC판(pc.html, 장표)** 과 **폰판(phone.html, 세로)** 을 따로 만든다. 원본은 같은 json 하나.
- GitHub Pages(공개) 정적 사이트. 저장소: `byoun1185-dot/swainews`.
- 클라우드 예약 작업은 매일 하나: 일간을 만들고, 월요일이면 주간도 만든다.

## 1. 폴더 구조
```
swainews/
├ index.html              ← build.py 생성. 첫 화면(반응형 한 장): 오늘 일간 + 최근 일간 + 주간 목록
├ build.py                ← issues/**/issue.json → 각 pc.html, phone.html + index.html
├ days/2026-12-12/        ← 폴더 이름 = 올린 날짜 (내용은 전날 소식)
│  ├ issue.json  pc.html  phone.html
├ weeks/2026-12-07/       ← 폴더 이름 = 다루는 주의 월요일
│  ├ issue.json  pc.html  phone.html
├ docs/SPEC.md            ← 이 문서
└ CLAUDE.md               ← 매일·매주 작성 절차 (클라우드 예약 작업이 읽음)
```
- Python 3 표준 라이브러리만. 생성 HTML은 CSS·JS를 안에 넣은 한 파일(폰트 CDN만 예외).
- `python build.py` 한 번이면 전부 다시 만든다(멱등). `--root 경로` 로 다른 폴더 대상 실행.
- json 형식 오류·필수 필드 누락이면 파일·필드 이름을 출력하고 종료 코드 1.

## 2. issue.json 형식 (일간·주간 공통)
```json
{
  "type": "daily",                 // "daily" | "weekly"
  "date": "2026-12-12",            // 폴더 이름과 같음
  "covers": "12/11",               // 일간: 전날 날짜, 주간: "12/7 ~ 12/13"
  "label": "12월 12일 (토)",        // 주간은 "12월 2주"
  "theme": "이번 호 주제 한 줄 (예: 먼저 움직이는 클로드)",
  "intro": "도입 2~3문장",
  "sections": [
    {
      "id": "t01",
      "tag": "Anthropic",          // Anthropic|OpenAI|Google|Meta|Microsoft|xAI|국내|오픈소스|도구|정책|활용
      "title": "섹션 제목 (짧게, 참고 사이트처럼 무엇을 하라는 말이면 좋음)",
      "subtitle": "부제 한 줄",
      "blocks": [ /* 아래 블록을 순서대로 */ ]
    }
  ],
  "updated": "2026-12-12T07:00:00+09:00"
}
```
- 섹션 수: 일간 2~3개, 주간 5개 + 맨 끝 **GitHub 주간 순위** 1개(아래 5장). 각 섹션 블록 3~7개.
- 문자열 안에서 `**굵게**` 만 허용(`<strong>`). 그 외 HTML은 이스케이프.

### 블록 종류 (참고 사이트의 요소들)
| type | 필드 | 쓰임 | PC 표시 | 폰 표시 |
|---|---|---|---|---|
| `text` | `text` | 설명 문단 | 문단 | 문단 |
| `list` | `items:[문자열]` | 짧은 목록 | 점 목록 | 점 목록 |
| `cards` | `items:[{title, body, tag?}]` | 화면 구성·종류 소개 | 3~4열 격자 | 1열 |
| `steps` | `title?`, `items:[{title, body}]` | "설정 4단계", "크게 맡기는 5단계" | 가로 단계 버튼 → 누른 단계 설명이 아래 바뀜 | **같은 단계 버튼(가로 스크롤 칩)** → 누르면 설명 바뀜. 버튼 44px 이상 |
| `numbers` | `items:[{value, label, sub?}]` | "숫자로 보기" (토큰 51만 → 11.5만 등) | 큰 숫자 가로 배열 | 2열 |
| `compare` | `before:{label,value}`, `after:{label,value}`, `note?` | 끔/켬, 전/후 비교 | 좌우 막대 | 위아래 막대 |
| `flip` | `title?`, `items:[{front, back}]` | "예전 습관 ↔ 바꾼 방법" | 격자, 누르면 뒤집힘 | 1~2열, **탭하면 뒤집힘**, "눌러서 뒤집어 보세요" 안내 |
| `details` | `title?`, `items:[{title, body}]` | 순위·"언제 쓰면 좋나" 펼침 | 펼침 목록 | 펼침 목록(탭) |
| `rank` | `title?`, `items:[{name, value, body, url?, prompt?, prompt_title?}]` | 설치 순위·GitHub 순위 10개 | 순위 막대 + 누르면 설명, (있으면) 복사용 설치 프롬프트와 "GitHub에서 보기" 링크 | 같음(탭) |
| `limits` | `title?`, `items:[문자열]` | "아직 못 하는 것" | 회색 상자 | 회색 상자 |
| `note` | `text` | 주의·확인 필요 | 노란 줄 상자 | 같음 |
| `prompts` | `items:[{title, text}]` | 바로 복사해 쓰는 프롬프트 | 상자 + "복사" 버튼 | 같음(버튼 크게) → "복사했어요" 토스트 |
| `sources` | `items:[{title, url}]` | 출처 (소식 섹션 필수) | 작은 링크 | 작은 링크 |

모든 상호작용(steps, flip, details, rank, prompts 복사)은 **마우스·터치·키보드(Enter/Space) 모두** 동작. 복사는 `navigator.clipboard`, 실패 시 textarea 선택 방식으로 대체.

## 3. 화면
### 공통 디자인
- 밝게: 바탕 `#F7F7F4`, 면 `#FFFFFF`, 글자 `#1D1F23`, 흐린 글자 `#5F6670`, 선 `#E3E3DE`, 강조 `#2E5BFF`, 강조 연한 `#E8EEFF`
- 어둡게(`prefers-color-scheme: dark`): 바탕 `#121316`, 면 `#1B1D21`, 글자 `#ECEDEF`, 흐린 `#A0A6AF`, 선 `#2A2D33`, 강조 `#7C9BFF`, 강조 연한 `#1F2740`
- 태그 색 점: 태그마다 한 가지 색(차분한 톤).
- 글꼴: Pretendard(jsDelivr `pretendard` dynamic-subset), 대체 `system-ui, -apple-system, "Malgun Gothic", sans-serif`.
- 장식 최소, 그림자 약하게, 모서리 12px.
- 머리글: "AI 현황 · {label}" + "폰으로 보기"/"컴퓨터로 보기" 전환 링크 + "목록"(`../../index.html`).
- 끝: 일간은 "내일 아침 7시에 또 올라와요", 주간은 "다음 주 월요일에 또 올라와요". 일간은 "← 전날 / 다음날 →"(있는 날짜만)과 이 날이 속한 주간판 링크.

### PC판 (`pc.html`) — 장표
- 한 화면에 한 장(가운데, 최대 폭 ~1200px, 높이 100vh).
- 장 순서: 표지(label, covers, theme, intro, [목차 보기]) → 목차(섹션 카드 01~05, 누르면 그 장) → 섹션마다 한 장(길면 그 장 안에서만 세로 스크롤) → 끝 장([목차로]).
- 넘기기: ←/→, PageUp/PageDown, 스페이스(입력 중 아닐 때), 양옆 버튼, 아래 진행 점. URL 해시 `#3` 으로 위치 유지.

### 폰판 (`phone.html`) — 세로 한 장
- 최대 폭 680px. 표지 → 목차(앵커 `#t01`…) → 섹션들(머리에 번호 원) → 끝.
- 상단 고정 얇은 바: 제목 + [목차] 버튼(누르면 목차 시트). 글자 16px 이상, 누르는 곳 44px 이상.
- PC의 모든 상호작용 블록이 폰에서도 그대로 동작(위 표의 폰 표시).

### 목록 (`index.html`, 첫 화면 — 반응형 한 장)
- 제목 "AI 현황" — 부제 "매일 아침 7시 어제 AI 소식, 월요일엔 주간 정리"
- ① **오늘** 큰 카드: 최신 일간의 label · theme · 섹션 제목들(태그 점).
- ② **최근 일간**: 최근 14일 한 줄씩(날짜 · theme), "더 보기"로 전체.
- ③ **주간 정리** 카드(최신 위, "최신" 표시): label · covers · theme · 섹션 제목 5줄.
- 카드를 누르면 화면 폭 768px 미만은 phone.html, 이상은 pc.html. 카드 안에 [폰으로] [컴퓨터로] 작은 링크도.
- PC에서는 ①·②를 왼쪽, ③을 오른쪽 2열.
- 아래 "홈 화면에 추가해 두면 매일 아침 새 소식이 올라와요."

## 4. 내용 작성 규칙
- 참고 사이트처럼: **소식 → 그래서 무엇이 달라지나 → 어떻게 써 보나(단계) → 숫자로 보기 → 아직 못 하는 것/주의 → 복사 프롬프트**. 모든 블록을 다 쓸 필요는 없고 주제에 맞는 것만.
- 범위: AI 전체 소식(OpenAI, 구글, 메타 등 포함) + Claude 활용법. 섹션 하나 이상은 Claude 활용(`tag: 활용`).
- 기간: 일간은 전날 하루, 주간은 폴더 날짜(월)~일. 그 기간에 **발표·출시·공개된 것**만.
- 모든 소식 섹션에 `sources`(공식 발표 우선, 없으면 신뢰할 만한 언론). 확인 못 한 것은 쓰지 않는다. 숫자·날짜는 출처 그대로.
- 소문·유출은 넣지 않거나 `note`로 "확인 안 됨".
- 한국어, 짧고 쉬운 말. 제품명은 영어 그대로. 과장 금지.
- 프롬프트는 실제로 붙여 넣어 쓸 수 있게 구체적으로(2~4개/섹션 중 일부).
- 주간은 그 주 일간들을 바탕으로 큰 것만 골라 다시 정리(복사 나열 금지). 일간에서 빠진 큰 소식은 추가.
- 소식이 적은 날은 섹션 2개, Claude 활용 팁 비중을 늘린다. 지어내지 않는다.

## 5. GitHub 주간 순위 섹션 (주간 정리 맨 끝, 매주)
- `id: "t06"`(주간 섹션 수에 맞게), `tag: "GitHub"`, 제목 예: "이번 주 GitHub 인기 AI 저장소".
- 출처: GitHub Trending 주간판 https://github.com/trending?since=weekly (전체 언어). 여기서 **AI 관련 저장소**(LLM, 에이전트, MCP, Claude/코딩 도구, 모델·추론 도구 등)만 골라 **그 주 받은 별 수가 많은 순서**로 최대 10개. 10개가 안 되면 있는 만큼.
- 제외: 공격·해킹 자동화 도구(레드팀 공격 에이전트, 익스플로잇 도구 등), 성인·도박, 단순 링크 모음(awesome 목록). 공개 사이트에 복사용 설치 프롬프트로 싣기 부적절한 것은 넣지 않는다.
- 블록 구성:
  1. `text`: 한두 문장 안내("이번 주 별을 가장 많이 받은 AI 저장소예요. 눌러서 설명과 설치 프롬프트를 보세요.").
  2. `rank`: 항목마다
     - `name`: `owner/repo`
     - `value`: 그 주에 받은 별 수, 페이지 표기 그대로 + "★" (예: "12,345★"). 숫자를 가공하지 않는다.
     - `body`: 무엇을 하는지 쉬운 말 2~3문장 + 누구에게 쓸모 있는지. README를 직접 열어 확인한 내용만. 언어·라이선스는 알 때만 짧게.
     - `url`: `https://github.com/owner/repo`
     - `prompt`: Claude Code에 그대로 붙여 넣는 설치 프롬프트. 아래 틀을 저장소에 맞게 채운다:
       "GitHub 저장소 owner/repo 를 설치해 줘. 먼저 README의 설치 방법을 읽고, 내 운영체제(Windows/Mac)에 맞는 명령과 필요한 준비물(예: Node, Python, API 키)을 정리해서 보여 줘. 실행하기 전에 나에게 확인받고, API 키나 비밀번호는 내가 직접 넣게 해 줘. 설치가 끝나면 잘 됐는지 확인하는 방법도 알려 줘."
       Claude Code 플러그인·MCP 서버·스킬이면 README에 나온 공식 설치 방법(예: `/plugin install …`, `claude mcp add …`)을 프롬프트에 넣는다. README에 없는 명령은 지어내지 않는다.
  3. `details` 또는 `cards`(선택): "처음이라면 이 셋" — 위 순위 중 입문자에게 쓸모 있는 3개와 이유.
  4. `note`: "별 수는 {날짜} GitHub Trending 주간 기준이에요. 설치 전에 저장소의 라이선스와 보안 안내를 확인하세요."
  5. `sources`: Trending 페이지 + 순위에 넣은 저장소들.
- 주간판을 월요일에 만들 때 조사한다(일요일까지 집계된 주간 Trending).

## 6. GitHub 순위 페이지 (`github/`)
- 데이터가 없으면(`github/rank.json` 없음) 이 페이지는 조용히 건너뛴다. 있으면 `github/pc.html`, `phone.html`, `index.html`(기기 따라 연결, `#해시` 유지)을 만든다. 루트 `index.html` 오른쪽 열 "주간 정리" 위에 "GitHub 인기 AI 저장소" 카드(오늘 TOP 3 + "순위 전체 보기 →")가 붙는다.
- **`github/repos.json`** (설명 캐시): `{"owner/repo": {"body": "쉬운 설명 2~3문장", "prompt": "복사용 설치 프롬프트", "checked": "YYYY-MM-DD"}}`
- **`github/rank.json`**: `updated`(YYYY-MM-DD), `daily`/`weekly`/`monthly` 각 `{as_of, items:[{name:"owner/repo", value:"1,234★"}]}` (GitHub Trending 일간·주간·월간. monthly 는 "최근 30일" 롤링), `months`: `[{month:"YYYY-MM", basis, source?, items}]` (달별 확정 기록, 계속 쌓음 — 화면엔 최신 3개만). 목록은 최대 10개, 비어도 됨(비면 "이번엔 AI 관련 저장소가 없어요.").
- 각 항목의 설명·프롬프트·링크(`https://github.com/<name>`)는 repos.json 과 합쳐 기존 `rank` 블록 렌더러로 그린다(막대·펼침·복사 버튼 동일).
- **탭**: 오늘 | 이번 주 | 최근 30일 | 월별 기록 (`button role=tab` + `role=tabpanel`, 탭/클릭/←→/Home/End). 해시 `#daily #weekly #monthly #months` 로 바로 열고, 탭을 바꾸면 해시도 갱신. 기본은 오늘. 각 패널 맨 위에 "기준: …" 줄, 맨 아래에 별 수·라이선스 주의 문구.
- **PC**: 폭 1200px, 머리(제목·업데이트 날짜·`../index.html` 목록 링크), 가로 탭 막대. 오늘/이번 주/최근 30일은 왼쪽 순위(약 60%) + 오른쪽 "처음이라면"(상위 3개 이름과 설명 첫 문장). 월별 기록은 3개월을 3열로 나란히.
- **폰**: 한 열, 위에 붙는(sticky) 4칸 탭 막대(44px 이상), 월별은 세로로 쌓기, 가로 넘침 없음(360~390px). 두 화면 모두 "PC/폰 화면으로 보기"·"자동으로 보기" 전환 링크.
- **검증**(위반 시 build 종료 코드 1, `파일 :: 필드 : 메시지`): json 문법(BOM 허용); `name` 은 `owner/repo` 형식이며 repos.json 에 있고 `body`·`prompt` 가 비어 있지 않은 문자열; `value` 비어 있지 않은 문자열; `month` YYYY-MM(중복 불가); `as_of`·`updated` YYYY-MM-DD; `basis` 필수; `source` 는 있으면 http(s); 목록 10개 초과 불가.
- 테스트 자료: `tests/fixtures/github/` (`py build.py --root tests\fixtures`).
