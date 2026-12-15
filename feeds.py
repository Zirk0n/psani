"""Stáhne nadpisy a krátké úvody nejnovějších článků z RSS a uloží je do feeds.json."""
import datetime
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET

FEEDS = [
    ('21stoleti', '21. století', 'https://21stoleti.cz/feed/'),
    ('vtm', 'VTM', 'https://vtm.zive.cz/rss/'),
    ('vedator', 'Vědátor', 'https://vedator.org/feed/'),
    ('osel', 'Osel.cz', 'https://www.osel.cz/rss/rss.php'),
    ('technet', 'Technet', 'https://servis.idnes.cz/rss.aspx?c=technet'),
    ('abc', 'ABC', 'https://www.abicko.cz/rss'),
    ('rozhlasveda', 'iROZHLAS Věda', 'https://www.irozhlas.cz/rss/irozhlas/section/veda-technologie'),
    ('epocha', 'Epocha', 'https://www.epochaplus.cz/feed/'),
    ('priroda', 'Příroda.cz', 'https://www.priroda.cz/rss.php'),
    ('psikocky', 'Psi a kočky', 'https://www.psi-a-kocky.cz/feed/'),
    ('apetit', 'Apetit', 'https://www.apetitonline.cz/rss.xml'),
    ('kitchenette', 'Kitchenette', 'https://www.kitchenette.cz/rss'),
    ('hobby', 'Hobby iDNES', 'https://servis.idnes.cz/rss.aspx?c=hobby'),
    ('ct24', 'ČT24', 'https://ct24.ceskatelevize.cz/rss/hlavni-zpravy'),
    ('irozhlas', 'iROZHLAS', 'https://www.irozhlas.cz/rss/irozhlas'),
    ('novinky', 'Novinky', 'https://www.novinky.cz/rss'),
    ('idnes', 'iDNES', 'https://servis.idnes.cz/rss.aspx?c=zpravodaj'),
    ('seznam', 'Seznam Zprávy', 'https://www.seznamzpravy.cz/rss'),
    ('aktualne', 'Aktuálně', 'https://zpravy.aktualne.cz/rss/'),
    ('lidovky', 'Lidovky', 'https://servis.lidovky.cz/rss.aspx?c=ln_domov'),
]
PER_SOURCE = 8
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
for sid, source, url in FEEDS:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (psani-vsemi-deseti RSS)'})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        n = 0
        for it in root.findall('.//item'):
            title = clean(it.findtext('title'))
            perex = shorten(clean(it.findtext('description')))
            link = (it.findtext('link') or '').strip()
            if re.search(r'bramborov\w* salát', title, re.I):
                continue  # na přání: bramborový salát fakt ne
            if title and len(perex) > 30 and link:
                items.append({'sid': sid, 'source': source, 'title': title, 'perex': perex, 'link': link,
                              'date': (it.findtext('pubDate') or '').strip()})
                n += 1
            if n >= PER_SOURCE:
                break
        print('ok', source, n)
    except Exception as exc:  # web může být chvíli nedostupný, ostatní zdroje se uloží i tak
        print('přeskočeno', source, exc)

if items:
    with open('feeds.json', 'w', encoding='utf-8') as fh:
        json.dump({'updated': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'items': items},
                  fh, ensure_ascii=False, indent=1)
