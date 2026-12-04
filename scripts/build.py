"""Build the official site entirely from this checkout; no network or sibling repo."""
from collections import OrderedDict
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
from urllib.parse import quote, urlsplit

import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
SITE = json.loads((ROOT / 'site.json').read_text())
RETIRED_ASSETS = {
    ('assets', 'equipment-handover'), ('assets', 'home.js'),
    ('assets', 'fulfillment-release.json'), ('assets', 'release-review.json'),
}


def route(slug):
    return '/docs/' + (slug + '/' if slug else '')


def nav_html(pages, active):
    groups = OrderedDict()
    for page in pages:
        groups.setdefault(page['section'], []).append(page)
    return ''.join('<section><h2>' + escape(section) + '</h2>' + ''.join(
        '<a href="' + route(p['slug']) + '"' + (' aria-current="page"' if p['slug'] == active else '') + '>' + escape(p['title']) + '</a>' for p in entries) + '</section>' for section, entries in groups.items())


def rewrite_link(target):
    parts = urlsplit(unescape(target))
    site = urlsplit(SITE['url'])
    if (parts.scheme, parts.netloc) == (site.scheme, site.netloc) and parts.path.startswith('/docs/'):
        return parts._replace(scheme='', netloc='').geturl()
    return unescape(target)


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []
    def handle_data(self, data):
        self.parts.append(data)


def plain_text(body):
    parser = PlainText(); parser.feed(body)
    return ' '.join(' '.join(parser.parts).split())


def public_head():
    return '''<meta name="color-scheme" content="light dark"><meta property="og:image" content="https://orchpact.github.io/assets/orchpact-social.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.ico" sizes="any"><link rel="icon" href="/assets/mark.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<script src="/assets/theme.js"></script><link rel="stylesheet" href="/assets/identity-tokens.css"><link rel="stylesheet" href="/assets/ui/site.css"><link rel="stylesheet" href="/assets/public.css"><link rel="stylesheet" href="/assets/docs.css">
<script src="/assets/docs.js" defer></script><script type="module" src="/assets/ui/site.js"></script>'''


def public_header():
    return '''<header class="public-header"><div class="header-inner">
<a class="brand" href="/" aria-label="Orchpact 首页"><img class="brand-light" src="/assets/orchpact-logo.svg" width="145" height="36" alt=""><img class="brand-dark" src="/assets/orchpact-logo-dark.svg" width="145" height="36" alt=""><img class="brand-compact" src="/assets/mark.svg" width="36" height="36" alt=""></a>
<nav class="primary-nav" aria-label="全站导航"><a class="docs-home-link" href="/">项目介绍</a><a href="/docs/" aria-current="true">文档</a></nav>
<div class="header-actions"><div data-search-control></div><div data-theme-control></div><a class="repo-link" href="https://github.com/orchpact/orchpact">GitHub ↗</a></div></div></header>'''


