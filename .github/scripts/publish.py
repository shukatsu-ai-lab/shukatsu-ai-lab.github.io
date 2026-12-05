#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""日更搬运脚本：从 drafts/ 取最早一篇，发布到 posts/，更新 index.html 与 sitemap.xml。
由 .github/workflows/daily-post.yml 每日调用。无 drafts 时打印 NO_DRAFT 并以 0 退出。
纯标准库，无第三方依赖。"""
import os
import re
import sys
import glob
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DRAFTS = os.path.join(ROOT, "drafts")
POSTS = os.path.join(ROOT, "posts")
INDEX = os.path.join(ROOT, "index.html")
SITEMAP = os.path.join(ROOT, "sitemap.xml")
SITE = "https://shukatsu-ai-lab.github.io"

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.S)


def parse_front(text):
    m = FM_RE.match(text)
    if not m:
        raise ValueError("draft 缺少 frontmatter")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group(2).strip()


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def main():
    files = sorted(glob.glob(os.path.join(DRAFTS, "*.md")))
    if not files:
        print("NO_DRAFT")
        return 0
    draft = files[0]
    with open(draft, encoding="utf-8") as f:
        meta, body = parse_front(f.read())
    slug = meta.get("slug") or os.path.splitext(os.path.basename(draft))[0]
    title = meta.get("title", slug)
    summary = meta.get("summary", "")
    date = meta.get("date") or datetime.date.today().isoformat()

    os.makedirs(POSTS, exist_ok=True)
    post_path = os.path.join(POSTS, slug + ".html")
    if os.path.exists(post_path):
        print("SKIP_EXISTS slug=%s" % slug)
        return 0
    with open(post_path, "w", encoding="utf-8") as f:
        f.write(body + "\n")

    # 更新 index.html：在 <div class="about"> 前插入新 article
    with open(INDEX, encoding="utf-8") as f:
        idx = f.read()
    article = (
        "\n<article>\n"
        '<p class="meta">%s ｜ 新着</p>\n'
        '<h2><a href="./posts/%s.html">%s</a></h2>\n'
        "<p>%s</p>\n"
        "</article>\n"
    ) % (date, slug, esc(title), esc(summary))
    anchor = '<div class="about">'
    if anchor in idx and ("./posts/%s.html" % slug) not in idx:
        idx = idx.replace(anchor, article + anchor, 1)
        with open(INDEX, "w", encoding="utf-8") as f:
            f.write(idx)

    # 更新 sitemap.xml：在 </urlset> 前插入 url
    with open(SITEMAP, encoding="utf-8") as f:
        sm = f.read()
    url = '  <url><loc>%s/posts/%s.html</loc><lastmod>%s</lastmod><priority>0.9</priority></url>\n' % (
        SITE, slug, date)
    if "</urlset>" in sm and ("%s.html" % slug) not in sm:
        sm = sm.replace("</urlset>", url + "</urlset>", 1)
        with open(SITEMAP, "w", encoding="utf-8") as f:
            f.write(sm)

    os.remove(draft)
    print("PUBLISHED slug=%s date=%s remaining_drafts=%d" % (
        slug, date, len(glob.glob(os.path.join(DRAFTS, "*.md")))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
