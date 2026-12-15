"""Stáhne nadpisy a krátké úvody nejnovějších článků z RSS a uloží je do feeds.json."""
import datetime
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET

FEEDS = [
    ('21. století', 'https://21stoleti.cz/feed/'),
    ('VTM', 'https://vtm.zive.cz/rss/'),
    ('Vědátor', 'https://vedator.org/feed/'),
]
LIMIT = 160


def clean(text):
    text = re.sub(r'<[^>]+>', ' ', html.unescape(text or ''))
    text = text.replace('**', ' ').replace('•', ' ')
    text = re.sub(r'The post .* appeared first on .*', '', text)
    text = re.sub(r'\[…\]|\[&#8230;\]|\[\.\.\.\]', '', text)
    return re.sub(r'\s+', ' ', text).strip()


def shorten(text):
    out = ''
    for part in re.split(r'(?<=[.!?])\s+', text):
        if len(out) + len(part) + 1 > LIMIT:
            break
        out = (out + ' ' + part).strip()
    if not out:
        out = text[:LIMIT].rsplit(' ', 1)[0] + '…'
    return out


items = []
for source, url in FEEDS:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (psani-vsemi-deseti RSS)'})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        for it in root.findall('.//item')[:10]:
            title = clean(it.findtext('title'))
            perex = shorten(clean(it.findtext('description')))
            link = (it.findtext('link') or '').strip()
            if title and perex and link:
                items.append({'source': source, 'title': title, 'perex': perex, 'link': link,
                              'date': (it.findtext('pubDate') or '').strip()})
        print('ok', source)
    except Exception as exc:  # web může být chvíli nedostupný, ostatní zdroje se uloží i tak
        print('přeskočeno', source, exc)

if items:
    with open('feeds.json', 'w', encoding='utf-8') as fh:
        json.dump({'updated': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'items': items},
                  fh, ensure_ascii=False, indent=1)
