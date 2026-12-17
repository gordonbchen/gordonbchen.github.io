"""Build a static site: python3 scripts/build.py. Content lives in top-level folders."""
from pathlib import Path
from datetime import date
import html
import json
import re
import shutil
from urllib.parse import quote
import markdown

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '_site'
CONFIG = json.loads((ROOT / 'site.json').read_text())
EXCLUDED = {'scripts', 'static', 'assets', 'vendor', 'node_modules'}
esc = lambda value: html.escape(str(value), quote=True)


def page(title, body, math=False, show_search=True):
    search_link = '' if not show_search else '<a href="/#search">Search <span class="key" aria-hidden="true">/</span></a>'
    math_scripts = r'''<script>window.MathJax={tex:{inlineMath:[['$','$'],['\\(','\\)']],displayMath:[['$$','$$'],['\\[','\\]']]}};</script><script async src="https://cdn.jsdelivr.net/npm/mathjax@4/tex-mml-chtml.js"></script>''' if math else ''
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · {esc(CONFIG['title'])}</title><meta name="description" content="{esc(CONFIG['description'])}">
<script src="/static/theme.js"></script>
<link rel="icon" type="image/svg+xml" href="/assets/images/tao.svg"><link rel="stylesheet" href="/static/style.css">
<script src="/static/search.js" defer></script>{math_scripts}</head>
<body><a class="skip" href="#main">Skip to content</a><div class="shell">
<header><div class="brand"><button id="theme-toggle" type="button" aria-label="Light theme" aria-pressed="true" title="Switch to dark theme" disabled><img src="/assets/images/tao.svg" width="40" height="40" alt=""></button><a href="/">{esc(CONFIG['title'])}</a></div>
<nav aria-label="Main"><a href="/about/">About</a>{search_link}</nav></header>
<main id="main">{body}</main></div></body></html>'''


def write(url, content):
    target = OUT / url.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)


def breadcrumbs(path):
    parts = path.split('/') if path else []
    links = ['<a href="/">home</a>']
    for i, part in enumerate(parts):
        url = '/' + '/'.join(parts[:i + 1]) + '/'
        links.append(f'<a href="{esc(url)}">{esc(part)}</a>')
    return '<nav class="breadcrumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(links) + '</nav>'


def directory_pages(directories, posts):
    search = (
        '<div class="search-bar" hidden><input id="search" type="search" aria-label="Search posts and folders" '
        'placeholder="Search" autocomplete="off" spellcheck="false">'
        '<span class="key" aria-hidden="true">/</span></div>'
        '<p id="search-status" class="muted" role="status"></p>'
    )
    folders = {}
    files = {}
    for directory in directories:
        folders.setdefault(directory.rpartition('/')[0], []).append(directory)
    for post in posts:
        files.setdefault(post['path'].rpartition('/')[0], []).append(post)

    # Build children first so each subtree can also appear on its parent page.
    trees = {}
    for parent in reversed(['', *directories]):
        rows = []
        for child in folders.get(parent, []):
            label = esc(child.rsplit('/', 1)[-1])
            action = f'Open /{esc(child)}/'
            rows.append(
                f'<li class="folder"><details><summary>{label}/</summary>{trees[child]}</details>'
                f'<a class="open-folder" href="/{esc(child)}/" aria-label="{action}" title="{action}">'
                '<svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" '
                'stroke-width="1.5" aria-hidden="true"><path d="M4 14 14 4M4 4h10v10"/></svg></a></li>'
            )
        for post in files.get(parent, []):
            filename = post['path'].rsplit('/', 1)[-1]
            rows.append(
                f'<li><a class="file" href="{esc(post["url"])}"><span>{esc(post["title"])}</span>'
                f'<small class="file-meta"><span>{esc(filename)}</span> '
                f'<time datetime="{post["date"]}">{post["date"]}</time></small></a></li>'
            )
        trees[parent] = '<ul class="directory">' + ''.join(rows) + '</ul>'
        heading = f'<h1 class="directory-title">{esc(parent)}/</h1>' if parent else search
        write(f'/{parent}/' if parent else '/', page(parent + '/' if parent else 'Posts', heading + trees[parent], show_search=bool(parent)))


def icon(name):
    paths = {
        'Email': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
        'GitHub': '<path d="M9 19c-4.3 1.3-4.3-2.2-6-2.7m12 5v-3.4a3 3 0 0 0-.8-2.3c2.7-.3 5.5-1.3 5.5-6A4.7 4.7 0 0 0 18.4 6a4.3 4.3 0 0 0-.1-3.5s-1-.3-3.6 1.3a12.3 12.3 0 0 0-6.5 0C5.7 2.2 4.6 2.5 4.6 2.5A4.3 4.3 0 0 0 4.5 6a4.7 4.7 0 0 0-1.3 3.3c0 4.7 2.8 5.7 5.5 6a3 3 0 0 0-.8 2.3v3.7"/>',
        'Twitter': '<path d="M22 5.8a8.3 8.3 0 0 1-2.4.7 4.2 4.2 0 0 0 1.8-2.3 8.3 8.3 0 0 1-2.6 1 4.2 4.2 0 0 0-7.2 3.8 11.8 11.8 0 0 1-8.6-4.4 4.2 4.2 0 0 0 1.3 5.6 4.2 4.2 0 0 1-1.9-.5c0 2 1.4 3.7 3.3 4.1a4.2 4.2 0 0 1-1.9.1 4.2 4.2 0 0 0 3.9 2.9A8.4 8.4 0 0 1 2 18.5a11.8 11.8 0 0 0 18.2-10 8.5 8.5 0 0 0 1.8-2.7Z"/>',
    }
    return '<svg class="contact-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + paths[name] + '</svg>'


def build():
    # Only generated output is replaced; source posts and assets stay untouched.
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    posts = []
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir() or folder.name.startswith(('.', '_')) or folder.name in EXCLUDED:
            continue
        for source in sorted(folder.rglob('*.md')):
            raw = source.read_text()
            meta = {}
            if raw.startswith('---\n'):
                front, raw = raw[4:].split('\n---', 1)
                for line in front.splitlines():
                    if ':' in line:
                        key, value = line.split(':', 1)
                        meta[key.strip()] = value.strip().strip('"\'')
            # Old hand-written directory listings are replaced by generated topic pages.
            if meta.get('layout') == 'page' or meta.get('draft') == 'true':
                continue
            relative = source.relative_to(ROOT)
            path = relative.parent if source.stem == 'index' else relative.with_suffix('')
            url = '/' + path.as_posix() + '/'
            if 'pdf' in meta:
                if raw.strip():
                    raise ValueError(f'{source}: direct PDF posts must have an empty body')
                pdf = (source.parent / meta['pdf']).resolve()
                if not pdf.is_relative_to(folder) or pdf.suffix.lower() != '.pdf' or not pdf.is_file():
                    raise ValueError(f'{source}: expected a PDF in {folder.name}/, got {meta["pdf"]}')
                url = '/' + quote(pdf.relative_to(ROOT).as_posix())
            post_date = meta.get('date', date.fromtimestamp(source.stat().st_mtime).isoformat())
            date.fromisoformat(post_date)
            title = meta.get('title', source.stem.replace('-', ' ').replace('_', ' ').capitalize())
            posts.append(dict(title=title, date=post_date, path=path.as_posix(), url=url, source=source, body=raw))
        # Copy local images, PDFs and other attachments alongside their posts.
        for source in folder.rglob('*'):
            if source.is_file() and source.suffix.lower() in {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.pdf', '.avif', '.mp4'}:
                target = OUT / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
    posts.sort(key=lambda p: (p['date'], p['path']), reverse=True)
    directories = sorted({ '/'.join(p['path'].split('/')[:i]) for p in posts for i in range(1, len(p['path'].split('/'))) })
    conflicts = set(directories).intersection(p['path'] for p in posts)
    if conflicts:
        raise ValueError(f'Post conflicts with topic: {min(conflicts)}')
    directory_pages(directories, posts)
    for post in posts:
        if post['url'].lower().endswith('.pdf'):
            # Preserve bookmarked post URLs while directory links skip this page.
            url = esc(post['url'])
            write('/' + post['path'] + '/', f'<!doctype html><meta charset="utf-8"><title>{esc(post["title"])}</title>'
                  f'<meta http-equiv="refresh" content="0;url={url}"><a href="{url}">Open PDF</a>')
            continue
        # Protect TeX from Markdown's backslash and underscore handling.
        equations = []
        def protect(match):
            equations.append(match.group())
            return f'MATHPLACEHOLDER{len(equations)-1}END'
        body = re.sub(r'\$\$[\s\S]*?\$\$|(?<!\\)\$(?!\$)[^\n$]+?\$|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)', protect, post['body'])
        body = markdown.markdown(body, extensions=['fenced_code', 'tables', 'md_in_html'])
        for i, equation in enumerate(equations):
            body = body.replace(f'MATHPLACEHOLDER{i}END', esc(equation))
        # Relative attachments for a standalone topic/post.md live one level up.
        if post['source'].stem != 'index':
            body = re.sub(r'(src|href)="(?![a-z]+:|/|#)([^"]+)"', r'\1="../\2"', body)
        parent = post['path'].rsplit('/', 1)[0]
        article = (
            f'<article><div class="post-meta">{breadcrumbs(parent)}'
            f'<time datetime="{post["date"]}">{post["date"]}</time></div>'
            f'<h1 class="post-heading">{esc(post["title"])}</h1><div class="prose">{body}</div></article>'
        )
        write(post['url'], page(post['title'], article, math='$' in post['body'] or '\\[' in post['body']))
    write('/about/', page('About', f'<h1>About</h1><p>{esc(CONFIG["description"])}</p><ul class="contacts"><li><span>{icon('Email')}Email</span><a href="mailto:{esc(CONFIG["email"])}">{esc(CONFIG["email"])}</a></li><li><span>{icon('GitHub')}GitHub</span><a href="{esc(CONFIG["github"])}">{esc(CONFIG["github"].split("/")[-1])}</a></li><li><span>{icon('Twitter')}Twitter</span><a href="{esc(CONFIG["twitter"])}">@{esc(CONFIG["twitter"].split("/")[-1])}</a></li></ul>', show_search=False))
    # Keep existing search bookmarks, including their query strings.
    write('/search/', '<!doctype html><title>Search</title><script>location.replace("/" + location.search + "#search")</script><a href="/#search">Search</a>')
    search_entries = [dict(title=d.rsplit('/', 1)[-1] + '/', path=d + '/', url='/' + d + '/', type='directory') for d in directories]
    search_entries += [dict({k:p[k] for k in ('title', 'date', 'path', 'url')}, type='post') for p in posts]
    (OUT / 'search.json').write_text(json.dumps(search_entries))
    (OUT / '404.html').write_text(page('404 · Page not found', breadcrumbs('') + '<h1>404</h1><div class="prose"><p class="muted">This page could not be found.</p><p><a href="/">Browse topics</a> or <a href="/#search">search for a post</a>.</p></div>'))
    shutil.copytree(ROOT / 'static', OUT / 'static')
    shutil.copytree(ROOT / 'assets', OUT / 'assets')
    (OUT / '.nojekyll').touch()
    print(f'Built {len(posts)} posts and {len(directories)} topic pages in {OUT}')


if __name__ == '__main__':
    build()
