#!/usr/bin/env python3
"""저장소별 하루 커밋 수 → <이 저장소>/data.json (첫 화면 index.html이 그림; 사이트를 seilsci.github.io로 옮기면 그쪽 tools/에 있음)
언제: 2026-12-17 "한곳에서 누적해서 보고싶어서". Claude 작업이 끝날 때 notecheck 훅이 자동으로 부름(손으로 돌려도 됨).
쓰는 법: python3 tools/commit_stats.py [--no-fetch] [--out 파일]   (--out: 그 파일을 옛 값으로 읽고 거기에 씀, 훅이 씀)
  /home/user(이 저장소의 부모) 아래 저장소들의 origin/main 기록을 KST 날짜별로 셈(merge 제외).
  저장소 목록은 정해 두지 않음: 옆 폴더 중 origin이 github.com/seilsci/… 이고 fetch(또는 origin/main)가 되는 것은 다 셈
  → 새 저장소가 생기면 자동으로 새 칸(2026-12-18 사용자 "새 저장소 생기면 자동으로 붙게"). GitHub에서 지운 옛 폴더(company-homepage 등)는 fetch가 안 돼 빠짐.
  여기 없거나 못 받은 저장소는 기존 data.json 값을 그대로 둠(지난 자료가 깨져 있으면 --out은 멈춤). 이 자료를 올리는 커밋(제목 'commit-stats:')은 아예 안 셈.
  하루 칸 = [전체, claude, 자동, codex]. 화면 수 = 전체 − 자동 = 사용자가 시킨 일만 → 아무것도 안 시킨 날은 0
  (2026-12-18 사용자 "내가 아무것도 안시키면 그날 커밋이 0이어야해 … 자동으로 쌓이는 커밋은 카운팅하지 않는거야",
   "이번에만 그렇게 하는게 아니라 규칙으로 앞으로도 자동으로 걸러지게"). 커밋마다 kind()가 위에서부터 정함:
    1. 제목 끝 '(자동)'·'(자동, …)' → 자동. 누가 올렸든 — 자동으로 커밋하는 프로그램·예약 작업은 이 표식을 붙임
    2. Claude(작성자나 Co-Authored-By) → 셈(시킨 일)
    3. 봇(이름·메일에 [bot]·github-actions) → 자동
    4. 사람이 GitHub 웹에서 손으로(커미터 'GitHub': 업로드·웹 편집·PR 머지), CLAUDE_FROM 전 사람 커밋(Codex·직접) → 셈
       (CODEX 저장소의 그 날짜 전이면 codex 칸, 사용자 "5월은 chatgpt codex")
    5. 그 밖 = CLAUDE_FROM부터 사용자 이름으로 PC·API에서 올라온 Claude 아닌 커밋 → 자동(PC 시험·학습 결과, master.sh, 화면 저장 ghSave …).
       이날부터 시키는 일은 모두 Claude로 하므로 제목이 무엇이든 프로그램이 올린 것 → 새 자동 프로그램이 생겨도 저절로 빠짐.
  SPLIT: 다른 저장소로 옮겨 간 일의 옛 커밋을 그 칸으로 — 지금 옛 항공권(가계 원본·이 저장소 flight/ → 'household-ledger/flight-tracker'·
    'seilsci.github.io/flight-tracker', 화면이 항공 칸에 더함). 원래 저장소 칸에선 빠짐(합은 그대로).
  화면은 전체 − 자동만 씀(Claude 비율 카드는 12-18 뺌, 다시 쓰면 claude / (전체 − 자동 − codex)).
통과 기준: data.json이 만들어지고 days 합 = 저장소별 total, 출력 줄의 '오늘' 수가 git log로 센 것과 같음,
  Claude 커밋이 없는 날의 화면 수는 웹에서 손으로 한 커밋·CLAUDE_FROM 전 커밋뿐. 고친 뒤 시험은 python3 tools/commit_stats_test.py
"""
import json, os, re, subprocess, sys, datetime as dt
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, '.git')) and os.path.dirname(ROOT) != ROOT: ROOT = os.path.dirname(ROOT)   # 이 파일이 든 저장소(stock-score tools/ 또는 seilsci.github.io tools/)
BASE = os.path.dirname(ROOT)
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'data.json')
CLAUDE_FROM = '2026-11-18'   # 첫 Claude 커밋(디코더·VBA). 이날부터 사용자 이름으로 PC·API에서 올라온 Claude 아닌 커밋 = 프로그램(자동)
AUTO_MARK = re.compile(r'\(자동(, [^)]*)?\)\s*$')   # 제목 끝 자동 표식: '…(자동)', '…(자동, Actions)'
CODEX = {'seilsci-homepage': '2026-06-01'}   # 이 날짜 전 Claude 아닌 커밋은 ChatGPT Codex
# 다른 저장소로 옮겨 간 일을 옛 커밋까지 그 칸으로(2026-12-19 사용자 "옛 항공권 커밋도 '항공' 칸으로"): 바꾼 코드 파일(notes/·.md 빼고) 중
# 절반 이상이 이 이름이면 '저장소/옮겨 간 저장소' 칸으로 셈 → 화면 index.html subMerge가 옮겨 간 저장소 칸(항공 = flight-tracker)에 더함. 원래 칸에선 빠짐.
# 항공권은 원래 가계 저장소(apps-flight/·Flight.gs·flight.html·flight 시험)와 이 저장소 flight/(사이트 화면)에 있었음.
SPLIT = {'household-ledger': {'flight-tracker': re.compile(r'flight', re.I)}, 'seilsci.github.io': {'flight-tracker': re.compile(r'^flight/')}}
KST = dt.timezone(dt.timedelta(hours=9))

