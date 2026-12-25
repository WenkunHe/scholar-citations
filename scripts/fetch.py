"""Fetch the Google Scholar profile and record today's citation counts in data/daily.json."""
import datetime, html, json, os, re, sys, time, urllib.request

USER = 'gvamdKkAAAAJ'
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')


def text(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def fetch():
    papers, start, s0 = [], 0, None
    while True:
        s = get(f'https://scholar.google.com/citations?user={USER}&hl=en&cstart={start}&pagesize=100')
        if 'gsc_prf_in' not in s:
            raise RuntimeError('profile page not served (blocked or changed)')
        s0 = s0 or s
        rows = re.findall(r'<tr class="gsc_a_tr">(.*?)</tr>', s, re.S)
        for r in rows:
            pid = re.search(r'citation_for_view=[\w-]+:([\w-]+)', r).group(1)
            grays = re.findall(r'<div class="gs_gray">(.*?)</div>', r, re.S)
            c = re.search(r'class="gsc_a_ac gs_ibl"[^>]*>(\d*)<', r)
            y = re.search(r'gsc_a_h gsc_a_hc gs_ibl">(\d*)<', r)
            papers.append({'id': pid, 'title': text(re.search(r'class="gsc_a_at">(.*?)</a>', r, re.S).group(1)),
                           'authors': text(grays[0]) if grays else '', 'venue': text(grays[1]) if len(grays) > 1 else '',
                           'year': int(y.group(1)) if y and y.group(1) else None,
                           'cites': int(c.group(1)) if c and c.group(1) else 0})
        if len(rows) < 100:
            break
        start += 100
        time.sleep(3)
    std = [int(x) for x in re.findall(r'class="gsc_rsb_std">(\d+)', s0)]
    years = dict(zip(map(int, re.findall(r'class="gsc_g_t"[^>]*>(\d+)', s0)), map(int, re.findall(r'class="gsc_g_al">(\d+)', s0))))
    name = text(re.search(r'id="gsc_prf_in">(.*?)</div>', s0, re.S).group(1))
    return {'name': name, 'total': std[0], 'h': std[2], 'i10': std[4], 'years': years, 'papers': papers}


def main():
    try:
        p = fetch()
    except Exception as e:  # leave the data untouched; the next run tries again
        print('fetch failed:', e)
        sys.exit(2)
    if p['total'] == 0 or not p['papers']:
        print('empty profile, skipped'); sys.exit(2)
    today = datetime.date.today().isoformat()
    path = os.path.join(ROOT, 'data', 'daily.json')
    daily = json.load(open(path)) if os.path.exists(path) else []
    daily = [d for d in daily if d['date'] != today]
    daily.append({'date': today, 'total': p['total'], 'h': p['h'], 'i10': p['i10'],
                  'papers': {x['id']: x['cites'] for x in p['papers']}})
    daily.sort(key=lambda d: d['date'])
    json.dump(daily, open(path, 'w'), separators=(',', ':'))
    meta = {k: p[k] for k in ('name', 'years')}
    meta['papers'] = [{k: x[k] for k in ('id', 'title', 'authors', 'venue', 'year')} for x in p['papers']]
    json.dump(meta, open(os.path.join(ROOT, 'data', 'profile.json'), 'w'), indent=1, ensure_ascii=False)
    # remember every id -> title ever seen, so build.py can follow papers whose Scholar id changes
    sp = os.path.join(ROOT, 'data', 'seen_titles.json')
    seen = json.load(open(sp)) if os.path.exists(sp) else {}
    seen.update({x['id']: x['title'] for x in p['papers']})
    json.dump(seen, open(sp, 'w'), indent=1, ensure_ascii=False)
    print(today, 'total', p['total'], 'h', p['h'], 'i10', p['i10'], 'papers', len(p['papers']))


if __name__ == '__main__':
    main()
