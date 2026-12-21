"""Tinbergen's own paginated catalogue; no OpenAlex source inference."""
import datetime as dt
import html
import re
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

ROOT = 'https://tinbergen.nl'

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links = []; self.active = None
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            a = dict(attrs); self.active = [a.get('href', ''), '', a.get('rel', '')]
    def handle_data(self, data):
        if self.active is not None: self.active[1] += data
    def handle_endtag(self, tag):
        if tag == 'a' and self.active is not None:
            self.links.append(tuple(self.active)); self.active = None

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'pluo-literature-radar/1.0'})
    with urllib.request.urlopen(req, timeout=40) as response:
        return response.read().decode('utf-8')

def text(value):
    return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', value))).strip()

def parse_detail(source, url):
    title = re.search(r'<h1\b[^>]*>(.*?)</h1>', source, re.S)
    if not title: raise ValueError('Tinbergen title markup changed')
    fields = {}
    for header, value in re.findall(r'<div[^>]*class="t-event-detail-header__list-item__header"[^>]*>(.*?)</div>\s*<div[^>]*>(.*?)</div>', source, re.S):
        fields[text(header)] = text(value)
    date = dt.datetime.strptime(fields['Publication date'], '%B %d, %Y').date().isoformat()
    pdf = re.search(r'href="(https://papers\.tinbergen\.nl/[^" ]+\.pdf)"', source)
    body = re.search(r'<div class="s-cms-content\s+t-cms-content">(.*?)</div>', source, re.S)
    return dict(title=re.sub(r'^\d{2}-\d+/\w+\s*-\s*', '', text(title[1])), authors=fields.get('Authors', ''),
                pub_date=date, doi='', url=url, oa=pdf[1] if pdf else '', abstract=text(body[1]) if body else '',
                kws=[k.strip() for k in fields.get('Keywords', '').split(',') if k.strip()],
                venue='Tinbergen Institute Discussion Paper', jc='TI')

def harvest(start_date, title_matches, get=fetch):
    url = ROOT + '/discussion-papers'
    visited = set(); papers = []; item_seen = set()
    for _ in range(250):
        if url in visited: raise RuntimeError('Tinbergen pagination loop')
        visited.add(url); parser = Links(); parser.feed(get(url))
        entries = [(href, text(label)) for href, label, _ in parser.links if href.startswith('/discussion-paper/')]
        if not entries: raise ValueError('Tinbergen catalogue returned no paper links')
        years = []
        for href, title in entries:
            match = re.search(r'/\d+/(\d{2})-\d+', href)
            if not match: raise ValueError('Tinbergen year identifier changed')
            year = 1900 + int(match[1]) if int(match[1]) >= 87 else 2000 + int(match[1])
            years.append(year)
            if year < int(start_date[:4]) or href in item_seen: continue
            item_seen.add(href)
            if not title_matches(title): continue
            paper = parse_detail(get(urljoin(ROOT, href)), urljoin(ROOT, href))
            if paper['pub_date'] >= start_date: papers.append(paper)
        next_links = [urljoin(ROOT, h) for h, _, rel in parser.links if 'next' in rel.split()]
        if max(years) < int(start_date[:4]) or not next_links: return papers
        url = next_links[0]
    raise RuntimeError('Tinbergen pagination limit reached; incomplete source')