def git(r, *a):   # 실패하면 None(읽다가 끊긴 반쪽 글을 쓰지 않게). 커밋 글이 옛 인코딩(CP949)이어도 읽음
    p = subprocess.run(['git', '-C', r, *a], capture_output=True, encoding='utf-8', errors='replace')
    return None if p.returncode else p.stdout

def repos():   # 옆 폴더 중 seilsci GitHub 저장소
    out = []
    for n in sorted(os.listdir(BASE)):
        r = os.path.join(BASE, n)
        if os.path.isdir(os.path.join(r, '.git')) and re.search(r'github\.com[/:]seilsci/', git(r, 'remote', 'get-url', 'origin') or ''): out.append(n)
    return out

def kind(who, co, cn, s, d):   # 'claude' 시킨 일 · 'person' 사람이 직접 · 'auto' 안 셈 — 규칙은 맨 위 설명 1~5
    # who = 작성자 '이름 메일', co = Co-Authored-By, cn = 커미터 이름(웹에서 손으로 하면 'GitHub', PC·API면 사용자 이름), s = 제목, d = KST 날짜
    if AUTO_MARK.search(s): return 'auto'
    if 'claude' in (who + co).lower(): return 'claude'
    if '[bot]' in who or 'github-actions' in who.lower(): return 'auto'
    if cn == 'GitHub' or d < CLAUDE_FROM: return 'person'
    return 'auto'

def count(r, fetch):   # 셀 수 없으면(fetch 실패·origin/main 없음·읽다가 끊김) None → 지난 수 그대로
    if fetch:
        try:
            if subprocess.run(['git', '-C', r, 'fetch', '-q', 'origin', 'main'], capture_output=True, timeout=60).returncode: return None
        except subprocess.TimeoutExpired: return None
    ref = 'origin/main'
    if not git(r, 'rev-parse', '-q', '--verify', ref): return None
    name = os.path.basename(r)
    sp = next((v for k, v in SPLIT.items() if k.lower() == name.lower()), {})
    fmt = '--format=\x1e%at\x1f%an %ae\x1f%(trailers:key=Co-Authored-By,valueonly,separator=;)\x1f%cn\x1f%s\x1d'
    out = git(r, '-c', 'core.quotepath=off', 'log', ref, '--no-merges', fmt, *(['--name-only', '--no-renames'] if sp else []))   # --no-renames: 이름 바뀜 찾기는 파일 내용이 필요(Actions는 내용 없이 받음 → 중간에 멈춰 가계 106으로 잘림, 2026-12-19)
    if out is None: return None
    new = lambda: defaultdict(lambda: [0, 0, 0, 0])
    days, sub = new(), {k: new() for k in sp}
    cx = CODEX.get(name, '')
    for rec in out.split('\x1e'):
        head, _, fl = rec.partition('\x1d')
        p = head.strip('\n').split('\x1f')
        if len(p) < 5 or not p[0].strip() or p[4].startswith('commit-stats:'): continue
        d = dt.datetime.fromtimestamp(int(p[0]), KST).strftime('%Y-%m-%d')
        k = kind(p[1], p[2], p[3], p[4], d)
        files = [f for f in fl.split('\n') if f.strip()]
        code = [f for f in files if not (f.startswith('notes/') or f.endswith('.md'))] or files
        tgt = next((sub[n] for n, rx in sp.items() if code and 2 * sum(bool(rx.search(f)) for f in code) >= len(code)), days)
        tgt[d][0] += 1
        if k == 'claude': tgt[d][1] += 1
        elif k == 'auto': tgt[d][2] += 1
        elif d < cx: tgt[d][3] += 1
    days = dict(sorted(days.items()))
    if sub: days['_sub'] = {n: dict(sorted(v.items())) for n, v in sub.items()}
    if (git(r, 'rev-parse', '--is-shallow-repository') or '').strip() == 'true': days['_part'] = True   # 얕은 받기: 기록의 일부만 봄
    return days

