"""Read-only, same-host HTTPS checks for authorized sites."""
from http.client import HTTPSConnection, HTTPException
from ipaddress import ip_address
import socket
import time
from urllib.parse import urljoin, urlsplit, quote
from urllib.robotparser import RobotFileParser
from seo_audit import inspect_html, issues, resource

BOT = 'SEODiffAgent'
MAX_BYTES = 3_000_000


def target(url, host):
    p = urlsplit(url)
    if p.scheme != 'https' or p.netloc.lower() != host or not host or any(c in host for c in '@:\\%'):
        raise ValueError('only same-host HTTPS')
    if p.query or '?' in url or '\\' in url:
        raise ValueError('unsupported URL')
    return quote(p.path or '/', safe="/%:;=,+~!$&'()*-")


def fetch(host, path):
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ip = addresses[0][4][0]
    if not ip_address(ip).is_global or ip_address(ip).is_multicast:
        raise ValueError('private address')
    conn = HTTPSConnection(host, timeout=10)
    # Pin the checked IP, keeping the hostname for TLS and Host.
    conn._create_connection = lambda addr, timeout, source: socket.create_connection((ip, 443), timeout)
    try:
        conn.request('GET', path, headers={'User-Agent': BOT + '/1.0', 'Accept-Encoding': 'identity'})
        res = conn.getresponse()
        data = res.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES or res.getheader('Content-Encoding', 'identity') != 'identity':
            raise ValueError('size or encoding')
        return (res.status, res.getheader('Location'), res.headers.get_content_type(),
                data.decode(res.headers.get_content_charset() or 'utf-8-sig', 'replace'))
    finally:
        conn.close()


def live(url, limit, get=fetch):
    host = urlsplit(url).netloc.lower()
    start = target(url, host)
    rows, pages, seen = [], {}, set()
    policy = RobotFileParser()
    try:
        status, _, kind, body = get(host, '/robots.txt')
    except (OSError, HTTPException, LookupError) as exc:
        raise ValueError('robots.txt unavailable') from exc
    if status == 200 and kind == 'text/plain':
        policy.parse(body.splitlines())
        rows.extend(resource('robots.txt', body))
    elif status in (404, 410):
        policy.parse([])
        rows.append(('/robots.txt', 'review', f'http_{status}'))
    else:
        return [('/robots.txt', 'unknown', f'robots_unavailable HTTP {status}')], 0
    delay = max(1, policy.crawl_delay(BOT) or 0)
    queue = [(start, 'start'), ('/sitemap.xml', 'site')]
    count = 0
    while queue and count < limit + 1:
        path, source = queue.pop(0)
        if path in seen:
            continue
        seen.add(path)
        chain = set()
        sitemap = path == '/sitemap.xml'
        for hop in range(6):
            if path in chain or hop == 5:
                rows.append((path, 'error', 'redirect_loop_or_limit'))
                break
            chain.add(path)
            if not policy.can_fetch(BOT, 'https://' + host + path):
                rows.append((path, 'unknown', 'robots_excluded'))
                break
            if count >= limit + 1:
                rows.append((path, 'unknown', 'request_limit'))
                break
            time.sleep(delay)
            count += 1
            try:
                status, location, kind, body = get(host, path)
            except (OSError, HTTPException, LookupError, ValueError) as exc:
                rows.append((path, 'unknown', type(exc).__name__))
                break
            base = 'https://' + host + path
            if status in (301, 302, 303, 307, 308) and location:
                try:
                    dest = target(urljoin(base, location), host)
                except ValueError:
                    rows.append((path, 'review', f'redirect_{status}_out_of_scope'))
                    break
                rows.append((path, 'review', f'redirect_{status} → {dest}'))
                path = dest
                seen.add(path)
                continue
            if status != 200:
                severity = ('review' if sitemap else 'error') if status in (404, 410) else 'unknown'
                rows.append((path, severity, f'http_{status} via {source}'))
                if status in (429, 503):
                    queue.clear()
                break
            if sitemap:
                rows.extend(resource('sitemap.xml', body))
            elif kind in ('text/html', 'application/xhtml+xml'):
                pages[path] = inspect_html(body)
                extra = pages[path][1]
                for link in extra.links:
                    try:
                        dest = target(urljoin(urljoin(base, extra.base), link), host)
                    except ValueError:
                        continue
                    if dest not in seen and dest not in ('/robots.txt', '/sitemap.xml') and len(queue) < 500:
                        queue.append((dest, path))
            else:
                rows.append((path, 'unknown', 'not_html'))
            break
    if not pages:
        rows.append((start, 'unknown', 'no_html_checked'))
    return rows + list(issues(pages)), len(pages)

