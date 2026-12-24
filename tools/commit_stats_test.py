#!/usr/bin/env python3
"""커밋 세기(tools/commit_stats.py) 시험: 세는 규칙·얕은 받기·못 받는 저장소·GitHub가 답하지 않을 때 지난 수를 잃지 않는지.
언제 썼나: 2026-12-22 사용자 "지금 시험에서 빠진 곳을 찾아 채워 줘 … 중간에 끊김, 구글이나 외부 사이트가 응답하지 않을 때". commit_stats.py를 고친 뒤 돌림.
쓰는 법: python3 tools/commit_stats_test.py [이름 일부]    통과 기준: 끝 줄 '모두 통과', 종료 코드 0 (약 4초)
가짜 저장소(임시 폴더의 git)와 가짜 gh만 씀 — 실제 GitHub·data.json은 건드리지 않음. 시각은 NOW로 고정.
"""
import json, os, re, shutil, subprocess, sys, tempfile, datetime as dt
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
NOW = '2026-12-22 21:30'
ME, CL, BOT = ('seilsci', 'me@x'), ('Claude', 'noreply@anthropic.com'), ('github-actions[bot]', '1+github-actions[bot]@users.noreply.github.com')
REAL_GIT = shutil.which('git')
# 시각을 고정하고 commit_stats.py를 돌림
RUN = '''import datetime as d, os, runpy, sys
N = d.datetime.fromisoformat(os.environ['T_NOW'] + ':00+09:00')
# 지금 시각을 T_NOW로 고정한 datetime
class D(d.datetime):
    @classmethod
    def now(c, tz=None): return N.astimezone(tz)
d.datetime = D
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')'''
# 가짜 gh: gh.json에 적힌 답(없으면 404), 부른 주소는 gh.log에
GH = '''#!/usr/bin/env python3
import json, os, sys
d = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); p = sys.argv[2]
open(d + '/gh.log', 'a').write(p + '\\n'); a = json.load(open(d + '/gh.json')).get(p)
if a is None: sys.exit(1)
print(a if isinstance(a, str) else json.dumps(a))'''
# 가짜 git: T_CUT에 적힌 저장소의 log만 반쯤 내고 실패(128), 나머지는 진짜 git
GIT = '''#!/bin/bash
if [ -n "$T_CUT" ] && [[ " $* " == *"/$T_CUT "* && " $* " == *" log "* ]]; then "%s" "$@" | head -c 300; exit 128; fi
exec "%s" "$@"''' % (REAL_GIT, REAL_GIT)


