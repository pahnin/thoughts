#!/usr/bin/env python3
"""Regenerate index.html from the posts in posts/.

Usage: python3 build.py

Each post is a self-contained HTML file in posts/ with:
  <title>Post title</title>
  <meta name="date" content="YYYY-MM-DD">   (optional; falls back to a YYYY-MM-DD filename prefix)

Files whose name starts with "_" are skipped (e.g. _template.html).
"""
import re
import sys
from datetime import date
from html import escape, unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POSTS_DIR = ROOT / "posts"
INDEX = ROOT / "index.html"
DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def read_post(path):
    text = path.read_text(encoding="utf-8")
    title_m = re.search(r"<title>(.*?)</title>", text, re.I | re.S)
    title = unescape(title_m.group(1).strip()) if title_m else path.stem
    date_m = re.search(r'<meta\s+name=["\']date["\']\s+content=["\']([^"\']+)["\']', text, re.I)
    post_date = date_m.group(1).strip() if date_m else ""
    if not post_date:
        fm = DATE_PREFIX.match(path.name)
        post_date = fm.group(1) if fm else ""
    return {"title": title, "date": post_date, "file": path.name}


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
        entries.append(
            f"    <li class=\"post-entry\">\n"
            f"      <a class=\"post-link\" href=\"posts/{escape(p['file'])}\">\n"
            f"{date_html}"
            f"        <span class=\"post-title\">{escape(p['title'])}</span>\n"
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
  <title>Thoughts</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <main class="container">
    <header class="site-header">
      <h1 class="site-title">Thoughts</h1>
      <p class="site-tagline">Notes and essays.</p>
    </header>

    <ul class="post-list">
{body}
    </ul>

    <footer class="site-footer">Thoughts</footer>
  </main>
</body>
</html>
"""


def main():
    if not POSTS_DIR.is_dir():
        print(f"error: {POSTS_DIR} does not exist", file=sys.stderr)
        return 1
    posts = [read_post(p) for p in sorted(POSTS_DIR.glob("*.html")) if not p.name.startswith("_")]
    INDEX.write_text(render_index(posts), encoding="utf-8")
    print(f"Wrote {INDEX.relative_to(ROOT)} ({len(posts)} post(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
