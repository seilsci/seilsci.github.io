#!/usr/bin/env python3
"""저장소별 하루 커밋 수 → <이 저장소>/data.json (첫 화면 index.html이 그림; 사이트를 seilsci.github.io로 옮기면 그쪽 tools/에 있음)
언제: 2026-12-17 "한곳에서 누적해서 보고싶어서". Claude 작업이 끝날 때 notecheck 훅이 자동으로 부름(손으로 돌려도 됨).
쓰는 법: python3 tools/commit_stats.py [--no-fetch] [--out 파일]   (--out: 그 파일을 옛 값으로 읽고 거기에 씀, 훅이 씀)
  /home/user(이 저장소의 부모) 아래 저장소들의 origin/main 기록을 KST 날짜별로 셈(merge 제외).
  저장소 목록은 정해 두지 않음: 옆 폴더 중 origin이 github.com/seilsci/… 이고 fetch(또는 origin/main)가 되는 것은 다 셈
  → 새 저장소가 생기면 자동으로 새 칸(2026-12-18 사용자 "새 저장소 생기면 자동으로 붙게"). GitHub에서 지운 옛 폴더(company-homepage 등)는 fetch가 안 돼 빠짐.
  claude = 작성자나 Co-Authored-By에 claude가 있는 커밋. 여기 없는 저장소는 기존 data.json 값을 그대로 둠.
  훅이 올리는 자동 커밋(제목 'commit-stats:')은 세지 않음.
  하루 칸 = [전체, claude, 자동, codex]. 자동 = 봇(GitHub Actions)·PC 시험 결과 커밋, codex = CODEX 저장소의 그 날짜 전 Claude 아닌 커밋
  (사용자 2026-12-18 "5월은 chatgpt codex"). 지금 화면은 전체 수만 씀(Claude 비율 카드는 12-18 뺌, 다시 쓰면 claude / (전체 − 자동 − codex)).
통과 기준: data.json이 만들어지고 days 합 = 저장소별 total, 출력 줄의 '오늘' 수가 git log로 센 것과 같음.
"""
import json, os, re, subprocess, sys, datetime as dt
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, '.git')) and os.path.dirname(ROOT) != ROOT: ROOT = os.path.dirname(ROOT)   # 이 파일이 든 저장소(stock-score tools/ 또는 seilsci.github.io tools/)
BASE = os.path.dirname(ROOT)
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'data.json')
AUTO_SUBJ = ('시험 결과 (',)            # PC stock_exp.bat가 올리는 결과 커밋
CODEX = {'seilsci-homepage': '2026-06-01'}   # 이 날짜 전 Claude 아닌 커밋은 ChatGPT Codex
KST = dt.timezone(dt.timedelta(hours=9))

def git(r, *a):
    return subprocess.run(['git', '-C', r, *a], capture_output=True, text=True).stdout

def repos():   # 옆 폴더 중 seilsci GitHub 저장소
    out = []
    for n in sorted(os.listdir(BASE)):
        r = os.path.join(BASE, n)
        if os.path.isdir(os.path.join(r, '.git')) and re.search(r'github\.com[/:]seilsci/', git(r, 'remote', 'get-url', 'origin')): out.append(n)
    return out

def count(r, fetch):   # 셀 수 없으면(fetch 실패·origin/main 없음) None
    if fetch:
        try:
            if subprocess.run(['git', '-C', r, 'fetch', '-q', 'origin', 'main'], capture_output=True, timeout=60).returncode: return None
        except subprocess.TimeoutExpired: return None
    if not git(r, 'rev-parse', '-q', '--verify', 'origin/main').strip(): return None
    ref = 'origin/main'
    out = git(r, 'log', ref, '--no-merges', '--format=%at\x1f%an %ae\x1f%(trailers:key=Co-Authored-By,valueonly,separator=;)\x1f%s\x1e')
    days = defaultdict(lambda: [0, 0, 0, 0])
    cx = CODEX.get(os.path.basename(r), '')
    for rec in out.split('\x1e'):
        p = rec.strip('\n').split('\x1f')
        if len(p) < 4 or not p[0].strip() or p[3].startswith('commit-stats:'): continue
        d = dt.datetime.fromtimestamp(int(p[0]), KST).strftime('%Y-%m-%d')
        days[d][0] += 1
        if 'claude' in (p[1] + p[2]).lower(): days[d][1] += 1
        elif '[bot]' in p[1] or p[3].startswith(AUTO_SUBJ): days[d][2] += 1
        elif d < cx: days[d][3] += 1
    days = dict(sorted(days.items()))
    if git(r, 'rev-parse', '--is-shallow-repository').strip() == 'true' and days: days['_cut'] = next(iter(days))   # 얕은 받기: 이 날짜부터만 봄
    return days

def shallow_merge(rp, name, days, cut):   # 얕게 받은 저장소(세션은 최근 50개만 받음)는 본 날짜만 바꿈
    # 2026-12-18: 세션 훅이 얕은 기록으로 세어 누적이 줄었다가(주식 1160→279) Actions(전체 받기)가 다시 늘리길 되풀이함.
    # cut(받은 기록의 첫 날)보다 앞은 옛 값 그대로, cut 날은 큰 쪽(잘렸을 수 있음), 뒤는 새로 센 값.
    o = next((v['days'] for k, v in rp.items() if k.lower() == name.lower()), {})
    m = {d: v for d, v in o.items() if d < cut}
    m[cut] = max(o.get(cut, [0, 0, 0, 0]), days[cut], key=lambda v: v[0])
    m.update({d: v for d, v in days.items() if d > cut})
    return dict(sorted(m.items()))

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

def main():
    fetch = '--no-fetch' not in sys.argv
    try: old = json.load(open(OUT))
    except Exception: old = {'repos': {}}
    data = {'updated': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'repos': old.get('repos', {})}
    today = dt.datetime.now(KST).strftime('%Y-%m-%d')
    names = repos()
    with ThreadPoolExecutor(8) as ex:   # 저장소마다 fetch·log를 동시에(7곳 0.5초, 2026-12-18)
        res = list(ex.map(lambda n: count(os.path.join(BASE, n), fetch), names))
    for name, days in zip(names, res):
        if days is None: print(f"{name:24} 건너뜀(GitHub에서 못 받음)"); continue
        cut = days.pop('_cut', '')
        if cut: days = shallow_merge(data['repos'], name, days, cut)
        data['repos'][name] = {'days': days}
        t = [sum(v[i] for v in days.values()) for i in range(4)]
        print(f"{name:24} 누적 {t[0]:4}  오늘 {days.get(today, [0])[0]:3}  claude {t[1]:4}  자동 {t[2]:3}  codex {t[3]:3}")
    case_merge(data['repos'], {n for n, d in zip(names, res) if d is not None})
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    s = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(OUT, 'w') as f: f.write(s + '\n')

if __name__ == '__main__':
    main()
