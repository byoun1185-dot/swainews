# AI 현황

매일 아침 7시(KST)에 전날 AI 소식을, 월요일에는 지난주 정리를 올리는 정적 사이트입니다. GitHub Pages에 그대로 올리면 되고(`/ai-weekly/` 하위 경로 가능), 파일로 열어도 동작합니다.
같은 글을 컴퓨터용(`pc.html`, 장표)과 폰용(`phone.html`, 세로 한 장)으로 따로 만듭니다.

## 만드는 법

```
py build.py                      # 이 폴더 기준 전체 다시 만들기 (몇 번 해도 같은 결과)
py build.py --root 다른\폴더      # 다른 폴더 대상 (예: tests\fixtures)
```

- Python 3 표준 라이브러리만 씁니다. 설치할 것이 없습니다.
- `issue.json` 형식이 틀리면 파일·항목 이름과 이유를 출력하고 종료 코드 1로 멈춥니다.
- 글꼴(Pretendard)만 인터넷(jsDelivr)에서 불러오고, 안 되면 시스템 글꼴로 보입니다.

## 폴더 구조

```
ai-weekly/
├ index.html        첫 화면 (build.py가 만듦)
├ build.py
├ days/YYYY-MM-DD/  issue.json (직접 씀) + pc.html, phone.html (자동)
├ weeks/YYYY-MM-DD/ 폴더 이름 = 그 주의 월요일
├ docs/SPEC.md      설계서 (issue.json 형식, 블록 종류, 화면)
└ tests/fixtures/   예시 데이터 (화면 확인용, 실제 내용 아님)
```

글을 쓸 때는 `docs/SPEC.md`의 형식대로 `issue.json`만 만들고 `py build.py`를 실행합니다.