def not_found():
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>页面未找到 · Orchpact</title>{public_head()}</head>
<body class="docs-page"><a class="skip-link" href="#main">跳到正文</a>{public_header()}<main class="not-found" id="main"><p class="error-code">404</p><h1>找不到这个页面</h1><p>请检查地址，或在文档目录中查找要读的章节。</p><div><a class="action-link" href="/docs/">前往文档目录</a><a class="text-link" href="/">返回项目首页</a></div></main></body></html>'''


def render_page(page, pages, index, body, toc):
    title = escape(page['title'])
    path = route(page['slug'])
    navigation = nav_html(pages, page['slug'])
    edit_url = 'https://github.com/orchpact/orchpact.github.io/edit/main/' + quote(page['file'], safe='/')
    previous = pages[index - 1] if index else None
    following = pages[index + 1] if index + 1 < len(pages) else None
    pagination = ''.join('<a class="' + direction + '" href="' + route(p['slug']) + '"><small>' + label + '</small><strong>' + escape(p['title']) + ' ' + arrow + '</strong></a>' for p, direction, label, arrow in [(previous, 'previous', '上一篇', '←'), (following, 'next', '下一篇', '→')] if p)
    diagram_scripts = ''
    if re.search(r'<code\b[^>]*\bclass="[^"]*\blanguage-mermaid\b', body):
        diagram_scripts = '<script src="/assets/vendor/mermaid/mermaid.min.js" defer></script><script src="/assets/diagrams.js" defer></script>'
    has_toc = '<li>' in toc
    mobile_toc = f'<details class="mobile-toc"><summary>本页内容</summary><nav aria-label="本页章节">{toc}</nav></details>' if has_toc else ''
    desktop_toc = f'<aside class="doc-toc"><nav aria-label="本页章节"><h2>本页内容</h2>{toc}</nav></aside>' if has_toc else ''
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="description" content="{title} · Orchpact V1 使用文档。"><title>{title} · Orchpact 文档</title><meta property="og:title" content="{title} · Orchpact 文档"><link rel="canonical" href="{SITE['url']}{path}">{public_head()}{diagram_scripts}</head>
<body class="docs-page"><a class="skip-link" href="#main">跳到正文</a>
{public_header()}
<div class="docs-layout">
  <aside class="docs-sidebar" aria-label="文档目录"><div class="sidebar-label">文档目录</div><nav aria-label="文档导航">{navigation}</nav><a class="sidebar-bottom" href="https://github.com/orchpact/orchpact/issues">讨论与问题 ↗</a></aside>
  <main id="main" class="doc-main" tabindex="-1">
    <div class="mobile-controls">
      <details class="mobile-directory"><summary>文档目录</summary><nav aria-label="文档目录">{navigation}<a class="sidebar-bottom" href="https://github.com/orchpact/orchpact/issues">讨论与问题 ↗</a></nav></details>
      {mobile_toc}
    </div>
    <div class="document-meta"><div><a href="/docs/">文档</a><span aria-hidden="true">›</span><span>{escape(page['section'])}</span></div></div>
    <article class="prose">{body}</article>
    <nav class="page-turn" aria-label="相邻文档">{pagination}</nav>
    <footer class="doc-footer"><a href="{edit_url}">编辑此页 ↗</a><a href="https://github.com/orchpact/orchpact.github.io/blob/main/LICENSE">MIT</a></footer>
  </main>
  {desktop_toc}
</div>
</body></html>'''


def build():
    pages = json.loads((ROOT / 'content/navigation.json').read_text())
    slugs = [p['slug'] for p in pages]
    if len(slugs) != len(set(slugs)) or any(
        slug and not re.fullmatch(r'[a-z0-9-]+(?:/[a-z0-9-]+)*', slug) for slug in slugs
    ):
        raise ValueError('Documentation routes must contain unique, safe slug paths')
    rendered = []
    search = []
    for index, page in enumerate(pages):
        file = ROOT / page['file']
        if file.is_symlink() or not file.resolve().is_relative_to(ROOT):
            raise ValueError('Unsafe content path')
        md = markdown.Markdown(extensions=['extra', 'toc', 'sane_lists'], extension_configs={'toc': {'slugify': slugify_unicode, 'toc_depth': '2-3', 'permalink': '↗', 'permalink_title': '链接到本节'}})
        body = md.convert(file.read_text(encoding='utf-8'))
        body = re.sub(r'\b(href|src)="([^"]+)"', lambda match: match[1] + '="' + escape(rewrite_link(match[2]), quote=True) + '"', body)
        body=body.replace('<table>','<div class="table-scroll"><table>').replace('</table>','</table></div>')
        rendered.append((page['slug'], render_page(page, pages, index, body, md.toc)))
        search.append(dict(title=page['title'], section=page['section'], url=route(page['slug']), text=plain_text(body)))
    if DIST.is_symlink() or (DIST.exists() and not (DIST / '.orchpact-site').is_file()):
        raise ValueError('Refusing to overwrite an unmanaged dist directory')
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    (DIST / '.orchpact-site').write_text('Generated by scripts/build.py\n')
    for file in (ROOT / 'src').rglob('*'):
        if file.is_symlink():
            raise ValueError('Symlink in website source')
        relative = file.relative_to(ROOT / 'src')
        if relative.parts[:2] in RETIRED_ASSETS:
            continue
        if file.is_file():
            target = DIST / relative
            target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(file, target)
    for slug, document in rendered:
        folder = DIST / route(slug).strip('/')
        folder.mkdir(parents=True, exist_ok=True); (folder / 'index.html').write_text(document)
    (DIST / 'search-index.json').write_text(json.dumps(search, ensure_ascii=False) + '\n')
    (DIST / '.nojekyll').write_text('')
    (DIST / 'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: https://orchpact.github.io/sitemap.xml\n')
    urls = [SITE['url'] + '/'] + [SITE['url'] + route(p['slug']) for p in pages]
    (DIST / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join('<url><loc>' + url + '</loc></url>' for url in urls) + '</urlset>\n')
    (DIST / '404.html').write_text(not_found())
    print(json.dumps(dict(pages=len(pages) + 1, documentation_pages=len(pages), output='dist')))


if __name__ == '__main__':
    build()
