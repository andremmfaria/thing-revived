#!/usr/bin/env python3
"""Mechanical checks for docs/project (project-docs-workflow lint rules).

Reads only docs/project/ and never inspects the application's reference docs,
research notes or archive. Run from any directory:

    python3 .github/scripts/docs_lint.py
    python3 ../.github/scripts/docs_lint.py   # from a crate directory in CI

Exit status 1 when any finding is printed.
"""
import datetime
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DP = ROOT / 'docs' / 'project'

PROOF_WINDOW_DAYS = 90
MAX_TODO_LINES = 150
MAX_NOW = 5
HANDOVER_RE = re.compile(r'^\d{4}-\d{2}-\d{2}-\d{4}(-[ab])?\.md$')
TASK_ID = r'P-\d{3}-T\d+[a-z]?'
ID_RE = re.compile(r'\b(' + TASK_ID + r'|I-\d{3}|Q-\d{3})\b')
HEX40 = re.compile(r'\b[0-9a-f]{40}\b')
DASH_RE = re.compile('[\u2013\u2014]')
FALLBACK_HANDOVER_HEADINGS = [
    'State at a glance', 'Done', 'Not done, and why', 'Findings',
    'Decisions taken', 'Changes to todo.md and ledger.md', 'Next steps',
    'Corrections',
]

findings = []


def fail(path, msg, line=None):
    rel = path.relative_to(ROOT) if isinstance(path, Path) else path
    loc = f'{rel}:{line}' if line else f'{rel}'
    findings.append(f'{loc}: {msg}')


def read(path):
    return path.read_text(encoding='utf-8').split('\n')


def sections(lines):
    """Map `## Heading` to the list of (lineno, text) under it."""
    out, cur = {}, None
    for n, l in enumerate(lines, 1):
        if l.startswith('## '):
            cur = l[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append((n, l))
    return out


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True)


# ---- task definitions (rule 2)
def task_definitions():
    defs = {}
    for plan in sorted((DP / 'plans').glob('P-*')):
        for name in ('implementation.md', 'remaining-tasks.md'):
            f = plan / name
            if not f.exists():
                continue
            for n, l in enumerate(read(f), 1):
                m = re.match(r'^\|\s*(' + TASK_ID + r')\s*\|', l)
                if m:
                    tid = m.group(1)
                    if tid in defs:
                        fail(f, f'task {tid} already defined in {defs[tid]}', n)
                    else:
                        defs[tid] = f'{f.relative_to(ROOT)}:{n}'
    return defs


def check_todo(defs):
    todo = DP / 'todo.md'
    if not todo.exists():
        fail(todo, 'missing')
        return set()
    lines = read(todo)
    if lines and lines[-1] == '':
        lines = lines[:-1]
    if len(lines) > MAX_TODO_LINES:  # rule 1
        fail(todo, f'{len(lines)} lines, cap is {MAX_TODO_LINES}')
    for n, l in enumerate(lines, 1):
        if re.search(r'\[[xX]\]', l):
            fail(todo, 'ticked box, done items do not belong in todo.md', n)
        if HEX40.search(l):
            fail(todo, 'commit sha in todo.md', n)
        if 'SUPERSEDED' in l or 'STALE' in l:
            fail(todo, 'SUPERSEDED or STALE wording', n)
    secs = sections(lines)

    def heads(prefix):
        return [k for k in secs if k.startswith(prefix)]

    for h in ('Now', 'Next', 'Waiting on owner', 'Parked'):
        if not heads(h):
            fail(todo, f'missing section "{h}"')
    q_open = set()
    for h in heads('Waiting on owner'):
        for n, l in secs[h]:
            m = re.match(r'^- (Q-\d{3})\b', l)
            if m:
                q_open.add(m.group(1))
                if 'Default' not in l and 'default' not in l:
                    fail(todo, f'{m.group(1)} has no stated default', n)
    q_seen = set()
    for h, items in secs.items():
        for n, l in items:
            if not l.startswith('- '):
                continue
            ids = ID_RE.findall(l)  # rule 2: first ID is the item ID
            if not ids:
                fail(todo, 'item without an ID', n)
                continue
            first = ids[0]
            if first.startswith('Q-'):
                if h != 'Waiting on owner':
                    fail(todo, f'{first} must be an open question under Waiting on owner', n)
                if first in q_seen:
                    fail(todo, f'{first} listed twice', n)
                q_seen.add(first)
            elif first.startswith('I-'):
                if not list((DP / 'incidents').glob(f'{first}-*.md')):
                    fail(todo, f'{first} has no file in incidents/', n)
            elif first not in defs:
                fail(todo, f'{first} is not defined in any implementation.md or remaining-tasks.md', n)
    for h in heads('Now'):  # rule 3
        c = sum(1 for _, l in secs[h] if l.startswith('- '))
        if c > MAX_NOW:
            fail(todo, f'Now has {c} items, max is {MAX_NOW}')
    for h in heads('Parked'):  # rule 4
        for n, l in secs[h]:
            if l.startswith('- ') and 'Revive when:' not in l:
                fail(todo, 'Parked item without "Revive when:"', n)
    return q_seen


def handover_headings():
    t = DP / 'templates' / 'handover.md'
    if t.exists():
        h = [l[3:].strip() for l in read(t) if l.startswith('## ')]
        if h:
            return h
    return FALLBACK_HANDOVER_HEADINGS