class World:
    """임시 폴더 하나: github.com/seilsci/<이름>(원격) · work/<이름>(받은 것) · bin(가짜 gh·git)"""
    def __init__(s):
        s.d = tempfile.mkdtemp(prefix='cstest'); s.work = s.d + '/work'; s.env = dict(os.environ, PATH=s.d + '/bin:' + os.environ['PATH'], T_NOW=NOW, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0')
        os.makedirs(s.work); os.makedirs(s.d + '/bin'); s.gh({})
        for n, t in (('gh', GH), ('git', GIT)):
            with open(f'{s.d}/bin/{n}', 'w') as f: f.write(t)
            os.chmod(f'{s.d}/bin/{n}', 0o755)
        s.repo('seilsci.github.io', [('2026-12-01 00:00', 'commit-stats: 처음', BOT)])
        os.makedirs(s.work + '/seilsci.github.io/tools'); shutil.copy(HERE + '/commit_stats.py', s.work + '/seilsci.github.io/tools/'); s.out = s.work + '/seilsci.github.io/data.json'

    def git(s, *a, **k): return subprocess.run([REAL_GIT, *a], capture_output=True, env=s.env, check=True, **k).stdout

    def repo(s, name, commits, depth=0, owner='seilsci', clone=None):
        """commits = [(KST 시각, 제목, 작성자, {co, cn, files, merge, raw})] 를 원격에 만들고 받음"""
        r = f'{s.d}/github.com/{owner}/{name}'
        if not os.path.exists(r): s.git('init', '-q', '--bare', '-b', 'main', r)
        out, had = [], s.git('-C', r, 'for-each-ref', 'refs/heads/main').strip()
        for i, (t, subj, who, *o) in enumerate(commits):
            o = o[0] if o else {}; ts = int(dt.datetime.fromisoformat(t + ':00+09:00').timestamp()); cn = o.get('cn', who[0]); msg = o.get('raw') or (subj + ('\n\nCo-Authored-By: ' + o['co'] if o.get('co') else '')).encode()
            out.append(f'commit refs/heads/main\nmark :{i + 1}\nauthor {who[0]} <{who[1]}> {ts} +0900\ncommitter {cn} <{who[1]}> {ts} +0900\ndata {len(msg)}\n'.encode() + msg + b'\n')
            if i == 0 and had: out.append(b'from refs/heads/main^0\n')
            if o.get('merge'): out.append(f'merge :{o["merge"]}\n'.encode())
            for f in o.get('files', [f'f{i}.txt']): body = f'{t}{i}'.encode(); out.append(f'M 100644 inline {f}\ndata {len(body)}\n'.encode() + body + b'\n')
        if out: s.git('-C', r, 'fast-import', '--quiet', input=b''.join(out))
        w = f'{s.work}/{clone or name}'
        if not os.path.exists(w): s.git('clone', '-q', *(['--depth', str(depth)] if depth else []), 'file://' + r, w)

    def gh(s, a):
        with open(s.d + '/gh.json', 'w') as f: json.dump(a, f)
        open(s.d + '/gh.log', 'w').close()

    def asked(s): return open(s.d + '/gh.log').read().split('\n')[:-1]

    def old(s, d):
        with open(s.out, 'w') as f: f.write(d if isinstance(d, str) else json.dumps(d))

    def run(s, *a, now=NOW, cut='', ok=True):
        p = subprocess.run([sys.executable, '-c', RUN, s.work + '/seilsci.github.io/tools/commit_stats.py', *a], capture_output=True, text=True, env=dict(s.env, T_NOW=now, T_CUT=cut))
        if ok and p.returncode: raise AssertionError('멈춤: ' + p.stderr.strip().split('\n')[-1])
        s.code, s.said = p.returncode, p.stdout + p.stderr
        return json.load(open(s.out)) if ok else None


def eq(got, want, what=''):
    if got != want: raise AssertionError(f'{what}: {json.dumps(got, ensure_ascii=False)[:300]} (이어야 할 값 {json.dumps(want, ensure_ascii=False)[:300]})')
def days(d, n): return d['repos'].get(n, {}).get('days')
def c(t, s='고침', who=CL, **o): return (t, s, who, o)   # 커밋 하나


def t_kinds(w):
    """세는 규칙: 시킨 일만 셈, 자동·봇·PC 프로그램·합치기는 뺌"""
    w.repo('stock-score', [
        c('2026-11-17 10:00', 'PC에서 직접', ME), c('2026-11-18 10:00', '화면 저장', ME), c('2026-11-19 11:00', '손으로 고침', ME, cn='GitHub'), c('2026-11-20 10:00', '판 올림', ('dependabot[bot]', 'x@y'), cn='GitHub'), c('2026-11-20 10:01', '갱신', ('GitHub-Actions', 'x@y'), cn='GitHub'),
        c('2026-12-01 09:00'), c('2026-12-01 09:01', '같이', ME, co='Claude Opus <noreply@anthropic.com>'), c('2026-12-01 09:02', '결과 올림(자동)'), c('2026-12-01 09:03', '시험 결과 (자동, PC)', ME), c('2026-12-01 09:04', '(자동) 표시를 고침'),
        c('2026-12-01 09:05', '데이터 갱신', BOT), c('2026-12-01 09:06', 'commit-stats: 커밋 기록 갱신(자동)'), c('2026-12-01 09:07', '합침', ME, merge=2, cn='GitHub'), c('2026-12-02 23:59'), c('2026-12-03 00:00')])
    eq(days(w.run(), 'stock-score'), {'2026-11-17': [1, 0, 0, 0], '2026-11-18': [1, 0, 1, 0], '2026-11-19': [1, 0, 0, 0], '2026-11-20': [2, 0, 2, 0], '2026-12-01': [6, 3, 3, 0], '2026-12-02': [1, 1, 0, 0], '2026-12-03': [1, 1, 0, 0]}, '하루 칸 [전체,claude,자동,codex]')
    eq(re.search(r'stock-score .*', w.said)[0].split(), 'stock-score 누적 13 오늘 0 claude 5 자동 6 codex 0 사람 2 → 화면 7'.split(), '출력 줄')

def t_codex(w):
    """옛 Codex 커밋은 넷째 칸, 그 날짜 뒤는 아님"""
    w.repo('seilsci-homepage', [c('2026-05-31 23:59', '문구', ME), c('2026-05-31 10:00'), c('2026-06-01 00:00', '문구', ME)])
    eq(days(w.run(), 'seilsci-homepage'), {'2026-05-31': [2, 1, 0, 1], '2026-06-01': [1, 0, 0, 0]})

def t_split(w):
    """옮겨 간 일(항공권)은 그 칸으로: 코드 파일 절반 이상, notes만 바뀐 것은 notes로 판단"""
    w.repo('household-ledger', [c('2026-12-10 10:00', files=['apps-flight/a.gs', 'notes/1.md']), c('2026-12-10 10:01', files=['x.js', 'y.js', 'flight.html']), c('2026-12-10 10:02', files=['Flight.gs', 'b.js']), c('2026-12-11 10:00', files=['notes/flight.md']), c('2026-12-11 10:02', files=['flight-설명.md', 'README.md', 'x.md', 'flight.js']), c('2026-12-11 10:01', files=['가계.js'])])
    w.repo('seilsci.github.io', [c('2026-12-12 10:00', files=['flight/index.html']), c('2026-12-12 10:01', files=['x/flight.html'])]); d = w.run()
    eq([days(d, 'household-ledger'), days(d, 'household-ledger/flight-tracker')], [{'2026-12-10': [1, 1, 0, 0], '2026-12-11': [1, 1, 0, 0]}, {'2026-12-10': [2, 2, 0, 0], '2026-12-11': [2, 2, 0, 0]}], '가계')
    eq([days(d, 'seilsci.github.io'), days(d, 'seilsci.github.io/flight-tracker')], [{'2026-12-12': [1, 1, 0, 0]}] * 2, '사이트')

def t_repos(w):
    """새 저장소는 저절로 붙고, 다른 사람 저장소·git이 아닌 폴더는 안 셈, 여기 없는 저장소는 지난 수 그대로"""
    w.old({'repos': {'gone': {'days': {'2026-01-01': [3, 0, 0, 0]}}}}); w.repo('new-one', [c('2026-12-22 10:00')]); w.repo('other', [c('2026-12-22 10:00')], owner='someone'); os.makedirs(w.work + '/plain'); d = w.run()
    eq(sorted(d['repos']), ['gone', 'new-one', 'seilsci.github.io', 'seilsci.github.io/flight-tracker'], '저장소'); eq([days(d, 'gone'), days(d, 'new-one'), d['updated']], [{'2026-01-01': [3, 0, 0, 0]}, {'2026-12-22': [1, 1, 0, 0]}, NOW])

def t_case(w):
    """대소문자만 다른 이름은 한 칸(GitHub 이름), 값은 이번에 센 쪽"""
    w.old({'repos': {'Galaxy25-update': {'days': {'2026-12-01': [9, 9, 0, 0]}}}}); w.repo('galaxy25-update', [c('2026-12-22 10:00')]); d = w.run()
    eq([k for k in d['repos'] if k.lower() == 'galaxy25-update'], ['Galaxy25-update']); eq(days(d, 'Galaxy25-update'), {'2026-12-22': [1, 1, 0, 0]})

OLD = {'2026-12-10': [5, 5, 0, 0], '2026-12-15': [4, 4, 0, 0], '2026-12-20': [7, 6, 1, 0], '2026-12-22': [1, 1, 0, 0]}
def t_shallow(w):
    """얕게 받은 저장소: 보이는 날만 새로, 옛 날·잘린 날은 지난 수 그대로"""
    w.old({'repos': {'stock-score': {'days': OLD}}}); w.repo('stock-score', [c(f'2026-12-20 10:0{i}') for i in range(7)] + [c('2026-12-22 10:00'), c('2026-12-22 11:00')], depth=8)
    eq(days(w.run(), 'stock-score'), {**OLD, '2026-12-22': [2, 2, 0, 0]})

def t_shallow_auto(w):
    """얕게 받은 것이 모두 자동 커밋(commit-stats)이어도 누적이 지워지지 않음"""
    w.old({'repos': {'seilsci.github.io': {'days': OLD}, 'seilsci.github.io/flight-tracker': {'days': {'2026-12-12': [2, 2, 0, 0]}}}}); shutil.rmtree(w.work + '/seilsci.github.io/.git')
    w.repo('seilsci.github.io', [c('2026-12-20 10:00')] + [c(f'2026-12-22 1{i}:00', 'commit-stats: 커밋 기록 갱신(자동, Actions)', BOT) for i in range(5)], depth=3, clone='tmp'); shutil.move(w.work + '/tmp/.git', w.work + '/seilsci.github.io/.git'); shutil.rmtree(w.work + '/tmp'); d = w.run()
    eq([days(d, 'seilsci.github.io'), days(d, 'seilsci.github.io/flight-tracker')], [OLD, {'2026-12-12': [2, 2, 0, 0]}])

def t_shallow_older(w):
    """얕게 받은 것에 옛 날짜 커밋(옮겨 담은 것)이 섞여도 사이 날들이 지워지지 않음"""
    w.old({'repos': {'stock-score': {'days': OLD}}}); w.repo('stock-score', [c('2026-12-15 09:00'), c('2026-12-20 10:00'), c('2026-12-09 10:00', '옮겨 담음'), c('2026-12-22 10:00'), c('2026-12-22 10:01')], depth=3)
    eq(days(w.run(), 'stock-score'), {'2026-12-09': [1, 1, 0, 0], **OLD, '2026-12-22': [2, 2, 0, 0]})

def t_unreachable(w):
    """받을 수 없는 저장소(끊김·지움)는 지난 수 그대로, 처음 보는 것은 안 넣음"""
    w.old({'repos': {'stock-score': {'days': OLD}}}); w.repo('stock-score', [c('2026-12-22 10:00')]); w.repo('fresh', [c('2026-12-22 10:00')])
    for n in ('stock-score', 'fresh'): shutil.rmtree(f'{w.d}/github.com/seilsci/{n}')
    d = w.run(); eq([days(d, 'stock-score'), days(d, 'fresh')], [OLD, None]); eq(w.said.count('건너뜀'), 2, '건너뜀 줄')
    eq(days(w.run('--no-fetch'), 'fresh'), {'2026-12-22': [1, 1, 0, 0]}, '--no-fetch면 받아 둔 것으로')

def t_cut(w):
    """기록을 읽다가 끊기면 반쯤 센 수를 쓰지 않고 지난 수 그대로"""
    w.old({'repos': {'stock-score': {'days': OLD}}}); w.repo('stock-score', [c(f'2026-12-2{i % 3} 10:{i:02}') for i in range(30)]); eq(days(w.run(cut='stock-score'), 'stock-score'), OLD); eq('건너뜀' in w.said, True, '알림')

def t_bytes(w):
    """커밋 글이 한글 옛 인코딩(CP949)이어도 멈추지 않음"""
    w.repo('seil-bizautomation-vba', [c('2026-12-20 10:00', raw='매크로 고침\n\nCo-Authored-By: Claude <noreply@anthropic.com>'.encode('cp949')), c('2026-12-21 10:00')]); eq(days(w.run(), 'seil-bizautomation-vba'), {'2026-12-20': [1, 1, 0, 0], '2026-12-21': [1, 1, 0, 0]})

def t_file(w):
    """지난 자료: 없으면 새로 만들고, 훅(--out)에서 못 읽는 것이면 덮어쓰지 않고 멈춤"""
    w.repo('stock-score', [c('2026-12-22 10:00')]); d = w.run(); eq([days(d, 'stock-score'), open(w.out).read().count('\n')], [{'2026-12-22': [1, 1, 0, 0]}, 1])
    for t in ('', '{"repos":{"stock-sc', '<html>', 'null', '[]', '{"repos":[]}'):
        p = w.d + '/x.json'
        with open(p, 'w') as f: f.write(t)
        w.run('--out', p, ok=False); eq([w.code != 0, open(p).read()], [True, t], '깨진 자료 ' + t[:12])
    p = w.d + '/y.json'; json.dump({'repos': {'z': {'days': {'2026-01-01': [1, 0, 0, 0]}}}}, open(p, 'w')); w.run('--out', p); eq(sorted(json.load(open(p))['repos']), ['seilsci.github.io', 'seilsci.github.io/flight-tracker', 'stock-score', 'z'], '--out')


R = 'repos/seilsci/household-ledger'
def runs(*ids, extra=(), n=None): return {'total_count': n or len(ids), 'workflow_runs': [dict({'id': i, 'status': 'completed', 'run_attempt': 1}, **dict(extra).get(i, {})) for i in ids]}
def job(a, b, runner='GitHub Actions 1'): return {'runner_name': runner, 'started_at': a, 'completed_at': b}
LIST = R + '/actions/runs?per_page=100&page=1&created=>=2026-12-01'
BILL = 'users/seilsci/settings/billing/usage?year=2026&month=12'
# 시험용 가짜 GitHub 답 한 벌(바꿀 것만 더함)
def api(**more):
    return {'repos/seilsci/seilsci.github.io': {'private': False}, R: {'private': True}, LIST: runs(1, 2, 3, extra={2: {'run_attempt': 2}, 3: {'status': 'in_progress'}}.items()),
            R + '/actions/runs/1/attempts/1/jobs': {'jobs': [job('2026-12-21T14:59:00Z', '2026-12-21T15:00:01Z'), job('2026-12-21T15:10:00Z', '2026-12-21T15:10:05Z'), job(None, None, ''), job('2026-12-21T15:10:00Z', '2026-12-21T15:19:00Z', None)]},
            R + '/actions/runs/2/attempts/1/jobs': {'jobs': []}, R + '/actions/runs/2/attempts/2/jobs': {'jobs': [job('2026-12-22T01:00:00Z', '2026-12-22T01:05:00Z')]}, **more}

def t_minutes(w):
    """Actions 분: 작업마다 분 올림(러너를 못 받은 것 빼고), 다시 돌린 것도 셈, 끝난 실행은 다시 안 물음, 공개 저장소 빼고"""
    w.repo('household-ledger', [c('2026-12-22 10:00')]); w.gh(api()); a = w.run()['actions']
    eq([a['month'], a['repos'], a['days'], a['runs'], 'billed' in a], ['2026-12', {'household-ledger': 8}, {'2026-12-21': 3, '2026-12-22': 5}, {'household-ledger': {'1.1': ['2026-12-21', 3], '2.1': ['', 0], '2.2': ['2026-12-22', 5]}}, False])
    w.gh(api(**{LIST: runs(1, 4), R + '/actions/runs/4/attempts/1/jobs': {'jobs': [job('2026-12-22T02:00:00Z', '2026-12-22T02:00:00Z')]}})); a = w.run()['actions']; eq([a['repos'], [p for p in w.asked() if 'jobs' in p]], [{'household-ledger': 9}, [R + '/actions/runs/4/attempts/1/jobs']], '두 번째')
    P2 = LIST.replace('page=1&', 'page=2&'); many = {LIST: runs(*range(100, 200), n=101), P2: runs(200, n=101), **{f'{R}/actions/runs/{i}/attempts/1/jobs': {'jobs': [job('2026-12-22T02:00:00Z', '2026-12-22T02:01:00Z')]} for i in range(100, 201)}}
    w.gh(api(**many)); eq(w.run()['actions']['repos'], {'household-ledger': 9 + 101}, '100개가 넘으면 다음 쪽까지')
    w.gh(api(**many)); eq([w.run()['actions']['repos'], sorted(p for p in w.asked() if 'jobs' in p or 'page=' in p)], [{'household-ledger': 110}, [LIST, P2]], '세 번째엔 새 것이 없어 목록만')

def t_minutes_fail(w):
    """Actions 분: 못 읽으면(권한·끊김·오류 쪽) 이번 달 지난 값 그대로, 달이 바뀌었으면 뺌"""
    w.repo('household-ledger', [c('2026-12-22 10:00')]); w.gh(api(**{BILL: {'usageItems': []}})); good = w.run()['actions']; good.pop('billed')
    for what, a in (('권한 없음', {}), ('오류 쪽', {R: '<html>'}), ('목록 오류', {**api(), LIST: '<html>'}), ('작업 목록이 끊김', {**api(), LIST: runs(1, 9)}), ('다음 쪽이 끊김', {**api(), LIST: runs(*range(100, 200), n=101)}), ('모양이 다름', {**api(), LIST: {'message': 'x'}}), ('실행에 번호 없음', {**api(), LIST: {'total_count': 1, 'workflow_runs': [{'status': 'completed'}]}}), ('시각이 이상함', {**api(), LIST: runs(9), R + '/actions/runs/9/attempts/1/jobs': {'jobs': [job('어제', '오늘')]}}), ('저장소 답이 이상함', {**api(), R: []})):
        w.gh(a); eq(w.run()['actions'], good, what)
    w.gh({}); eq('actions' in w.run(now='2027-01-01 09:00'), False, '새 달(UTC)에 못 읽음'); w.gh(api()); w.run(); w.gh({}); eq(w.run(now='2027-01-01 08:59')['actions']['month'], '2026-12', 'UTC로 아직 12월')
    os.remove(w.d + '/bin/gh'); w.env['PATH'] = w.d + '/bin:' + ':'.join(p for p in w.env['PATH'].split(':')[1:] if not os.path.exists(p + '/gh')); eq(w.run(now='2027-01-01 08:59')['actions']['repos'], {'household-ledger': 8}, 'gh가 없음')

def t_billed(w):
    """청구 자료: 분은 비공개 저장소만, 돈은 전부. 못 읽거나 이상하면 센 값만"""
    it = lambda n, q, m, u='Minutes', p='actions': {'product': p, 'unitType': u, 'quantity': q, 'netAmount': m, 'repositoryName': n}
    w.repo('household-ledger', [c('2026-12-22 10:00')]); w.gh(api(**{BILL: {'usageItems': [it('seilsci/Household-Ledger', 7.4, .1), it('household-ledger', 1.2, .024), it('stock-score', 100, 0), it('household-ledger', 5, .2, 'GigabyteHours'), it('household-ledger', 50, 9, p='copilot')]}}))
    eq(w.run()['actions']['billed'], {'min': 9, 'usd': .32}); w.gh(api(**{BILL: '<html>'})); eq('billed' in w.run()['actions'], False, '오류 쪽')


# 시험을 동시에 돌리고 끝 줄에 결과
def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ''; tests = [f for n, f in globals().items() if n.startswith('t_') and only in (f.__doc__ or '')]
    def one(f):
        w = World()
        try: f(w); return None
        except Exception as e: return f'{type(e).__name__ + ": " if not isinstance(e, AssertionError) else ""}{e}'[:700]
        finally: shutil.rmtree(w.d, ignore_errors=True)
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(one, tests))
    for f, r in zip(tests, res): print(('✔ ' if r is None else '✖ ') + f.__doc__ + ('' if r is None else ' — ' + r))
    bad = sum(r is not None for r in res); print(f'실패 {bad}개' if bad else '모두 통과'); return 1 if bad or not tests else 0

if __name__ == '__main__': sys.exit(main())
