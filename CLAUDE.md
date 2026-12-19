# seilsci.github.io (화면 저장소)
주식이 아닌 페이지의 주소: https://seilsci.github.io/{household,todo,flight}/, 첫 화면 https://seilsci.github.io/ = 커밋 기록(2026-12-18 사용자 "여기에는 커밋 기록을 보여주고 … 다른 링크는 지워", 옛 /commits/는 지움) (main push → GitHub Pages 1~2분).
2026-12-18까지는 stock-score/ 밑에 있었음(옛 주소·넘기는 페이지는 2026-12-19 지움).

## 여기서 직접 고치지 않는 파일
- household/·todo/·flight/ = household-ledger 저장소 `tools/pages/build.py` 결과(원본·시험·올리기는 그쪽 CLAUDE.md, `tools/pages/ship.sh`).
- data.json(커밋 기록 자료) = Actions(.github/workflows/commit-stats.yml)와 각 저장소 notecheck 훅이 `tools/commit_stats.py`로 세어 자동으로 올림(제목 `commit-stats:`). Actions는 30분 사슬(환경 wait-30m의 Wait timer 30분이 켜져 있어야 함; GitHub 예약 cron은 하루 2~3번만 돌아 끊겼을 때 다시 잇기용). 수가 그대로면 안 올리고, 페이지 '갱신'은 마지막 성공 실행 시각(GitHub API)과 data.json 시각 중 늦은 것.
  - 세는 기준 = 시킨 일만, 아무것도 안 시킨 날은 0(2026-12-18 사용자 "자동으로 쌓이는 커밋은 카운팅하지 않는거야", "규칙으로 앞으로도 자동으로 걸러지게"): Claude 커밋·웹에서 손으로 한 커밋(커미터 GitHub)·2026-11-18 전(Codex·직접)은 셈, 봇·그 밖의 사용자 이름 커밋(PC·API 프로그램)·제목 끝 `(자동)`은 안 셈. 규칙은 `tools/commit_stats.py` 머리. 자동으로 커밋하는 프로그램·예약 작업을 새로 만들면 제목 끝에 `(자동)`(Claude 이름으로 올리는 것은 꼭).

## 여기서 고치는 파일
- index.html(첫 화면 = 커밋 기록): 고친 뒤 `python3 tools/page_ver.py index.html`(판 번호 → 열린 화면이 새 판으로) → `node tools/screen_check.js`(화면 오류 0, push 때 precheck 훅이 저절로 돌림) → main.
- 새 저장소는 화면에 이름 그대로 붙어 범례가 넘침 → index.html `R`에 두 글자 이름·색을 넣음(예: flight-tracker = 항공). 범례·표는 fitLeg·fitTbl이 폭에 맞춰 글자를 줄여 한 줄로(2026-12-19).
- 방식·기록 규칙은 household-ledger CLAUDE.md와 같음(한국어로 짧게, 시각 KST, 개인정보·키·금액 넣지 않음, 새 페이지엔 화면 오류 상자). 주제 기록은 household-ledger notes/13, 커밋마다 한 일은 여기 notes/작업기록.md 맨 아래 한 줄(자동 commit-stats 커밋은 빼고).

## Duet(Claude Duet)이 한 일
- 12/19~20 household·todo·flight 화면을 다시 만들어 올림(PR #1~#5, 원본은 household-ledger·flight-tracker). 첫 화면(커밋 기록)은 이미 바로 새로고침이라 안 고침.
