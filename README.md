# Wenkun He · Citations

Daily Google Scholar citation count: https://wenkunhe.github.io/scholar-citations/

- `scripts/fetch.py` reads the public Scholar profile and saves today's counts to `data/daily.json`.
- `scripts/reconstruct.py` (run once) rebuilds the history before the first snapshot from the dates of citing works on OpenAlex.
- `scripts/build.py` writes `docs/data/site.json` for the page in `docs/`.

A GitHub Action runs the three steps every day.
