"""Combine reconstructed history and daily snapshots into docs/data/site.json."""
import datetime, hashlib, json, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = lambda *p: os.path.join(ROOT, *p)


def days(a, b):
    a, b = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
    return [(a + datetime.timedelta(i)).isoformat() for i in range((b - a).days + 1)]


def main():
    prof = json.load(open(D('data', 'profile.json')))
    daily = json.load(open(D('data', 'daily.json')))
    rec = json.load(open(D('data', 'reconstructed.json')))
    # Scholar sometimes re-keys a paper (e.g. after merging versions): move old ids onto the current id by title
    key = lambda t: re.sub(r'\W', '', (t or '').lower())
    known = {}
    for f in ('seen_titles.json', 'titles.json'):
        if os.path.exists(D('data', f)):
            known.update({i: t for i, t in json.load(open(D('data', f))).items() if i not in known})
    cur_by_title = {key(p['title']): p['id'] for p in prof['papers']}
    alias = {i: cur_by_title[key(t)] for i, t in known.items() if key(t) in cur_by_title and cur_by_title[key(t)] != i}
    rec = {alias.get(i, i): v for i, v in rec.items()}
    for d in daily:
        d['papers'] = {alias.get(i, i): v for i, v in d['papers'].items()}
    first, last = daily[0], daily[-1]
    start = min([d for ds in rec.values() for d in ds] + [first['date']])
    snap = {d['date']: d for d in daily}
    ids = [p['id'] for p in prof['papers']]
    for d in daily:
        ids += [i for i in d['papers'] if i not in ids]
    # per paper: reconstructed counts before the first snapshot, then the last known snapshot value
    per, cur = {i: [] for i in ids}, None
    for day in days(start, last['date']):
        if day in snap:
            cur = snap[day]
        for i in ids:
            v = cur['papers'].get(i, 0) if cur else sum(x <= day for x in rec.get(i, []))
            per[i].append(v)
    dl = days(start, last['date'])
    total = [sum(per[i][k] for i in ids) for k in range(len(dl))]
    k0 = dl.index(first['date'])
    total = [t if k < k0 else snap.get(dl[k], {}).get('total') for k, t in enumerate(total)]
    for k in range(len(total)):  # carry the last recorded total over days without a snapshot
        if total[k] is None:
            total[k] = total[k - 1]
    # citations gained in each calendar month (difference of month-end totals)
    months, prev = [], 0
    for k, day in enumerate(dl):
        if k == len(dl) - 1 or dl[k + 1][:7] != day[:7]:
            months.append([day[:7], total[k] - prev]); prev = total[k]
    def ago(n):
        k = max(0, len(dl) - 1 - n)
        return total[-1] - total[k]
    meta = {p['id']: p for p in prof['papers']}
    tp = D('data', 'titles.json')  # proper-case titles from OpenAlex (Scholar lower-cases some)
    for i, t in (json.load(open(tp)) if os.path.exists(tp) else {}).items():
        i = alias.get(i, i)
        if i in meta and re.sub(r'\W', '', t.lower()) == re.sub(r'\W', '', meta[i]['title'].lower()):
            meta[i]['title'] = t
    papers = []
    for i in ids:
        s = per[i]
        papers.append({**{k: meta.get(i, {}).get(k) for k in ('title', 'authors', 'venue', 'year')}, 'id': i,
                       'cites': s[-1], 'd7': s[-1] - s[max(0, len(s) - 8)], 'd30': s[-1] - s[max(0, len(s) - 31)],
                       'points': [[dl[k], v] for k, v in enumerate(s) if k == 0 or v != s[k - 1] or k == len(s) - 1]})
    papers.sort(key=lambda p: -p['cites'])
    site = {'name': prof['name'], 'user': 'gvamdKkAAAAJ', 'updated': last['date'], 'first_snapshot': first['date'], 'start': start,
            'total': last['total'], 'h': last['h'], 'i10': last['i10'], 'd7': ago(7), 'd30': ago(30), 'years': prof['years'],
            'months': months, 'partial_month': last['date'][8:] != '31' and last['date'][:7], 'series': [[dl[k], v] for k, v in enumerate(total)], 'papers': papers}
    json.dump(site, open(D('docs', 'data', 'site.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
    v = hashlib.sha1(open(D('docs', 'app.js'), 'rb').read() + open(D('docs', 'style.css'), 'rb').read()).hexdigest()[:10]
    s = open(D('docs', 'index.html')).read()
    s = re.sub(r'(app\.js|style\.css)(\?v=\w+)?"', lambda m: f'{m.group(1)}?v={v}"', s)
    open(D('docs', 'index.html'), 'w').write(s)
    print('days', len(dl), 'total', last['total'], '+7d', ago(7), '+30d', ago(30))


if __name__ == '__main__':
    main()
