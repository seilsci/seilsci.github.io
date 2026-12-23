#!/usr/bin/env node
// 첫 화면(index.html = 커밋 기록)이 실제 data.json으로 오류 없이 그려지는지 + 공통 화면 코드·판 번호가 맞는지(고치고 page_ver.py를 안 돌렸으면 실패 — 열린 폰 화면이 새 판을 못 받음)
// 언제: index.html·data.json·tools/pages/를 고친 뒤(훅이 저절로, 2026-12-18 사용자 "화면 점검 훅도 전부 넣어줘")
// 쓰는 법: node tools/screen_check.js        통과 기준: 끝 줄 '통과', 종료 코드 0 (자료를 못 받거나 깨졌을 때는 page_fail.js). 바깥 요청(GitHub API)은 막고 봄
const path = require('path'), { spawnSync } = require('child_process'), { web, look, end } = require('./test/page'), ROOT = path.join(__dirname, '..');
(async () => {
  const v = spawnSync('python3', ['-B', 'tools/pages/page_ver.py', '--check', 'index.html'], { cwd: ROOT, encoding: 'utf8' }), bad = v.status ? [(v.stdout + v.stderr).trim()] : [];
  bad.push(...await look(await web(ROOT), 'index.html', { must: ['#kpi div', '#chart svg', '#tb tbody tr'] }));
  console.log(bad.length ? '실패\n' + bad.join('\n') : '통과'); await end(bad.length ? 1 : 0);
})();
