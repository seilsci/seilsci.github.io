// 커밋 기록 화면(index.html)이 자료를 못 받거나 깨진 자료가 와도 멀쩡한지, 숫자가 자료와 같은지
// 언제 썼나: 2026-12-22 사용자 "빈 값 … 중간에 끊김, 구글이나 외부 사이트가 응답하지 않을 때". index.html을 고친 뒤
// 쓰는 법: node tools/page_fail.js        통과 기준: 끝 줄 '모두 통과', 종료 코드 0 (실제 data.json으로 그려지는지는 screen_check.js, 세는 규칙은 commit_stats_test.py)
// 자료는 아래 가짜 값, 바깥 주소(GitHub API)는 막거나 가짜 답. 화면 시계는 NOW
const path = require('path'), { openPage, web, wait, eq, stepOf, runAll } = require('./test/page');
const ROOT = path.join(__dirname, '..'), NOW = '2026-12-22T08:30:00+09:00', day = (d, ...v) => ({ [d]: v });
const DATA = { updated: '2026-12-22 08:00', repos: {
  'stock-score': { days: { ...day('2026-01-05', 10, 0, 3, 0), ...day('2026-12-21', 5, 5, 0, 0), ...day('2026-12-22', 4, 3, 1, 0) } }, 'household-ledger': { days: day('2026-12-22', 2, 2, 0, 0) },
  'household-ledger/flight-tracker': { days: { ...day('2026-12-20', 3, 3, 0, 0), ...day('2026-12-22', 1, 1, 0, 0) } }, 'flight-tracker': { days: day('2026-12-22', 1, 1, 0, 0) },
  'Galaxy25-update': { days: day('2026-10-20', 2, 2, 0, 0) }, 'galaxy25-update': { days: day('2026-10-20', 1, 1, 0, 0) }, 'zz-new': { days: day('2026-12-21', 0, 0, 0, 0) } },
  actions: { month: '2026-12', free: 2000, budget: 3, usd_per_min: 0.006, repos: { a: 900, b: 500 }, days: { '2026-12-16': 70, '2026-12-22': 70, '2026-12-01': 1260 }, runs: {} } };
const J = JSON.stringify, open = async (W, o) => openPage({}, Object.assign({ url: W.url, now: NOW, flow: true, quick: true }, o));
const kpi = p => p.evaluate(() => [...document.querySelectorAll('#kpi div')].map(e => e.innerText.replace(/\s+/g, ' '))), act = p => p.evaluate(() => getComputedStyle(document.getElementById('act')).display === 'none' ? '' : [...document.querySelectorAll('#act div')].map(e => e.innerText.replace(/\s+/g, ' ')).join(' · '));
const upd = p => p.evaluate(() => document.getElementById('upd').textContent), pill = p => p.evaluate(() => (document.getElementById('pg-pill') || {}).textContent || ''), drawn = p => wait(p, () => document.querySelector('#chart svg'), null, 9000);
const GOOD = ['누적 24', '오늘 7', '어제 5'];

