#!/usr/bin/env python3
"""Daily sync of /classic/ from the home page list (the same list the Constellation uses). Standard library only, no network, no keys.
Fills: project count, LIVE count, the static project list, "LAST SYNC YYYY-MM-DD HH:MM UTC" and the footer "Last updated" in classic/index.html.
Leaves out repos that are only kept offline (empty archive) and never lists aegis or rabbit.
The date changes only when the synced data changed, so a run with nothing new makes no commit.
usage: sync_classic.py [--root DIR] [--now 'YYYY-MM-DD HH:MM']"""
import re, sys, json, html, time, argparse, os
ap = argparse.ArgumentParser(); ap.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); ap.add_argument('--now', default=None)
a = ap.parse_args(); root = os.path.abspath(a.root)
NEVER = {'aegis', 'rabbit'}
home = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
i = home.index('PAGES=[') + 6; d = 0
for k in range(i, len(home)):
    if home[k] == '[': d += 1
    elif home[k] == ']':
        d -= 1
        if d == 0: break
pages = json.loads(home[i:k + 1])
rows = [p for p in pages if p[0] not in NEVER and p[4] != 'offline']          # [id, name, sector, desc, status]
live = sum(1 for p in rows if p[4] == 'live'); total = len(rows)
path = os.path.join(root, 'classic', 'index.html'); s = open(path, encoding='utf-8').read(); orig = s
def sub1(pat, rep, text, flags=0):
    new, n = re.subn(pat, lambda m: rep(m) if callable(rep) else rep, text, count=1, flags=flags)
    if n != 1: raise SystemExit('marker not found: ' + pat)
    return new
def render(stamp):
    t = s
    t = sub1(r'(id="s-repos"[^>]*>)[^<]*(<)', lambda m: m.group(1) + str(total) + m.group(2), t)
    t = sub1(r'(id="s-live"[^>]*>)[^<]*(<)', lambda m: m.group(1) + str(live) + m.group(2), t)
    t = sub1(r'<div class="stat-n"( data-static="1")? id="s-sync"[^>]*>[^<]*<', lambda m: '<div class="stat-n" id="s-sync" data-static="1">%s UTC<' % stamp, t)
    items = ''.join('<a href="https://avidaa1.github.io/%s/">%s</a>' % (html.escape(p[0], True), html.escape(p[1])) for p in rows)
    block = '<!--classic-sync:list--><details class="sync-list" id="sync-list"><summary>ALL PROJECTS (%d) &middot; synced %s UTC</summary><div class="sync-items">%s</div></details><!--/classic-sync:list-->' % (total, stamp, items)
    t = sub1(r'<!--classic-sync:list-->.*?<!--/classic-sync:list-->', block, t, re.S)
    t = sub1(r'<!--classic-sync:foot-->.*?<!--/classic-sync:foot-->', '<!--classic-sync:foot--><footer id="classic-foot">Last updated %s UTC</footer><!--/classic-sync:foot-->' % stamp, t, re.S)
    t = re.sub(r'\b\d+ live projects', '%d live projects' % total, t)
    return t
m = re.search(r'id="s-sync" data-static="1">(\d{4}-\d\d-\d\d \d\d:\d\d) UTC<', s)
old = m.group(1) if m else '0000-00-00 00:00'
if render(old) == s: print('unchanged: %d projects, %d live, stamp %s' % (total, live, old)); sys.exit(0)
stamp = a.now or time.strftime('%Y-%m-%d %H:%M', time.gmtime())
out = render(stamp); open(path, 'w', encoding='utf-8').write(out)
rb = re.search(r'const REPOS=\[(.*?)\n\];', s, re.S); names = set(re.findall(r"\{name:'([^']+)'", rb.group(1) if rb else '')); listed = {p[0] for p in rows}
print('synced: %d projects, %d live, LAST SYNC %s UTC' % (total, live, stamp))
print('cards without a page entry:', sorted(names - listed)); print('pages without a card:', sorted(listed - names))
