# seilsci.github.io (화면 저장소)
주식이 아닌 페이지의 주소: https://seilsci.github.io/{household,todo,flight}/, 첫 화면 https://seilsci.github.io/ = 커밋 기록만(2026-12-18 사용자 "여기에는 커밋 기록을 보여주고 … 다른 링크는 지워"). main push → GitHub Pages 1~2분.

## 여기서 직접 고치지 않는 파일
- household/·todo/ = household-ledger, flight/ = flight-tracker 저장소의 `tools/pages/build.py` 결과(원본·시험·올리기는 그쪽 CLAUDE.md, `tools/pages/ship.sh`).
- data.json(커밋 기록 자료 + 비공개 저장소 Actions 사용 분 actions, 화면 둘째 줄 무료·유료/하루/말일·멈춤 — Secret ACTIONS_TOKEN(Actions·Contents 읽기 + 계정 Plan 읽기면 청구 자료 그대로)으로 읽음, 로그에 "새로 읽음: 없음"이면 토큰 만료 → 사용자에게 새로 만들어 같은 이름에 Update 안내) = Actions(.github/workflows/commit-stats.yml)와 각 저장소 notecheck 훅이 `tools/commit_stats.py`로 세어 자동으로 올림(제목 `commit-stats:`). Actions는 30분 사슬(환경 wait-30m의 Wait timer 30분이 켜져 있어야 함; GitHub 예약 cron은 하루 2~3번만 돌아 끊겼을 때 다시 잇기용). 수가 그대로면 안 올리고, 페이지 '갱신'은 마지막 성공 실행 시각(GitHub API)과 data.json 시각 중 늦은 것.
  - 세는 기준 = 시킨 일만, 아무것도 안 시킨 날은 0(2026-12-18 사용자 "자동으로 쌓이는 커밋은 카운팅하지 않는거야", "규칙으로 앞으로도 자동으로 걸러지게"): Claude 커밋·웹에서 손으로 한 커밋(커미터 GitHub)·2026-11-18 전(Codex·직접)은 셈, 봇·그 밖의 사용자 이름 커밋(PC·API 프로그램)·제목 끝 `(자동)`은 안 셈. 규칙은 `tools/commit_stats.py` 머리. 자동으로 커밋하는 프로그램·예약 작업을 새로 만들면 제목 끝에 `(자동)`(Claude 이름으로 올리는 것은 꼭).

## 여기서 고치는 파일
- index.html(첫 화면 = 커밋 기록): 고친 뒤 `python3 tools/pages/page_ver.py index.html`(맨 앞 @common 자리에 공통 화면 코드 + 판 번호 → 열린 화면이 새 판으로, common.js·page_ver.py는 household-ledger 원본이라 여기서 안 고침) → `node tools/screen_check.js`(지금 자료로 화면 오류 0·공통 코드·판 번호)·`node tools/page_fail.js`(자료를 못 받거나 깨졌을 때) — push 때 precheck 훅이 저절로 돌림 → main.
- tools/commit_stats.py(세는 규칙·Actions 사용 분): 고친 뒤 `python3 tools/commit_stats_test.py`(훅이 저절로). 커밋 기록 받기는 Secret STATS_TOKEN(Contents 읽기), 사용 분은 위 ACTIONS_TOKEN.
- 새 저장소는 화면에 이름 그대로 붙어 범례가 넘침 → index.html `R`에 두 글자 이름·색을 넣음(예: flight-tracker = 항공). 범례·표는 fitLeg·fitTbl이 폭에 맞춰 글자를 줄여 한 줄로(2026-12-19).