def check_handovers():
    hdir = DP / 'handovers'
    if not hdir.exists():
        fail(hdir, 'missing')
        return
    index = hdir / 'INDEX.md'
    index_text = index.read_text(encoding='utf-8') if index.exists() else ''
    if not index.exists():
        fail(index, 'missing')
    need = handover_headings()
    for f in sorted(hdir.glob('*.md')):
        if f.name == 'INDEX.md':
            continue
        if not HANDOVER_RE.match(f.name):  # rule 5
            fail(f, 'file name does not match YYYY-MM-DD-HHMM.md')
            continue
        have = {l[3:].strip() for l in read(f) if l.startswith('## ')}
        for h in need:
            if h not in have:
                fail(f, f'missing heading "{h}"')
        if f.stem not in index_text:
            fail(f, 'no line in handovers/INDEX.md')
        rel = str(f.relative_to(ROOT))  # rule 6: skip files not yet in HEAD
        if git('cat-file', '-e', f'HEAD:{rel}').returncode != 0:
            continue
        if git('diff', '--quiet', 'HEAD', '--', rel).returncode != 0:
            fail(f, 'modified after the commit that created it (compare with HEAD)')
            continue
        added = git('log', '--diff-filter=A', '--format=%H', '--', rel).stdout.split()
        if added and git('diff', '--quiet', added[-1], 'HEAD', '--', rel).returncode != 0:
            fail(f, 'modified after the commit that created it')


def check_plans():
    for plan_dir in sorted((DP / 'plans').glob('P-*')):
        plan = plan_dir / 'plan.md'
        if not plan.exists():
            fail(plan, 'missing')
            continue
        lines = read(plan)
        secs = sections(lines)
        if 'Monitoring' not in secs:  # rule 7
            fail(plan, 'no Monitoring section')
        status = next((l for l in lines if l.startswith('Status:')), '')
        if status.strip().lower() == 'status: done' and 'Acceptance' in secs:
            for n, l in secs['Acceptance']:
                if re.match(r'^- \[ \]', l):
                    fail(plan, 'plan is done but an Acceptance line is not ticked', n)


def check_ledger():
    f = DP / 'ledger.md'
    if not f.exists():
        fail(f, 'missing')
        return
    today = datetime.date.today()
    for n, l in enumerate(read(f), 1):  # rule 8
        if not l.startswith('|') or l.startswith('| Feature') or l.startswith('|---'):
            continue
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if len(c) < 7:
            fail(f, 'row does not have 7 columns', n)
            continue
        if c[1] == 'proven live':
            m = re.match(r'^(\d{4}-\d{2}-\d{2})$', c[2])
            if not m:
                fail(f, 'proven live row without a plain YYYY-MM-DD Last proven date', n)
                continue
            if not c[3] or c[3].lower() == 'none':
                fail(f, 'proven live row without evidence', n)
            age = (today - datetime.date.fromisoformat(m.group(1))).days
            if age > PROOF_WINDOW_DAYS:
                fail(f, f'proven live row is {age} days old, window is {PROOF_WINDOW_DAYS}: drop it to built unproven', n)


def check_ids():
    def seq(kind, nums, where):  # rule 9
        if len(nums) != len(set(nums)):
            fail(where, f'duplicate {kind} IDs')
        expect = list(range(1, len(nums) + 1))
        if sorted(set(nums)) != expect[:len(set(nums))]:
            fail(where, f'{kind} IDs are not sequential from 001: {sorted(nums)}')

    seq('R', [int(m.group(1)) for p in (DP / 'research').glob('R-*.md') if (m := re.match(r'R-(\d+)-', p.name))], DP / 'research')
    seq('P', [int(m.group(1)) for p in (DP / 'plans').glob('P-*') if (m := re.match(r'P-(\d+)-', p.name))], DP / 'plans')
    inc = DP / 'incidents'
    if inc.exists():
        seq('I', [int(m.group(1)) for p in inc.glob('I-*.md') if (m := re.match(r'I-(\d+)-', p.name))], inc)
    dec = DP / 'decisions.md'
    if dec.exists():
        seq('D', [int(m.group(1)) for l in read(dec) if (m := re.match(r'^## D-(\d+)\b', l))], dec)


def prose_files():
    files = [DP / 'todo.md', DP / 'ledger.md', DP / 'decisions.md']
    files += sorted((DP / 'handovers').glob('*.md'))
    files += sorted((DP / 'incidents').glob('*.md')) if (DP / 'incidents').exists() else []
    files += sorted((DP / 'templates').glob('*.md')) if (DP / 'templates').exists() else []
    for plan_dir in sorted((DP / 'plans').glob('P-*')):
        files.append(plan_dir / 'plan.md')
        files.append(plan_dir / 'remaining-tasks.md')
        impl = plan_dir / 'implementation.md'
        if impl.exists() and not (plan_dir / 'remaining-tasks.md').exists():
            files.append(impl)  # a legacy implementation.md stays untouched
    return [f for f in files if f.exists()]


def check_prose():
    for f in prose_files():  # rule 10
        lines = read(f)
        in_fence = False
        for n, l in enumerate(lines, 1):
            if DASH_RE.search(l):
                fail(f, 'em or en dash', n)
            if l.strip().startswith('```'):
                in_fence = not in_fence
                continue
            if in_fence or n == 1:
                continue
            prev = lines[n - 2]
            s, p = l.strip(), prev.strip()
            if (s and s[0].islower() and p and len(p) < 60
                    and not re.match(r'^([-*]|\d+\.)\s', s)
                    and not p.startswith(('#', '|', '```'))
                    and not s.startswith('|')):
                fail(f, 'hard wrapped paragraph (short line followed by a lowercase continuation)', n)


def main():
    if not DP.exists():
        print(f'{DP} not found', file=sys.stderr)
        return 2
    defs = task_definitions()
    check_todo(defs)
    check_handovers()
    check_plans()
    check_ledger()
    check_ids()
    check_prose()
    if findings:
        print('\n'.join(findings))
        print(f'docs lint: {len(findings)} finding(s)')
        return 1
    print('docs lint: ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
