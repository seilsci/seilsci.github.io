#!/usr/bin/env node
// 첫 화면(index.html = 커밋 기록) 화면 오류 점검.
// 언제: 2026-12-18 사용자 "화면 점검 훅도 전부 넣어줘" — index.html·data.json·tools/를 고쳐 올리기 전에 precheck 훅이 돌림.
// 쓰는 법: node tools/screen_check.js   (저장소 어디서나, 로컬 서버를 잠깐 띄워 Playwright로 엶. 바깥 API(GitHub) 요청은 막고 봄)
// 먼저 공통 화면 코드·판 번호가 맞는지 봄(tools/pages/page_ver.py --check: 고치고 안 돌렸으면 실패 — 열린 폰 화면이 새 판을 못 받음).
// 통과 기준: page_ver ok · pageerror 0 · 화면 오류 상자 빈칸 · data.json을 읽어 본문에 글자가 그려짐 → 끝 줄 "통과", 종료 코드 0.
const { spawn, spawnSync } = require('child_process');
const path = require('path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..');
const port = 8700 + Math.floor(Math.random() * 200);
(async () => {
  const srv = spawn('python3', ['-m', 'http.server', String(port), '--bind', '127.0.0.1'], { cwd: root, stdio: 'ignore' });
  let fail = [];
  const v = spawnSync('python3', ['-B', 'tools/pages/page_ver.py', '--check', 'index.html'], { cwd: root, encoding: 'utf8' }); if (v.status) fail.push((v.stdout + v.stderr).trim());
  try {
    for (let i = 0; i < 40; i++) { try { await fetch(`http://127.0.0.1:${port}/`); break; } catch (e) { await new Promise(r => setTimeout(r, 150)); } }
    const b = await chromium.launch(), pg = await b.newPage();
    const errs = [];
    pg.on('pageerror', e => errs.push(String(e.message || e)));
    await pg.route(u => !String(u).startsWith(`http://127.0.0.1:${port}`), r => r.abort());
    await pg.goto(`http://127.0.0.1:${port}/index.html`, { waitUntil: 'load' });
    await pg.waitForTimeout(1500);
    const box = await pg.evaluate(() => { const e = document.getElementById('scrErr'); return e ? e.textContent.trim() : ''; });
    const len = await pg.evaluate(() => document.body.innerText.trim().length);
    await b.close();
    if (errs.length) fail.push('pageerror ' + errs.length + ': ' + errs[0]);
    if (box) fail.push('화면 오류 상자: ' + box.slice(0, 200));
    if (len < 50) fail.push('본문 글자 ' + len + '개(자료를 못 그림)');
    console.log(JSON.stringify({ pageerror: errs.length, errBox: box ? 1 : 0, bodyChars: len }));
  } catch (e) { fail.push(String(e)); } finally { srv.kill(); }
  console.log(fail.length ? '실패\n' + fail.join('\n') : '통과');
  process.exit(fail.length ? 1 : 0);
})();
