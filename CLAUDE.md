# seilsci.github.io (화면 저장소)
주식이 아닌 페이지의 주소: https://seilsci.github.io/{household,todo,flight,commits}/ (main push → GitHub Pages 1~2분).
2026-12-18까지는 stock-score/ 밑에 있었음(옛 주소는 stock-score에 넘기는 페이지만 남음).

## 여기서 직접 고치지 않는 파일
- household/·todo/·flight/ = household-ledger 저장소 `tools/pages/build.py` 결과(원본·시험·올리기는 그쪽 CLAUDE.md, `tools/pages/ship.sh`).
- commits/data.json = Actions(.github/workflows/commit-stats.yml, 1시간마다, Secrets STATS_TOKEN이 있으면 비공개 저장소까지)와 각 저장소 notecheck 훅이 `tools/commit_stats.py`로 세어 자동으로 올림(제목 `commit-stats:`).

## 여기서 고치는 파일
- commits/index.html(커밋 기록 화면): 고친 뒤 `python3 tools/page_ver.py commits/index.html`(판 번호 → 열린 화면이 새 판으로) → 화면 오류 0 확인 → main.
- index.html(첫 화면 링크 모음).
- 방식·기록 규칙은 household-ledger CLAUDE.md와 같음(한국어로 짧게, 시각 KST, 개인정보·키·금액 넣지 않음, 새 페이지엔 화면 오류 상자). 기록은 household-ledger notes/13.
