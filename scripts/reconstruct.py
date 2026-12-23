"""One-off: rebuild day-by-day history before the first daily snapshot.

Google Scholar only shows citations per year. For each paper we take the
publication dates of its citing works from OpenAlex and stretch them to the
Google Scholar count of the first snapshot (quantile mapping). Output:
data/reconstructed.json = {paper_id: [date of 1st citation, 2nd, ...]}.
"""
import json, os, re, time, urllib.parse, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
norm = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())


def oa(url):
    return json.load(urllib.request.urlopen(url, timeout=30))


def main():
    prof = json.load(open(os.path.join(ROOT, 'data', 'profile.json')))
    first = json.load(open(os.path.join(ROOT, 'data', 'daily.json')))[0]
    out, titles = {}, {}
    for p in prof['papers']:
        n = first['papers'].get(p['id'], 0)
        r = oa('https://api.openalex.org/works?per_page=10&select=id,display_name&search=' + urllib.parse.quote(re.sub(r'[:,]', ' ', p['title'])))
        w = next((x for x in r['results'] if norm(x['display_name']) == norm(p['title'])), None)
        dates = []
        if w:
            titles[p['id']] = w['display_name']
            r = oa(f"https://api.openalex.org/works?per_page=200&select=publication_date&filter=cites:{w['id'].split('/')[-1]}")
            dates = sorted(x['publication_date'] for x in r['results'] if x['publication_date'] <= first['date'])
        if not dates:  # no dated citing works: spread over the year Scholar lists for the paper
            dates = [f"{p['year'] or first['date'][:4]}-07-01"]
        m = len(dates)
        if n:
            out[p['id']] = [dates[min(m - 1, int((i + 0.5) * m / n))] for i in range(n)]
        print(p['title'][:50], 'scholar', n, 'openalex', m)
        time.sleep(1)
    json.dump(titles, open(os.path.join(ROOT, 'data', 'titles.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(out, open(os.path.join(ROOT, 'data', 'reconstructed.json'), 'w'), indent=0)
    yrs = {}
    for ds in out.values():
        for d in ds:
            yrs[d[:4]] = yrs.get(d[:4], 0) + 1
    print('reconstructed per year', dict(sorted(yrs.items())), 'scholar', prof['years'])


if __name__ == '__main__':
    main()
