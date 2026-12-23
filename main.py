import calendar
import hashlib
import io
import ipaddress
import json
import shutil
import socket
import subprocess
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urlencode

import feedparser

LIMIT = 300
KEYWORDS = ['AWS', 'Python', 'Rust', 'GitHub', 'Claude', 'GPT', 'AI', '脆弱性', 'Docker', 'React']


def fetch(source):
    url = (f"https://github.com/{source['repository']}/releases.atom"
           if 'repository' in source else source['url'])
    parts = urlsplit(url)
    if parts.scheme != 'https' or parts.netloc != parts.hostname:
        raise ValueError('invalid source')
    host = parts.hostname
    ip = socket.gethostbyname(host)
    if not ipaddress.ip_address(ip).is_global:
        raise ValueError('private address')
    # Pin the checked address. Do not follow redirects.
    return subprocess.check_output([
        'curl', '-q', '-fsS', '--resolve', f'{host}:443:{ip}',
        '--max-time', '15', '--max-filesize', '3000000', '--', url
    ], timeout=20, stderr=subprocess.DEVNULL)


def canonical(url):
    parts = urlsplit(url)
    if (parts.scheme not in ('https', 'http') or not parts.hostname
            or parts.username is not None or '\\' in url or len(url) > 2048):
        raise ValueError('invalid article link')
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith('utm_')]
    return parts._replace(fragment='', query=urlencode(query)).geturl()


def parse(source, raw, now):
    feed = feedparser.parse(io.BytesIO(raw))
    if not feed.version or not feed.entries:
        raise ValueError('invalid feed')
    rows = []
    for item in feed.entries[:50]:
        title = item.get('title', '').strip()[:350]
        try:
            url = canonical(item.get('link', ''))
        except ValueError:
            continue
        if not title:
            continue
        date = item.get('published_parsed') or (item.get('updated_parsed')
                if 'repository' in source or feed.version == 'rss10' else None)
        published = datetime.fromtimestamp(calendar.timegm(date), timezone.utc) if date else None
        if published and not now - timedelta(hours=72) <= published <= now:
            continue
        row = dict(id=hashlib.sha256(url.encode()).hexdigest(), title=title, url=url,
                   source_id=source['id'], source_name=source['name'], category=source['category'],
                   tags=[k for k in KEYWORDS if k.lower() in title.lower()],
                   published_at=published.isoformat() if published else None,
                   fetched_at=now.isoformat(), language=source.get('language'), excerpt=None)
        rows.append((item.get('id') or url, row))
    return rows


def collect(sources):
    articles, seen = {}, set()
    failed = []
    success = 0
    for source in sources:
        if not source['enabled']:
            continue
        start = time.monotonic()
        try:
            raw = fetch(source)
            rows = parse(source, raw, datetime.now(timezone.utc))
        except Exception as error:
            failed.append(source['name'])
            print(source['id'], type(error).__name__)
            continue
        success += 1
        for guid, row in rows:
            key = (source['id'], guid)
            if key not in seen:
                articles.setdefault(row['url'], row)
                seen.add(key)
        print(source['id'], len(rows), round(time.monotonic()-start, 2))
    print('success', success, 'failed', len(failed))
    if not articles:
        raise RuntimeError('No articles, skip publication')
    news = sorted(articles.values(), key=lambda a: a['published_at'] or '', reverse=True)[:LIMIT]
    status = dict(generated_at=datetime.now(timezone.utc).isoformat(), success=success,
                  failed=len(failed), partial=bool(failed), unavailable=failed, count=len(news))
    return news, status


def build():
    news, status = collect(json.loads(Path('config/sources.json').read_text()))
    root = Path('dist')
    shutil.copytree('frontend', root, dirs_exist_ok=True)
    (root/'data').mkdir(exist_ok=True)
    html = (root/'index.html').read_text()
    for asset in ('assets/app.js', 'assets/style.css'):
        if asset not in html or not (root/asset).stat().st_size:
            raise ValueError(asset)
    for row in news:
        if not (row['title'] and row['category'] and row['source_name']
                and isinstance(row['tags'], list) and canonical(row['url']) == row['url']):
            raise ValueError('invalid article')
    for name, value in [('articles', news), ('status', status)]:
        data = json.dumps(value, ensure_ascii=False).encode()
        if len(data) > 1048576:
            raise ValueError('oversized data')
        (root/'data'/f'{name}.json').write_bytes(data)


if __name__ == '__main__':
    build()
