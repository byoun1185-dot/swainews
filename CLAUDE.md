# AI 현황 — 매일 작성 절차

이 저장소는 "AI 현황" 공개 사이트다. 주 주소 https://swainews.pages.dev (Cloudflare Pages, main 푸시마다 자동 배포), 예비 주소 https://byoun1185-dot.github.io/swainews/ (GitHub Pages).
매일 아침 클라우드 예약 작업이 이 문서대로 일간을 만들고, 월요일이면 주간도 만든다.
형식·화면·작성 규칙의 기준은 `docs/SPEC.md` (특히 2장 issue.json, 4장 내용 규칙). 반드시 먼저 읽는다.

## 매일 할 일
1. 오늘 날짜를 **한국 시간(KST, UTC+9)** 으로 정한다. 실행 시각이 UTC 22시대면 KST로는 다음 날이다.
   - 일간 폴더: `days/<오늘 KST 날짜>/`, `covers` = 어제(KST) 날짜 `M/D`.
   - 이미 그 폴더가 있으면 새로 만들지 말고 보완만 한다(같은 날 두 번 실행 대비).
2. 최근 일간 3개(`days/` 최신순)를 읽어 이미 다룬 소식을 반복하지 않는다(큰 후속 소식만 예외).
3. 어제(KST 00:00~24:00, 미국 발표는 현지 날짜 기준으로 어제 전후 포함) 발표·출시·공개된 AI 소식을 조사한다.
   - WebSearch(최근 소식은 extended)로 찾고, 공식 발표·문서를 직접 열어 확인한다.
   - 범위: Anthropic/Claude, OpenAI, Google, Meta, Microsoft, xAI, 국내 AI, 오픈소스, 개발 도구, 정책.
4. `days/<날짜>/issue.json` 작성: 섹션 2~3개, 그중 하나 이상은 `tag: "활용"`(Claude 실전 팁 + 복사 프롬프트).
   - 확인 못 한 것은 쓰지 않는다. 모든 소식 섹션에 실제로 연 `sources` URL.
   - 조용한 날은 섹션 2개, 활용 비중을 늘린다. 지어내지 않는다.

## 말투: 한국어 맞춤 + MZ 한 스푼
외부(대부분 영어) 소식을 옮겨 적지 말고, 한국 20~30대가 출근길에 읽기 편한 말로 다시 쓴다.
- **해요체**, 한 문장에 한 가지, 짧게(대략 40자 안팎). 번역투(~되어지다, ~에 있어서, ~를 통해 ~할 수 있습니다) 금지.
- **영어 고유명사는 번역하지 않는다**: 회사·제품·모델·기능·모드·기관 이름과 버튼·메뉴·명령어는 원어 그대로 쓴다
  (Claude, GPT-6.3 Astra, Persistent mode, MCP events, AI Security Institute, `/workflows`). 낯선 이름이면 뒤에 쉬운 말로 한 번 풀어 준다
  (예: "Persistent mode는 긴 작업을 끝까지 붙잡고 하는 모드예요"). 한국어로 바꾸는 건 일반 개념어뿐이다.
- **낯선 개념은 한 줄 비유**: 예) "MCP 이벤트는 앱 푸시 알림 같은 거예요. 일이 생기면 Claude Code가 먼저 알아채요."
- **MZ 한 스푼**: 제목·intro·활용 섹션에서만, 한 호에 1~2번. 예: 찍먹, 꿀팁, 국룰, 갓생, 순삭, ~각, 알잘딱. 이모지는 intro나 끝인사에 최대 1개.
- **유행어 금지 구역**: 숫자·정책·보안·안전·사고 문장. 비하·혐오·성별/세대 고정관념, 뜻이 애매한 줄임말, 낚시성 과장.
- 사실 규칙(아래 '하지 말 것')이 말투보다 먼저다. 쉽게 쓰더라도 출처 숫자·단서는 그대로 둔다.
- 예) ✗ "OpenAI는 GPT-6.3 Astra를 출시하였으며, 이를 통해 향상된 성능을 제공합니다."
      ○ "OpenAI가 GPT-6.3 Astra를 내놨어요. 회사 발표로는 한 번에 쓸 수 있는 양이 늘었대요."

