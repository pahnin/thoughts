#!/usr/bin/env python3
"""Regenerate index.html, robots.txt and sitemap.xml from the posts in posts/.

Usage: python3 build.py

Each post is a self-contained HTML file in posts/ with:
  <title>Post title | Phanindra Srungavarapu</title>
  <meta name="date" content="YYYY-MM-DD">   (optional; falls back to a YYYY-MM-DD filename prefix)
  <meta name="description" content="...">   (recommended)
  <meta name="tags" content="tag1, tag2">   (recommended; rendered as pills on the index page)

Files whose name starts with "_" are skipped (e.g. _template.html).
"""
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from html import escape, unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POSTS_DIR = ROOT / "posts"
INDEX = ROOT / "index.html"
ROBOTS = ROOT / "robots.txt"
SITEMAP = ROOT / "sitemap.xml"
BASE_URL = "https://thoughts.phanindra.in"
SITE_NAME = "Thoughts"
SITE_DESCRIPTION = "Notes and essays by Phanindra Srungavarapu."
AUTHOR = "Phanindra Srungavarapu"
DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def read_post(path):
    text = path.read_text(encoding="utf-8")
    title_m = re.search(r"<title>(.*?)</title>", text, re.I | re.S)
    raw_title = title_m.group(1).strip() if title_m else path.stem
    title = unescape(re.split(r"\s*\|\s*", raw_title, maxsplit=1)[0].strip())
    date_m = re.search(r'<meta\s+name=["\']date["\']\s+content=["\']([^"\']+)["\']', text, re.I)
    post_date = date_m.group(1).strip() if date_m else ""
    if not post_date:
        fm = DATE_PREFIX.match(path.name)
        post_date = fm.group(1) if fm else ""
    desc_m = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']+)["\']', text, re.I)
    description = unescape(desc_m.group(1).strip()) if desc_m else ""
    tags_m = re.search(r'<meta\s+name=["\']tags["\']\s+content=["\']([^"\']+)["\']', text, re.I)
    tags = [t.strip() for t in tags_m.group(1).split(",")] if tags_m else []
    tags = [t for t in tags if t]
    return {
        "title": title,
        "date": post_date,
        "file": path.name,
        "description": description,
        "tags": tags,
        "has_signoff": "post-signoff" in text,
    }


def format_date(iso):
    try:
        d = date.fromisoformat(iso[:10])
        return d.strftime("%B %d, %Y").replace(" 0", " ")
    except ValueError:
        return iso


def render_index(posts):
    dated = sorted((p for p in posts if p["date"]), key=lambda p: p["date"], reverse=True)
    undated = sorted((p for p in posts if not p["date"]), key=lambda p: p["file"])
    posts = dated + undated

    entries = []
    for p in posts:
        date_html = ""
        if p["date"]:
            date_html = f'        <time class="post-date" datetime="{escape(p["date"])}">{escape(format_date(p["date"]))}</time>\n'
        tags_html = ""
        if p["tags"]:
            tags_html = '        <span class="post-tags">' + "".join(
                f'<span class="post-tag">{escape(t)}</span>' for t in p["tags"]
            ) + "</span>\n"
        entries.append(
            f"    <li class=\"post-entry\">\n"
            f"      <a class=\"post-link\" href=\"posts/{escape(p['file'])}\">\n"
            f"{date_html}"
            f"        <span class=\"post-title\">{escape(p['title'])}</span>\n"
            f"{tags_html}"
            f"      </a>\n"
            f"    </li>"
        )

    if not entries:
        body = '    <li class="post-empty">No posts yet.</li>'
    else:
        body = "\n".join(entries)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(SITE_NAME)} | {escape(AUTHOR)}</title>
  <meta name="description" content="{escape(SITE_DESCRIPTION)}">
  <meta name="author" content="{escape(AUTHOR)}">
  <link rel="canonical" href="{BASE_URL}/">
  <meta property="og:title" content="{escape(SITE_NAME)} | {escape(AUTHOR)}">
  <meta property="og:description" content="{escape(SITE_DESCRIPTION)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{BASE_URL}/">
  <meta property="og:site_name" content="{escape(SITE_NAME)}">
  <meta property="og:locale" content="en_GB">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{escape(SITE_NAME)} | {escape(AUTHOR)}">
  <meta name="twitter:description" content="{escape(SITE_DESCRIPTION)}">
  <link rel="stylesheet" href="style.css">
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "WebSite",
    "name": "{escape(SITE_NAME)}",
    "url": "{BASE_URL}",
    "description": "{escape(SITE_DESCRIPTION)}",
    "author": {{ "@type": "Person", "name": "{escape(AUTHOR)}" }}
  }}
  </script>
</head>
<body>
  <main class="container">
    <header class="site-header">
      <h1 class="site-title">{escape(SITE_NAME)}</h1>
      <p class="site-tagline">{escape(SITE_DESCRIPTION)}</p>
    </header>

    <ul class="post-list">
{body}
    </ul>

    <footer class="site-footer">{escape(SITE_NAME)}</footer>
  </main>
</body>
</html>
"""


def render_robots():
    return f"""User-agent: *
Allow: /

Sitemap: {BASE_URL}/sitemap.xml
"""


def render_sitemap(posts):
    urls = [(BASE_URL + "/", None)]
    for p in posts:
        lastmod = p["date"] or None
        urls.append((f"{BASE_URL}/posts/{p['file']}", lastmod))

    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    urlset = ET.Element(f"{{{ns}}}urlset")
    for loc, lastmod in urls:
        url = ET.SubElement(urlset, f"{{{ns}}}url")
        ET.SubElement(url, f"{{{ns}}}loc").text = loc
        if lastmod:
            ET.SubElement(url, f"{{{ns}}}lastmod").text = lastmod

    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(urlset, encoding="unicode")
    return xml_str


def main():
    if not POSTS_DIR.is_dir():
        print(f"error: {POSTS_DIR} does not exist", file=sys.stderr)
        return 1
    posts = [read_post(p) for p in sorted(POSTS_DIR.glob("*.html")) if not p.name.startswith("_")]

    for p in posts:
        if not p["description"]:
            print(f"warning: {p['file']} has no meta description", file=sys.stderr)
        if not p["tags"]:
            print(f"warning: {p['file']} has no tags (no pills on the index page)", file=sys.stderr)
        if not p["has_signoff"]:
            print(f"warning: {p['file']} has no sign-off footer", file=sys.stderr)

    INDEX.write_text(render_index(posts), encoding="utf-8")
    ROBOTS.write_text(render_robots(), encoding="utf-8")
    SITEMAP.write_text(render_sitemap(posts), encoding="utf-8")
    print(f"Wrote {INDEX.relative_to(ROOT)} ({len(posts)} post(s))")
    print(f"Wrote {ROBOTS.relative_to(ROOT)}")
    print(f"Wrote {SITEMAP.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