def part_merge(rp, name, days):   # 얕게 받은 저장소(세션은 최근 50개만 받음)는 날마다 지난 수와 이번에 센 수 중 큰 쪽(같으면 이번 것)
    # 2026-12-18: 세션 훅이 얕은 기록으로 세어 누적이 줄었다가(주식 1160→279) Actions(전체 받기)가 다시 늘리길 되풀이함 → 얕은 기록은 모자랄 수만 있음.
    # 2026-12-22: '보이는 첫 날부터 새 값'이던 것을 바꿈 — 최근 50개가 모두 commit-stats면 누적이 통째로 지워지고, 옛 날짜 커밋이 섞이면 사이 날들이 지워졌음.
    o, z = next((v['days'] for k, v in rp.items() if k.lower() == name.lower()), {}), [0, 0, 0, 0]
    return {d: max(days.get(d, z), o.get(d, z), key=lambda v: v[0]) for d in sorted({*o, *days})}

def case_merge(rp, fresh):   # 대소문자만 다른 이름 = 한 저장소(2026-12-18 사용자 "galaxy25-update가 S25인데")
    # Actions는 GitHub 이름(Galaxy25-update)으로, 훅은 세션 폴더 이름(galaxy25-update)으로 세어 두 칸이 됨 → 하나만 남김.
    # 이름은 대문자가 있는 쪽(GitHub 이름), 값은 이번에 센 쪽(둘 다면 누적 큰 쪽). 더하면 두 번 셈.
    g = defaultdict(list)
    for k in rp: g[k.lower()].append(k)
    for ks in g.values():
        if len(ks) < 2: continue
        keep = max(ks, key=lambda k: (k != k.lower(), k))
        best = max([k for k in ks if k in fresh] or ks, key=lambda k: sum(v[0] for v in rp[k]['days'].values()))
        v = rp[best]
        for k in ks: del rp[k]
        rp[keep] = v

FREE_MIN, BUDGET_USD, USD_PER_MIN = 2000, 3, 0.006   # 비공개 저장소 Actions 무료 분/달·유료 한도($, Budgets의 Actions)·리눅스 분당 값

