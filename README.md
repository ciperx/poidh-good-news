# Good News Only

A feed that only shows good things happening in the world.

**Live:** https://ciperx.github.io/poidh-good-news/
**Entry for:** poidh bounty [#1627](https://poidh.xyz/base/bounty/1627)

## What it does

- Pulls positive-news stories from **Good News Network**, **Optimist Daily** and **Reasons to Be Cheerful**
  through their public RSS feeds (`fetch.py`, Python standard library only).
- Deduplicates by normalised title, sorts newest-first, keeps the 120 most recent items and
  writes `docs/data.json` (source, title, summary, link, timestamp, image when the feed provides one).
- `docs/index.html` is a static, mobile-friendly page that reads `data.json`: filter by source,
  search text, and every card links straight to the original reporting.
- **Auto-refresh:** `workflow/refresh.yml` is the GitHub Actions workflow that runs `fetch.py` every
  4 hours and commits the new `docs/data.json` (copy it to `.github/workflows/refresh.yml` in a
  repo whose token has the `workflow` scope). In this deployment the same job runs on a small
  always-on host every 4 hours and pushes the refreshed `data.json` (see `refresh.sh`, cron line
  in the header), so GitHub Pages redeploys on its own. No server process, no account needed to read.
- Open Graph image in `docs/og.png`, referenced from the page head, mentions this poidh bounty.
- The page links back to https://poidh.xyz/base/bounty/1627 in the footer.

## Run locally

```bash
python3 fetch.py docs/data.json
python3 -m http.server --directory docs 8000   # → http://localhost:8000
```

No dependencies beyond Python 3 (stdlib). `og.png` was rendered with Pillow.

## Layout

```
fetch.py                     RSS → docs/data.json
docs/index.html              static page (renders data.json client-side)
docs/data.json               current feed snapshot
docs/og.png                  1200×630 social card
workflow/refresh.yml         4-hourly refresh + commit (GitHub Actions)
refresh.sh                  same job on a plain host (cron)
```

## License

MIT