runAll([
  async log => {   // 숫자
    const W = await web(ROOT, { 'data.json': J(DATA) }), P = await open(W), { p } = P, step = stepOf(log, P);
    await step('숫자: 누적·오늘·어제(자동 커밋 빼고, 옮겨 간 항공권은 항공에, 대소문자만 다른 이름은 한 칸)', async () => { await drawn(p); eq(await kpi(p), GOOD, '위 칸'); eq(await upd(p), '시작 2026-01-05 · 갱신 2026-12-22 08:00 KST', '시각');
      eq(await p.evaluate(() => [...document.querySelectorAll('#tb thead tr')].slice(0, 3).map(r => [...r.children].map(c => c.textContent))), [['날짜', '주식', '항공', '가계', 'S25', '커밋', '디코', '세일', '순위', '업무', 'VBA', 'zz-new', '합'], ['누적', '15', '5', '2', '2', '0', '0', '0', '0', '0', '0', '0', '24'], ['30일', '8', '5', '2', '', '', '', '', '', '', '', '', '15']], '표 위 세 줄');
      eq(await p.evaluate(() => [...document.querySelectorAll('#tb tbody tr')].map(r => r.firstChild.textContent + '=' + r.lastChild.textContent)), ['12-22=7', '12-21=5', '12-20=3'], '날짜 줄'); });
    // 막대 고르기(공통 pgChart, 2026-12-23 사용자 "마우스 올리면 회색 표시 그날 정보 아래 표시"). over = 오늘에서 back일 앞 막대 위로(n = 보이는 날 수)
    const pick = () => p.evaluate(() => { const g = document.querySelector('#chart svg')._pgc, b = g.b; return { n: g.o.n, tip: document.getElementById('tip').textContent, x: b.style.display === 'none' ? null : Math.round(+b.getAttribute('x')) }; }), D21 = '2026-12-21 · 5개 — 주식 5';
    const over = async (back, n, touch) => { const b = await (await p.$('#chart svg')).boundingBox(), x = b.x + 26 + (b.width - 26) * (n - back - .5) / n, y = b.y + b.height / 2; if (touch) await p.dispatchEvent('#chart svg', 'pointerdown', { pointerType: 'touch', clientX: x, clientY: y, bubbles: true }); else await p.mouse.move(x, y); return pick(); };
    const left = async (back, n) => { const w = await p.evaluate(() => document.querySelector('#chart svg').viewBox.baseVal.width), u = (w - 26) / n, bw = Math.max(8, u); return Math.round(Math.max(26, Math.min(w - bw, 26 + (n - back - .5) * u - bw / 2))); };
    await step('막대에 올리면 회색 띠와 그날 저장소별 수, 손가락은 누르면', async () => {
      eq(await pick(), { n: 30, tip: '막대에 마우스를 올리거나 누르면 그날 저장소별 수', x: null }, '고르기 전'); eq(await over(0, 30), { n: 30, tip: '2026-12-22 · 7개 — 주식 3, 항공 2, 가계 2', x: await left(0, 30) }, '오늘'); eq(await over(1, 30, true), { n: 30, tip: D21, x: await left(1, 30) }, '손가락으로 어제');
    });
    await step('기간을 바꿔도, 새 자료로 다시 그려도 고른 날은 그대로 · 전체는 처음부터', async () => {
      await p.click('[data-r="90"]'); eq(await pick(), { n: 90, tip: D21, x: await left(1, 90) }, '90일'); await p.click('[data-r="0"]'); eq(await pick(), { n: 352, tip: D21, x: await left(1, 352) }, '전체'); eq(await p.evaluate(() => [...document.querySelectorAll('#tb tbody tr')].map(r => r.firstChild.textContent).join()), '12-22,12-21,12-20,10-20,01-05', '전체의 날짜 줄');
      const more = JSON.parse(J(DATA)); more.repos['stock-score'].days['2026-12-21'] = [6, 6, 0, 0]; await p.evaluate(d => show(d), more); eq((await pick()).tip, '2026-12-21 · 6개 — 주식 6', '새 자료'); await p.evaluate(d => show(d), DATA); await p.click('[data-r="90"]');
    });
    await step('숫자: Actions 줄(남은 무료·7일 평균·말일)', async () => eq(await act(p), '무료 600분 · 7일 평균 20분 · 말일 1,600분', 'Actions'));
    const A = (o, n) => p.evaluate(([o, n]) => { Object.assign(D.actions, o); actDraw(); return 0; }, [o, n]).then(() => act(p));
    await step('숫자: Actions 줄(다 쓰기 전·유료·멈춤·달이 바뀜·자료 없음)', async () => {
      eq(await A({ days: { '2026-12-22': 700 } }), '무료 600분 · 7일 평균 100분 · 무료 끝 12-28', '이 속도면 무료가 끝나는 날'); eq(await A({ billed: { min: 2100, usd: 0.6 } }), '유료 $0.60/3 · 7일 평균 100분 · 멈춤 12-26', '청구 자료·한도까지'); eq(await A({ days: { '2026-12-22': 70 } }), '유료 $0.60/3 · 7일 평균 10분 · 말일 $1.20', '유료 말일');
      eq(await A({ billed: null, days: {}, repos: {} }), '무료 2,000분 · 7일 평균 0분 · 말일 0분', '하나도 안 씀'); eq(await A({ month: '2026-11', repos: { a: 100 } }), '무료 1,900분 · 7일 평균 0분 · 말일 100분', '지난달 자료'); eq(await p.evaluate(() => { D.actions = null; actDraw(); }).then(() => act(p)), '', '자료 없음'); });
    await step('숫자: 말일 예상은 이번 달이 끝나는 때(다음 달 1일 오전 9시 KST)까지 남은 시간으로 — 말일에도, 1월 1일 새벽에도', async () => {
      const at = iso => p.evaluate(iso => { const real = Date.now; Date.now = () => Date.parse(iso + '+09:00'); D.actions = { month: '2026-12', free: 2000, budget: 3, usd_per_min: 0.006, repos: { a: 2400 }, days: Object.fromEntries([25, 26, 27, 28, 29, 30, 31].map(d => ['2026-12-' + d, 40])) }; actDraw(); Date.now = real; return 0; }, iso).then(() => act(p));   // 하루 40분
      eq([await at('2026-12-30T09:00:00'), await at('2026-12-31T03:00:00'), await at('2026-12-31T21:00:00'), await at('2027-01-01T03:00:00'), await at('2027-01-01T10:00:00')].map(x => x.split(' · ').slice(1).join(' · ')), ['7일 평균 34분 · 말일 $2.81', '7일 평균 40분 · 말일 $2.70', '7일 평균 40분 · 말일 $2.52', '7일 평균 34분 · 말일 $2.45', '7일 평균 34분 · 말일 $2.40'], '남은 48·30·12·6·0시간'); });
    await P.close(); W.close();
  },
  async log => {   // 처음인데 못 받음
    const W = await web(ROOT, { 'data.json': 503 }), P = await open(W), { p } = P, step = stepOf(log, P);
    for (const [what, bad, why] of [['오류 503', 503, '503'], ['끊김', 0, 'Failed to fetch'], ['구글 오류 쪽', '<html>오류', 'JSON'], ['반쯤 온 자료', J(DATA).slice(0, 300), 'JSON'], ['빈 답', '', 'JSON'], ['null', 'null', '모양'], ['저장소가 없음', '{"updated":"2026-12-22 21:00"}', '모양'], ['칸이 없음', '{"updated":"x","repos":{"a":{}}}', '모양'], ['칸이 null', '{"updated":"x","repos":{"a":null}}', '모양'], ['날짜 값이 틀림', '{"updated":"x","repos":{"a":{"days":{"2026-12-22":null}}}}', '모양'], ['날짜가 아님', '{"updated":"x","repos":{"a":{"days":{"오늘":[1,1,0,0]}}}}', '모양']])
      await step('처음 열 때 ' + what + ' → 까닭과 다시 불러오기, 누르면 그려짐', async () => {
        W.bad['data.json'] = bad; await p.evaluate(() => localStorage.clear()); await p.goto(W.url); if (!await wait(p, () => document.querySelector('.err button'), null, 9000)) return '단추가 없음: ' + await upd(p); const t = await upd(p); if (!t.startsWith('자료를 못 받음(') || !t.includes(why)) return t;
        W.bad['data.json'] = J(DATA); await p.click('.err button'); if (!await drawn(p)) return '눌러도 안 그려짐: ' + await upd(p); eq(await kpi(p), GOOD, '위 칸'); });
    await P.close(); W.close();
  },
  async log => {   // 지난 자료가 있음
    const W = await web(ROOT, { 'data.json': J(DATA) }), P = await open(W), { p } = P, step = stepOf(log, P), more = JSON.parse(J(DATA)); more.repos['stock-score'].days['2026-12-22'] = [9, 8, 1, 0]; more.updated = '2026-12-22 08:28'; await drawn(p);
    await step('지난 자료로 바로 그리고, 못 받으면 띠 → 누르면 새 자료', async () => { W.bad['data.json'] = 0; await p.reload(); await drawn(p); eq(await kpi(p), GOOD, '지난 자료'); if (!await wait(p, () => /못 받음 · 눌러서 다시/.test((document.getElementById('pg-pill') || {}).textContent), null, 9000)) return '띠: ' + await pill(p);
      W.bad['data.json'] = J(more); await p.click('#pg-pill'); if (!await wait(p, () => !document.getElementById('pg-pill'))) return '띠가 안 사라짐: ' + await pill(p); eq(await kpi(p), ['누적 29', '오늘 12', '어제 5'], '새 자료'); eq((await upd(p)).slice(-20), '2026-12-22 08:28 KST', '시각'); });
    await step('깨진 자료가 와도 지난 자료 그대로, 다시 열어도 멀쩡', async () => { for (const t of ['null', '{"repos":{"a":{}}}', '{"repos":[]}', '[]', '"x"']) { W.bad['data.json'] = t; await p.reload(); await drawn(p); if (!await wait(p, () => /못 받음/.test((document.getElementById('pg-pill') || {}).textContent), null, 9000)) return t + ' 띠: ' + await pill(p); eq(await kpi(p), ['누적 29', '오늘 12', '어제 5'], t); } W.bad['data.json'] = J(more); });
    await step('기기에 남은 자료가 깨졌으면 새로 받아 그림', async () => { for (const t of ['{', 'null', '{}', '{"repos":{"a":{}}}', '{"repos":{"a":null}}', '{"repos":{"a":{"days":{"x":[1]}}},"updated":1}']) { await p.evaluate(s => localStorage.setItem('cs_data', s), t); await p.reload(); if (!await wait(p, () => /누적\s*29/.test(document.getElementById('kpi').innerText))) return t + ': ' + await kpi(p) + ' / ' + await upd(p); } });
    await step('5분 지나 돌아오면 새로 받음, 그 전이면 그대로', async () => { W.bad['data.json'] = J(DATA); await p.clock.setSystemTime(new Date(+new Date(NOW) + 2 * 6e4)); await p.evaluate(() => dispatchEvent(new Event('focus'))); await P.idle(); eq((await kpi(p))[0], '누적 29', '2분 뒤'); await p.clock.setSystemTime(new Date(+new Date(NOW) + 9 * 6e4)); await p.evaluate(() => dispatchEvent(new Event('focus'))); if (!await wait(p, () => /누적\s*24/.test(document.getElementById('kpi').innerText))) return '9분 뒤에도 그대로'; });
    await P.close(); W.close();
  },
  async log => {   // 저장이 막힌 브라우저 · GitHub API(마지막 확인 시각)
    const W = await web(ROOT, { 'data.json': J(DATA) }), P = await open(W, { init: () => { ['localStorage', 'sessionStorage'].forEach(k => Object.defineProperty(window, k, { get() { throw new DOMException('막힘', 'SecurityError'); } })); } }), { p } = P, step = stepOf(log, P); let say = null; await p.route(/^https:/, r => say === null ? r.abort() : r.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*' }, body: say }));
    await step('저장이 막힌 브라우저에서도 그려짐', async () => { await p.reload(); await drawn(p); eq(await kpi(p), GOOD, '위 칸'); });
    await step('마지막 확인 시각: 더 늦은 실행이 있으면 그 시각, 이상한 답이면 자료 시각 그대로', async () => { for (const [t, w] of [['{"workflow_runs":[{"updated_at":"2026-12-21T23:28:40Z"}]}', '08:28'], ['{"workflow_runs":[{"updated_at":"2026-12-21T22:00:00Z"}]}', '08:00'], ['{"workflow_runs":[]}', '08:00'], ['{"workflow_runs":[{"updated_at":"어제"}]}', '08:00'], ['<html>', '08:00'], ['null', '08:00']]) { say = t; await p.reload(); await drawn(p); await P.idle(); eq((await upd(p)).slice(-9), w + ' KST', t); } });
    await P.close(); W.close();
  }
]);