def actions_usage(names, old):   # 이번 달(UTC, GitHub 청구 달) 비공개 저장소 Actions 사용 분 — 2026-12-21 사용자 "커밋 페이지에 몇분남았는지 하루에 몇분 쓰는지"
    # 청구와 같게: 실행(시도)마다 작업(job) 중 러너를 받은 것의 (끝−시작)을 분 올림해 더함. 실행 단위(줄 서 기다린 시간 포함)로 세면
    # 12/21 2,118분·$0.72로 청구 화면($0.09)과 크게 달랐음 → 작업 단위 2,013분·$0.08로 맞음(사용자 "너무 다른데?").
    # 끝난 실행은 runs{저장소:{'실행id.시도':[KST날짜,분]}}에 저장해 두고 새 실행만 작업 목록을 받음. 공개 저장소는 무료라 뺌.
    # gh가 없거나 못 읽는 저장소는 지난 값 그대로(이번 달일 때만). 결과 {'month','free','budget','usd_per_min','repos':{이름:분},'days':{KST날짜:분},'runs'}
    now = dt.datetime.now(dt.timezone.utc); month = now.strftime('%Y-%m')
    prev = old if old and old.get('month') == month and 'runs' in old else {'runs': {}}
    iso = lambda x: dt.datetime.fromisoformat(x.replace('Z', '+00:00'))
    def gh(path):
        o = subprocess.run(['gh', 'api', path], capture_output=True, text=True, timeout=60)
        if o.returncode: raise RuntimeError(path)
        return json.loads(o.stdout or '{}')
    # 차례로 물으면 홈페이지 실행 목록(100개씩 여러 쪽)만 9초 → 한꺼번에: ① 비공개인지 + 지난번에 센 저장소의 목록(그때 실행 수만큼의 쪽) ② 나머지 쪽 ③ 새 실행의 작업
    priv, total, todo, bad = {}, {}, {}, set()   # bad = 하나라도 못 읽었거나 모양이 다른 저장소 → 통째로 지난 값 그대로
    cache = {n: dict(prev['runs'].get(n, {})) for n in names}
    def ask(jobs):   # [(저장소, 주소, use, …)]를 한꺼번에 묻고, 답마다 차례로 use(답, 저장소, …)
        def one(x):
            try: return gh(x[1])
            except Exception: return None
        for x, w in zip(jobs, list(ex.map(one, jobs))):
            try: x[2](w, x[0], *x[3:])
            except Exception: bad.add(x[0])
    def head(w, n): priv[n] = w['private'] is True
    def some(w, n):   # 실행 목록 한 쪽 → 물을 작업
        total[n] = int(w['total_count'])
        for r in w['workflow_runs']:
            if r['status'] == 'completed':
                for at in range(1, (r.get('run_attempt') or 1) + 1): todo[n, f"{r['id']}.{at}"] = f"repos/seilsci/{n}/actions/runs/{r['id']}/attempts/{at}/jobs"
    def add(w, n, key):
        m, day = 0, ''
        for j in w.get('jobs', []):
            if not (j.get('runner_name') and j.get('started_at') and j.get('completed_at')): continue   # 러너를 못 받은 작업(한도에 막힘)은 청구 안 됨
            m += max(1, -(-int((iso(j['completed_at']) - iso(j['started_at'])).total_seconds()) // 60))
            day = day or iso(j['started_at']).astimezone(KST).strftime('%Y-%m-%d')
        cache[n][key] = [day, m]
    pages = lambda n, a, b: [(n, f'repos/seilsci/{n}/actions/runs?per_page=100&page={k}&created=>={month}-01', some) for k in range(a, min(b, 30) + 1)]
    with ThreadPoolExecutor(12) as ex:
        had = {n: len(cache[n]) // 100 + 1 if cache[n] else 0 for n in names}
        ask([(n, f'repos/seilsci/{n}', head) for n in names] + [p for n in names for p in pages(n, 1, had[n])]); mine = [n for n in names if priv.get(n)]
        ask([p for n in mine if not had[n] for p in pages(n, 1, 1)])
        ask([p for n in mine if n not in bad for p in pages(n, max(had[n], 1) + 1, -(-total[n] // 100))])
        ask([(n, u, add, key) for (n, key), u in todo.items() if n in mine and n not in bad and key not in cache[n]])
    got = {n: cache[n] if n in mine and n not in bad else None for n in names}
    ok = {n: c for n, c in got.items() if c is not None}
    print(f"Actions 사용 분 새로 읽음: {sorted(ok) or '없음(gh 권한 — 지난 값 그대로)'}")
    if not ok and not prev['runs']: return old if old and old.get('month') == month else None
    runs = {**prev['runs'], **ok}
    days, repos = defaultdict(int), {}
    for n, c in runs.items():
        repos[n] = sum(m for _, m in c.values())
        for d, m in c.values():
            if m: days[d] += m
    out = {'month': month, 'free': FREE_MIN, 'budget': BUDGET_USD, 'usd_per_min': USD_PER_MIN,
           'repos': repos, 'days': dict(sorted(days.items())), 'runs': runs}
    bill = billed(now, {n.lower() for n in runs})
    if bill: out['billed'] = bill
    return out

def billed(now, private):   # GitHub 청구 자료 그대로(사용자 "반올림도 해서 깃허브랑 맞춰줘") — 토큰에 계정 권한 Plan: Read-only가 있어야 읽힘, 없으면 None(화면은 위에서 센 값)
    # 비공개 저장소 Actions 분(quantity 합)과 실제 낼 돈(netAmount 합 = 무료 할인 뺀 값, Budgets 화면의 spent와 같음)
    try:
        o = subprocess.run(['gh', 'api', f'users/seilsci/settings/billing/usage?year={now.year}&month={now.month}'], capture_output=True, text=True, timeout=60)
        if o.returncode: print('청구 자료 못 읽음(토큰에 Plan 읽기 권한 없음) → 센 값 사용'); return None
        act = [u for u in json.loads(o.stdout).get('usageItems', []) if u.get('product') == 'actions']
        it = [u for u in act if str(u.get('unitType', '')).lower() == 'minutes' and str(u.get('repositoryName', '')).split('/')[-1].lower() in private]   # 분은 비공개 저장소만(공개는 무료)
        b = {'min': round(sum(u.get('quantity', 0) for u in it)), 'usd': round(sum(u.get('netAmount', 0) for u in act), 2)}   # 돈은 전부(공개는 0)
        print(f"청구 자료: Actions {b['min']}분, 낼 돈 ${b['usd']}")
        return b
    except Exception as e:
        print('청구 자료 못 읽음', e); return None

def last(out):   # 지난 자료. 처음이면 빈 것, 깨졌으면 None
    try:
        with open(out, encoding='utf-8') as f: d = json.load(f)
        return d if all(isinstance(v['days'], dict) for v in d['repos'].values()) else None
    except FileNotFoundError: return {'repos': {}}
    except Exception: return None

def main():
    fetch = '--no-fetch' not in sys.argv
    old = last(OUT)
    if old is None:   # Actions는 전체를 받아 세므로 새로 만들어도 되지만, 훅(--out)은 얕은 기록이라 누적을 잃음
        if '--out' in sys.argv: sys.exit('멈춤: 지난 자료를 못 읽음(' + OUT + ') — 덮어쓰지 않음')
        print('지난 자료가 깨져 있어 새로 셈'); old = {'repos': {}}
    data = {'updated': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'repos': old.get('repos', {})}
    today = dt.datetime.now(KST).strftime('%Y-%m-%d')
    names = repos()
    with ThreadPoolExecutor(8) as ex:   # 저장소마다 fetch·log를 동시에(7곳 0.5초, 2026-12-18)
        res = list(ex.map(lambda n: count(os.path.join(BASE, n), fetch), names))
    for name, days in zip(names, res):
        if days is None: print(f"{name:24} 건너뜀(GitHub에서 못 받음)"); continue
        part = days.pop('_part', False)
        for n, sd in days.pop('_sub', {}).items():   # SPLIT 칸('저장소/옮겨 간 저장소')
            key = name + '/' + n
            data['repos'][key] = {'days': part_merge(data['repos'], key, sd) if part else sd}
        if part: days = part_merge(data['repos'], name, days)
        data['repos'][name] = {'days': days}
        t = [sum(v[i] for v in days.values()) for i in range(4)]
        print(f"{name:24} 누적 {t[0]:4}  오늘 {days.get(today, [0])[0]:3}  claude {t[1]:4}  자동 {t[2]:3}  codex {t[3]:3}"
              f"  사람 {t[0] - t[1] - t[2] - t[3]:3}  → 화면 {t[0] - t[2]:4}")
    fresh = {n for n, d in zip(names, res) if d is not None}
    case_merge(data['repos'], fresh | {k for k in data['repos'] if k.split('/')[0] in fresh})
    act = actions_usage(names, old.get('actions'))
    if act:
        data['actions'] = act
        print(f"Actions {act['month']}: {sum(act['repos'].values())}분 / 무료 {act['free']}분", act['repos'])
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    s = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(OUT, 'w', encoding='utf-8') as f: f.write(s + '\n')

if __name__ == '__main__':
    main()