## 방식 (7곳 공통: household-ledger(가계부·할일)·stock-score(주식점수)·galaxy-ko(순위컷)·decoder-helper(디코더)·seilsci-homepage(세일과학 홈페이지)·flight-tracker(항공권)·seilsci.github.io(커밋 기록) — household-ledger에서 고치고 `python3 tools/dev/common_sync.py --apply`)
- 한국어로 짧게(생각·중간 설명도), 숫자는 표. 시각은 모두 KST(클라우드 date는 UTC → `TZ=Asia/Seoul date`, 화면엔 KST 표시). 남에게 줄 글은 수치 뺀 쉬운 말 불릿. 스크린샷은 특이점(이상한 값·중복·옛 버전)부터.
- 폰 작업이 많음: 코드는 복붙용 풀코드(바뀐 함수 전체), 터미널 명령은 한 줄씩.
- 고를 게 있는 화면·디자인은 미리보기 그림으로 먼저 묻고, 고를 게 없으면 바로 하고 그림으로 보여 줌.
- main push는 미리 허락됨: 확인(문법·시험·화면 오류 0)한 변경은 작업 브랜치 → `git push origin HEAD:main`. 강제 push·기록 다시 쓰기 금지, 거절되면 `git fetch origin main && git merge --no-edit origin/main` 뒤 다시. 올린 뒤 배포 확인·알림. 태그를 달라고 하면 같은 이름의 브랜치로(클라우드는 태그를 못 올림) — 표시용이라 새 커밋·지우기 금지.
- 먼저 물을 것: 되돌리기 어려운 일(서버 파일·시트 자료 지우기)·메일 발송처럼 바깥에 바로 닿는 변경. 말하지 않은 기능은 만들지 않고, 필요해 보이면 끝 보고에 한 줄로만(2026-12-23 사용자). 사용자가 할 일은 방법만. 권한·키·저장소가 필요하면 notes/00 '요청 카드' 그대로(안 되면 다음 칸, 새로 겪은 건 카드에 한 줄).
- 긴 작업은 단계마다 "단계 끝 / 전체 n/N / 지금(KST) / 100% 예상", 글마다 맨 앞에 'n/N · 하는 중: 번호(이름)'(같이 하는 번호는 다). 실수는 숨기지 말고 바로 알림.
- 속도·구조를 고칠 땐 7곳에 이미 있는 방법부터 비교해 옮기고(각 notes '하지 말 것' 먼저), 다른 곳에도 쓸 만한지 짚어 줌.
- 새 기능은 '같이 멈추는지'로 가름: 권한·자동 실행이 다르면 스크립트를 따로(시트는 그대로, 시트 ID로 그 탭만), 같은 자료면 파일만 나눔. 다시 쪼개기는 엉뚱한 데가 자주 깨질 때만.
- 새로 만들 때(고칠 때도 똑같이 — 코드·도구·스킬·훅 모두, 10곳 같은 글): 2026-12 구조변경의 골격이라 꼭 지킴(2026-12-24 사용자 "그 이후로도 지켜야 의미가 있는거니까"). ① 구조: 업무일지(seil-ledger-appscript) 구조를 지킴 = 읽기 → 검사 → 계산 → 쓰기로 역할을 나누고, 새 함수는 그 역할의 파일에 ② 읽고 쓰기: 한 번에 읽고 한 번에 씀(bulk read/write, 시트는 요청 하나에 읽기 1번·쓰기 1번), 더 필요하면 코드에 까닭을 적음 ③ 속도: 처음 만들 때부터 빠르게(독립 일은 동시에·조건 기다림), 재 보고 정함 ④ 주석: 만들고 나면 꼭 달기(하는 일과 까닭). 도구는 파일 머리에 언제 썼나·쓰는 법·통과 기준 ⑤ 먼저 찾기: 같은 일을 하는 공통 함수·도구가 있으면 새로 만들지 않고 씀(함수는 household-ledger notes/16 공통 함수표, 도구는 notes/00 3 find_tool), 두 곳 이상에서 쓰면 공통으로 옮김 ⑥ 전후 비교: 시험과 함께 만들고, 고친 뒤 결과가 전과 같은지 시험으로 확인 ⑦ 같이 정리: 설명 문서(CLAUDE.md·notes)를 같은 커밋에서 고치고, 안 쓰게 된 것은 그때 지움 ⑧ 먼저 묻기: 구조 자체를 바꿀 때는 먼저 여쭤봄. ①②④를 어긴 새 코드는 올리기 전 점검(shape.js)이 막음, 꼭 필요하면 그 자리에 까닭을 적음. 스킬은 같은 틀(언제 → 확인할 것 → 순서 → 끝난 뒤 검사)로 짧게, 실제 일은 공통 도구를 부름. 도구는 도구 폴더(tools/, 홈페이지는 notes/tools/)에, 일회용은 저장소 밖.
- 개인정보·키·시트 링크·금액은 저장소·외부 요청·채팅에 넣지 않고, 비밀값은 묻지도 찍지도 않음. 새 페이지엔 화면 오류 상자.
- 이 저장소: 주제 기록은 household-ledger notes/13, 커밋마다 한 일은 여기 notes/작업기록.md 맨 아래 한 줄(자동 commit-stats 커밋은 빼고). notes/00은 household-ledger 것을 봄. 2026-12 구조변경·최적화에서 바꾼 것·속도 전후·지운 것·되돌리는 법은 household-ledger notes/17.

## 기록 규칙 (토큰 아끼기, 7곳 공통)
- 이 파일은 세션마다 통째로 읽힘 → 규칙·지금 상태·색인만(60줄 안). 한 일·이유·수치는 색인의 notes 맨 아래 `- 날짜(KST): 무엇(사용자 "말")`, 새 주제는 다음 번호 파일 + 색인 한 줄. '지금'은 쌓지 말고 바꿔 씀(현재 상태·가리키는 줄만).
- 읽기는 색인이 가리키는 파일만, 긴 파일은 grep으로. 같은 내용은 한 곳에만 적고 나머지는 가리킴. notes 맨 위 요약은 지금과 맞게. 옛CLAUDE원문은 평소 안 읽음.
- 커밋마다 그 커밋에서 한 일을 notes/작업기록.md 맨 아래에 `- YYYY-MM-DD HH:MM(KST): 한 일 요약(사용자 "말")` 한 줄로 적어 같은 커밋에 넣음(저장소마다 한 파일, 쌓기만·고치지 않음, 자동 커밋은 빼고). 이유·수치는 주제별 notes에(2026-12-18 사용자 "무언가 커밋을 하면 그때 한일을 요약해서 별도 파일에 기록을 날짜와 함께 남겨줘").