## 매일: GitHub 순위 갱신 (`docs/SPEC.md` 6장)
4-1. https://github.com/trending?since=daily , ?since=weekly , ?since=monthly 를 curl로 받아 Python으로 파싱한다(`<article class="Box-row">`, 저장소 이름, "N stars today/this week/this month"). 클라우드에서는 curl이 프록시에 막혀 403이 나므로, 그때는 WebFetch로 세 페이지를 열어 "순서대로 모든 저장소 이름과 표시된 별 수를 그대로 표로" 받는다. 별 수를 어림하거나 지어내지 않는다.
   - AI 관련 저장소만, 받은 별 많은 순서로 각 최대 10개. 제외 기준은 SPEC 5장과 같다(공격·해킹 도구, 성인·도박, awesome 목록).
   - `github/rank.json`의 `daily`, `weekly`, `monthly`를 새 목록으로 바꾸고 `as_of`, `updated`를 오늘(KST)로. `value`는 페이지 표기 그대로 + "★".
   - `github/repos.json`에 **없는** 저장소만 README를 열어 `body`(쉬운 설명 2~3문장)와 `prompt`(SPEC 5장 설치 프롬프트 틀)를 추가한다. 이미 있는 저장소는 다시 쓰지 않는다.
4-2. **오늘이 매월 1일(KST)이면**, 목록을 바꾸기 전에 지금 받은 `?since=monthly` 목록(= 지난달 말 기준)을 `months` 맨 앞에 지난달로 추가한다:
   `{"month": "<지난달 YYYY-MM>", "basis": "GitHub Trending 월간, <M/1> 07시(KST) 기준", "source": "https://github.com/trending?since=monthly", "items": [...]}`.
   이미 그 달이 있으면 건드리지 않는다. 지난 달들은 지우지 않는다(누적, 화면에는 최근 3개월만 나온다).

## 월요일이면 추가
5. 지난주 월~일(KST)의 주간을 `weeks/<지난주 월요일>/issue.json`에 만든다.
   - 폴더가 이미 있으면(주 중간에 만든 판) `covers`를 "M/D ~ M/D"(월~일 전체)로 고치고 다시 정리한다.
   - 그 주 일간들을 바탕으로 큰 주제 5개를 골라 다시 정리(복사 나열 금지), 하나 이상 `활용`. 일간에서 빠진 큰 소식은 추가.
   - 맨 끝에 **GitHub 주간 순위** 섹션을 넣는다(`docs/SPEC.md` 5장). 새로 조사하지 말고 위 4-1에서 갱신한 `github/rank.json`의 `weekly` 목록과 `github/repos.json`의 설명·설치 프롬프트를 그대로 옮긴다(토큰 절약).

## 마무리
6. `python build.py` (또는 `py build.py`) 실행. 오류가 나면 json을 고쳐 다시 실행한다. **build.py·docs·CLAUDE.md는 고치지 않는다.**
7. 생성된 HTML이 해당 폴더에 `pc.html`, `phone.html`로 있고 `index.html`, `github/pc.html`이 갱신됐는지 확인.
8. 커밋·푸시(main): 메시지 `daily: YYYY-MM-DD` (월요일은 `daily: YYYY-MM-DD + weekly: YYYY-MM-DD`).
   - 바꾸는 파일은 `days/`, `weeks/`, `github/`, `index.html`뿐이어야 한다. 다른 파일이 바뀌었으면 되돌린다.

## 하지 말 것
- 개인 정보, 비공개 자료, 교재 내용 넣기 (공개 사이트다).
- 출처 없는 숫자·날짜·기능, 소문을 사실처럼 쓰기, 과장된 말.
- 출처 숫자를 환산·가공해 새 숫자 만들기(예: "1/3 감소"를 "100→67"로). 출처 표현 그대로 쓴다.
- 출처의 단서·조건 빼기(예: "진척이 부족하면 더 미룬다"). 범위가 좁은 수치는 범위까지 적는다.
- 페이지 문장에 "제가", "직접 열지 못했어요" 같은 1인칭·작업 과정 설명. 출처 한계는 "~기사 기준", "확인 안 됨"으로만.
- 다른 사이트 문구를 그대로 옮기기.
