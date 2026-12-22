#!/usr/bin/env python3
"""Good-news feed builder: pulls positive-news RSS feeds, dedupes, and writes docs/data.json.

Runs with the Python standard library only. Invoked by .github/workflows/refresh.yml
(or manually: `python3 fetch.py`).
"""
import html
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

FEEDS = [
    ('Good News Network', 'https://www.goodnewsnetwork.org/feed/'),
    ('Optimist Daily', 'https://www.optimistdaily.com/feed/'),
    ('Reasons to Be Cheerful', 'https://reasonstobecheerful.world/feed/'),
]

UA = 'Mozilla/5.0 (compatible; GoodNewsFeedBot/1.0; +https://github.com/ciperx/poidh-good-news)'
NS = {
    'atom': 'http://www.w3.org/2005/Atom',
    'dc': 'http://purl.org/dc/elements/1.1/',
    'media': 'http://search.yahoo.com/mrss/',
    'content': 'http://purl.org/rss/1.0/modules/content/',
}


def get(url, timeout=40):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/rss+xml, application/xml, text/xml, */*'})
    return urllib.request.urlopen(req, timeout=timeout).read()


def strip_tags(s):
    s = html.unescape(s or '')
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    for fmt in ('%a, %d %b %Y %H:%M:%S %z', '%a, %d %b %Y %H:%M:%S %Z',
                '%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d'):
        try:
            d = datetime.strptime(s, fmt)
            if d.tzinfo is None:
                d = d.replace(tzinfo=timezone.utc)
            return d.timestamp()
        except ValueError:
            continue
    return None


def first_text(el, paths):
    for p in paths:
        x = el.find(p, NS)
        if x is not None and (x.text or '').strip():
            return x.text.strip()
    return ''


def item_image(el):
    for tag in ('media:content', 'media:thumbnail'):
        for x in el.findall(tag, NS):
            u = x.get('url')
            if u and re.search(r'\.(jpe?g|png|webp|gif)', u, re.I):
                return u
    enc = el.find('enclosure')
    if enc is not None and enc.get('url') and 'image' in (enc.get('type') or ''):
        return enc.get('url')
    for key in ('content:encoded',):
        x = el.find(key, NS)
        if x is not None and x.text:
            m = re.search(r'<img[^>]+src=["\']([^"\']+)', x.text)
            if m:
                return m.group(1)
    d = el.find('description')
    if d is not None and d.text:
        m = re.search(r'<img[^>]+src=["\']([^"\']+)', d.text)
        if m:
            return m.group(1)
    return None


def parse_feed(source, raw):
    out = []
    root = ET.fromstring(raw)
    # RSS 2.0
    items = root.findall('.//item')
    if not items:
        # Atom
        for e in root.findall('.//atom:entry', NS):
            title = first_text(e, ['atom:title'])
            link = ''
            for l in e.findall('atom:link', NS):
                if l.get('rel') in (None, 'alternate'):
                    link = l.get('href')
                    break
            desc = strip_tags(first_text(e, ['atom:summary', 'atom:content']))
            pub = parse_date(first_text(e, ['atom:published', 'atom:updated']))
            img = None
            for l in e.findall('atom:link', NS):
                if (l.get('rel') or '') == 'enclosure' and 'image' in (l.get('type') or ''):
                    img = l.get('href')
            if title and link:
                out.append({'source': source, 'title': strip_tags(title), 'link': link,
                            'summary': desc[:400], 'published': pub, 'image': img})
        return out
    for it in items:
        title = strip_tags(first_text(it, ['title']))
        link = first_text(it, ['link'])
        if not link:
            g = it.find('{http://www.w3.org/2005/Atom}link')
            if g is not None:
                link = g.get('href') or ''
        desc = strip_tags(first_text(it, ['description', 'content:encoded']))
        pub = parse_date(first_text(it, ['pubDate', 'dc:date']))
        if not title or not link:
            continue
        out.append({'source': source, 'title': title, 'link': link, 'summary': desc[:400],
                    'published': pub, 'image': item_image(it)})
    return out


def main():
    items, errors = [], []
    for source, url in FEEDS:
        for attempt in range(3):
            try:
                raw = get(url)
                got = parse_feed(source, raw)
                items.extend(got)
                print(f'{source}: {len(got)} items')
                break
            except Exception as e:  # noqa: BLE001
                errors.append(f'{source}: {type(e).__name__}: {e}')
                time.sleep(2 * (attempt + 1))
    # dedupe by normalised title/link
    seen, uniq = set(), []
    for it in items:
        key = re.sub(r'[^a-z0-9]+', '', it['title'].lower())[:80] or it['link']
        if key in seen:
            continue
        seen.add(key)
        if not it.get('published'):
            it['published'] = int(time.time())
        uniq.append(it)
    uniq.sort(key=lambda x: x['published'], reverse=True)
    payload = {
        'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'count': len(uniq),
        'sources': [s for s, _ in FEEDS],
        'errors': errors,
        'items': uniq[:120],
    }
    out = sys.argv[1] if len(sys.argv) > 1 else 'docs/data.json'
    with open(out, 'w') as f:
        json.dump(payload, f, indent=1)
    print('wrote', out, payload['count'], 'items', 'errors', errors)


if __name__ == '__main__':
    main()
