#!/usr/bin/env python3
"""Build sarangmaney.github.io: the homepage, the Digital Logs (a public diary), and the feeds people and AI read.

Write a log entry as a Markdown file in posts/ (see README.md), then run:

    python3 build.py

Everything is written to _site/. No packages to install: this uses only Python's standard library.
"""
import html
import json
import os
import re
import shutil
import urllib.parse
from datetime import datetime, timezone
from email.utils import format_datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "_site")
SITE_URL = "https://sarangmaney.github.io"
AUTHOR = "Sarang Maney"
AUTHOR_MR = "सारंग माने"
TAGLINE = "I build the technology that rural India runs on."
HANDLE = "sarangmaney"
SOCIALS = [
    ("LinkedIn", "https://www.linkedin.com/in/sarangmaney/"),
    ("Instagram", "https://www.instagram.com/sarangmaney/"),
    ("YouTube", "https://www.youtube.com/@sarangmaney"),
    ("X", "https://x.com/sarangmaney"),
    ("GitHub", "https://github.com/sarangmaney"),
]
PERSON_ID = SITE_URL + "/#person"
OG_IMAGE = "/img/og-sarang-maney.jpg"  # 1200x630 share card; source in backup/og-card-source.html
try:  # written by optimise_images.py
    with open(os.path.join(ROOT, "img", "_sizes.json")) as _f:
        SIZES = json.load(_f)
except FileNotFoundError:
    SIZES = {}
BIO = (
    "Sarang Maney (सारंग माने, also written Sarang Mane) is an aerospace engineer who builds "
    "technology for rural India, from rural India. He is the founder of BharatAV (drones for Indian "
    "farms; formerly Krishi Udaan) and Taran-OS (a data and location system for rural land, which includes "
    "Tatya App at tatya.app, connecting farmers with drone spraying services), and Director of the Centre of Excellence in Drone "
    "Technology, Robotics & Intelligent Machinery at PPSTU. He works from Latur, in the Marathwada "
    "region of Maharashtra."
)


# ---------------------------------------------------------------- Markdown

def inline(text):
    """Convert inline Markdown (bold, italic, code, links) in already-escaped text."""
    code_spans = []

    def keep_code(m):
        code_spans.append("<code>" + m.group(1) + "</code>")
        return "\x00%d\x00" % (len(code_spans) - 1)

    text = re.sub(r"`([^`]+)`", keep_code, text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: code_spans[int(m.group(1))], text)


def markdown(md):
    """A small Markdown converter: headings, paragraphs, lists, quotes, images, rules."""
    out, para, items, list_tag, quote = [], [], [], None, []

    def flush():
        nonlocal para, items, list_tag, quote
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if items:
            out.append("<%s>%s</%s>" % (list_tag, "".join("<li>" + inline(i) + "</li>" for i in items), list_tag))
            items, list_tag = [], None
        if quote:
            out.append("<blockquote><p>" + inline(" ".join(quote)) + "</p></blockquote>")
            quote = []

    for raw in md.splitlines():
        line = html.escape(raw.rstrip(), quote=False)
        s = line.strip()
        img = re.match(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+&quot;(.*)&quot;|\s+"(.*)")?\)$', s)
        if not s:
            flush()
        elif img:
            flush()
            alt, src = img.group(1), img.group(2)
            cap = img.group(3) or img.group(4) or ""
            fig = '<figure><img loading="lazy" src="%s" alt="%s">' % (src, alt)
            if cap:
                fig += "<figcaption>%s</figcaption>" % inline(cap)
            out.append(fig + "</figure>")
        elif re.match(r"^#{1,4}\s", s):
            flush()
            level = len(s) - len(s.lstrip("#"))
            tag = min(max(level, 2), 4)  # the entry title is the page's only h1
            out.append("<h%d>%s</h%d>" % (tag, inline(s[level:].strip()), tag))
        elif re.match(r"^(-{3,}|\*{3,})$", s):
            flush()
            out.append("<hr>")
        elif s.startswith("&gt;"):
            if para or items:
                flush()
            quote.append(s[4:].strip())
        elif re.match(r"^[-*]\s+", s):
            if para or quote or list_tag == "ol":
                flush()
            list_tag = "ul"
            items.append(re.sub(r"^[-*]\s+", "", s))
        elif re.match(r"^\d+\.\s+", s):
            if para or quote or list_tag == "ul":
                flush()
            list_tag = "ol"
            items.append(re.sub(r"^\d+\.\s+", "", s))
        else:
            if items or quote:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


def plain_text(md):
    """Markdown to readable plain text (for summaries and reading time)."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"[*`#>]", "", t)
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------- Posts

def read_posts():
    posts = []
    folder = os.path.join(ROOT, "posts")
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md") or name.startswith("_"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        meta, body = {}, text
        m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
        if m:
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip('"')
            body = m.group(2)
        if meta.get("draft", "").lower() in ("true", "yes"):
            continue
        stem = name[:-3]
        slug = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-(\d+-)?", "", stem)
        date = datetime.strptime(meta.get("date") or stem[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        words = len(plain_text(body).split())
        posts.append({
            "file": name,
            "slug": slug,
            "title": meta.get("title", slug.replace("-", " ").capitalize()),
            "date": date,
            "place": meta.get("place", ""),
            "summary": meta.get("summary") or plain_text(body)[:200],
            "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
            "lang": meta.get("lang", "en"),
            "cover": meta.get("cover", ""),
            "md": body.strip(),
            "html": markdown(body),
            "minutes": max(1, round(words / 200)),
            "url": "/logs/%s/" % slug,
        })
    # newest first; on the same date, the higher file name first
    posts.sort(key=lambda p: (p["date"], p["file"]), reverse=True)
    return posts


def read_stories():
    """Photo stories: one Markdown file per photo in stories/, with date, place and photo.
    The story text under the front matter may be empty until Sarang writes it."""
    folder, stories = os.path.join(ROOT, "stories"), []
    if not os.path.isdir(folder):
        return stories
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md") or name.startswith("_"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        meta, body = {}, text
        m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
        if m:
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip('"')
            body = m.group(2)
        if meta.get("draft", "").lower() in ("true", "yes") or not meta.get("photo"):
            continue
        slug = meta.get("slug") or re.sub(r"^(\d{4}-\d{2}-\d{2}|undated)-", "", name[:-3])
        d = meta.get("date", "").strip()
        body = body.strip()
        stories.append({
            "file": name,
            "slug": slug,
            "title": meta.get("title") or slug.replace("-", " ").capitalize(),
            "date": datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=timezone.utc) if d else None,
            "place": meta.get("place", ""),
            "topic": meta.get("topic") or "Moments",
            "photo": meta["photo"],
            "alt": meta.get("alt", ""),
            "md": body,
            "html": markdown(body) if body else "",
            "url": "/logs/stories/%s/" % slug,
        })
    # newest first; photos without a date go last
    stories.sort(key=lambda s: (s["date"] is not None, s["date"] or datetime.min.replace(tzinfo=timezone.utc), s["file"]),
                 reverse=True)
    return stories


def nice_date(d):
    return "%d %s %d" % (d.day, d.strftime("%B"), d.year)


def short_date(d):
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year) if d else "Date to come"


def esc(s):
    return html.escape(s, quote=True)


def ai_prompt(url, what="this log entry"):
    return ("Read %s by Sarang Maney at %s . Review it honestly: what is the core thinking, what is "
            "strong, what is weak or missing, and what questions would you ask him?" % (what, url))


def ai_links(url, what="this log entry"):
    q = urllib.parse.quote(ai_prompt(url, what))
    return [
        ("Claude", "https://claude.ai/new?q=" + q),
        ("ChatGPT", "https://chatgpt.com/?q=" + q),
        ("Perplexity", "https://www.perplexity.ai/search?q=" + q),
    ]


# ---------------------------------------------------------------- Page pieces

FONT_CSS = ("https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@400;500;600"
            "&family=JetBrains+Mono:wght@500&family=Kalam&family=Playwrite+IN:wght@300&family=Mukta:wght@400;600&display=swap")
# Loaded without blocking the first paint; text shows in system fonts for a moment, then swaps.
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="preload" as="style" href="%s" onload="this.onload=null;this.rel=\'stylesheet\'">'
         '<noscript><link rel="stylesheet" href="%s"></noscript>' % (FONT_CSS, FONT_CSS))



def head(title, description, path, extra="", body_class="", image=None, robots=""):
    """image: a site path or full URL for the share card (defaults to OG_IMAGE).
    robots: e.g. "noindex, follow" for pages not ready for search yet."""
    url = SITE_URL + path
    img_path = (image or OG_IMAGE).replace(SITE_URL, "")
    og = '<meta property="og:image" content="%s">' % esc(SITE_URL + img_path if img_path.startswith("/") else img_path)
    if img_path in SIZES:
        og += '\n<meta property="og:image:width" content="%d">\n<meta property="og:image:height" content="%d">' % tuple(SIZES[img_path])
    og += '\n<meta property="og:image:alt" content="%s">' % esc(
        "Sarang Maney, Indian Heartland Architect" if not image else title.split(" | ")[0])
    og += '\n<meta name="twitter:image" content="%s">' % esc(SITE_URL + img_path if img_path.startswith("/") else img_path)
    robots_tag = ('<meta name="robots" content="%s">\n' % robots) if robots else ""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="Sarang Maney's Digital Logs" href="/feed.xml">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
{og}
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#2E2A27">
{fonts}
<link rel="stylesheet" href="/assets/diary.css">
{extra}
</head>
<body{bc}>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap">
    <a class="mark" href="/" aria-label="Sarang Maney, home"><span class="mark-badge">SM</span><span>Sarang Maney</span></a>
    <nav aria-label="Main"><a href="/#now">Now</a><a href="/logs/">Digital Logs</a><a href="/#story">Story</a><a href="/#build">Work</a><a href="/research/">Research</a><a href="/#follow">Follow</a></nav>
  </div>
</header>
""".format(title=esc(title), desc=esc(description), url=url, fonts=FONTS, extra=extra, og=og, robots=robots_tag,
                  bc=(' class="%s"' % body_class) if body_class else "")


def follow_box():
    links = "".join('<a href="%s" rel="me noopener" target="_blank">%s</a>' % (u, n) for n, u in SOCIALS)
    return """<aside class="follow">
  <h2>Follow the work</h2>
  <p>New entries go out by RSS the day I write them. Paste this address into any feed reader
  (Feedly, Inoreader, NetNewsWire): <a href="/feed.xml">sarangmaney.github.io/feed.xml</a></p>
  <p class="socials">{links}</p>
</aside>""".format(links=links)


def foot():
    links = " · ".join('<a href="%s" rel="me noopener" target="_blank">%s</a>' % (u, n) for n, u in SOCIALS)
    return """<footer class="bottom">
  <div class="wrap">
    <p>© %d %s (<span class="deva">%s</span>)</p>
    <p>%s · <a href="/feed.xml">RSS</a> · <a href="/llms.txt">llms.txt</a></p>
  </div>
</footer>
</body>
</html>
""" % (datetime.now().year, AUTHOR, AUTHOR_MR, links)


def ask_ai_box(url, md_url):
    buttons = "".join('<a class="ai-btn" href="%s" target="_blank" rel="noopener">Ask %s ↗</a>' % (esc(u), n)
                      for n, u in ai_links(url))
    return """<aside class="ask-ai">
  <p class="label">Review my thinking</p>
  <h2>Ask an AI to read this and push back.</h2>
  <p>Each button opens the AI with this entry's link and a request for an honest review. For any other AI,
  copy the full text and paste it in.</p>
  <div class="ai-row">{buttons}<button type="button" class="ai-btn ghost" data-copy="{md}">Copy text for any AI</button></div>
</aside>
<script>
document.querySelectorAll('[data-copy]').forEach(function(b){{
  b.addEventListener('click',function(){{
    fetch(b.dataset.copy).then(function(r){{return r.text()}}).then(function(t){{
      return navigator.clipboard.writeText(t)}}).then(function(){{b.textContent='Copied ✓'}},
      function(){{window.open(b.dataset.copy,'_blank')}});
  }});
}});
</script>""".format(buttons=buttons, md=md_url)


# Log pages are set in a joined school cursive (Playwrite IN), like a notebook.
# Readers can switch to print; the choice is remembered on their device.
SCRIPT_TOGGLE = """<script>
(function(){
  var b=document.body, t=document.getElementById('script-toggle');
  function set(hand){ b.classList.toggle('hand',hand); t.textContent=hand?'Read in print':'Read in cursive';
    try{localStorage.setItem('logs-script',hand?'hand':'print')}catch(e){} }
  var saved=null; try{saved=localStorage.getItem('logs-script')}catch(e){}
  set(saved!=='print');
  t.addEventListener('click',function(){ set(!b.classList.contains('hand')) });
})();
</script>"""


# ---------------------------------------------------------------- Pages

def post_page(p, newer, older):
    url = SITE_URL + p["url"]
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": p["title"],
        "description": p["summary"],
        "datePublished": p["date"].strftime("%Y-%m-%d"),
        "dateModified": p["date"].strftime("%Y-%m-%d"),
        "inLanguage": p["lang"],
        "url": url,
        "mainEntityOfPage": url,
        "keywords": p["tags"],
        "author": {"@type": "Person", "@id": PERSON_ID, "name": AUTHOR, "alternateName": [AUTHOR_MR, "Sarang Mane"],
                   "url": SITE_URL + "/", "sameAs": [u for _, u in SOCIALS]},
        "isPartOf": {"@type": "Blog", "name": "Sarang Maney's Digital Logs", "url": SITE_URL + "/logs/"},
    }
    first_img = re.search(r"!\[[^\]]*\]\((/[^)\s]+)", p["md"])
    if p["cover"] or first_img:
        ld["image"] = SITE_URL + (p["cover"] or first_img.group(1))
    extra = ('<link rel="alternate" type="text/markdown" href="%sindex.md">\n'
             '<script type="application/ld+json">%s</script>' % (p["url"], json.dumps(ld, ensure_ascii=False)))
    meta = [nice_date(p["date"])]
    if p["place"]:
        meta.append(esc(p["place"]))
    meta.append("%d min read" % p["minutes"])
    tags = "".join('<span class="tag">%s</span>' % esc(t) for t in p["tags"])
    nav = '<nav class="pager">'
    nav += ('<a href="%s"><small>← Newer</small>%s</a>' % (newer["url"], esc(newer["title"]))) if newer else "<span></span>"
    nav += ('<a class="older" href="%s"><small>Older →</small>%s</a>' % (older["url"], esc(older["title"]))) if older else "<span></span>"
    nav += "</nav>"
    cover = ('<figure class="cover"><img src="%s" alt=""></figure>' % p["cover"]) if p["cover"] else ""
    return (head(p["title"] + " | Digital Logs | Sarang Maney", p["summary"], p["url"], extra, "hand",
                 image=ld.get("image")) + """
<main id="main" class="paper">
  <article class="entry" lang="{lang}">
    <p class="back"><a href="/logs/">← All digital logs</a><button type="button" class="script-toggle" id="script-toggle">Read in print</button></p>
    <p class="meta">{meta}</p>
    <h1>{title}</h1>
    <p class="dek">{summary}</p>
    <div class="tags">{tags}</div>
    {cover}
    <div class="body">
{body}
    </div>
    <p class="sign">— Sarang</p>
  </article>
  {toggle}
  <div class="after">
    {ask}
    {follow}
    {nav}
  </div>
</main>
""".format(lang=p["lang"], meta=" · ".join(meta), title=esc(p["title"]), summary=esc(p["summary"]), tags=tags,
           cover=cover, body=p["html"], ask=ask_ai_box(url, p["url"] + "index.md"), follow=follow_box(), nav=nav, toggle=SCRIPT_TOGGLE)
            + foot())


# ---------------------------------------------------------------- Photo stories

PIN = ('<svg class="pin" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a7 7 0 0 0-7 7c0 '
       '5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7Zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5Z"/></svg>')


def story_meta(s, pin=True):
    """'18 Sep 2026 · 📍 Pune, Maharashtra' as HTML."""
    parts = ['<span class="sd">%s</span>' % short_date(s["date"])]
    if s["place"]:
        parts.append('<span class="sp">%s%s</span>' % (PIN if pin else "", esc(s["place"])))
    return "".join(parts)


STORY_VIEWER = """<div class="viewer" id="viewer" hidden role="dialog" aria-modal="true" aria-label="Photo story">
  <div class="v-frame">
    <div class="v-bars" aria-hidden="true"></div>
    <div class="v-top"><p class="v-meta"></p><button type="button" class="v-close" aria-label="Close">&times;</button></div>
    <img class="v-bg" alt="" aria-hidden="true"><img class="v-img" alt="">
    <button type="button" class="v-prev" aria-label="Previous story"></button>
    <button type="button" class="v-next" aria-label="Next story"></button>
    <div class="v-text"><h2 class="v-title"></h2><div class="v-body"></div><a class="v-more" href="#">Open this story →</a></div>
  </div>
</div>
<script>
(function(){
  var data=JSON.parse(document.getElementById('stories-data').textContent),
      v=document.getElementById('viewer'), q=function(c){return v.querySelector(c)}, i=0, last=null, x0=null,
      topics=[], sets={}, t=0, cur=[];
  data.forEach(function(s,k){ if(!sets[s.topic]){sets[s.topic]=[];topics.push(s.topic);} sets[s.topic].push(k); });
  function pick(n){ t=(n+topics.length)%topics.length; cur=sets[topics[t]];
    q('.v-bars').innerHTML=cur.map(function(){return '<span></span>'}).join(''); }
  function show(n){
    if(n>=cur.length){ pick(t+1); n=0; } else if(n<0){ pick(t-1); n=cur.length-1; }
    i=n; var s=data[cur[i]];
    q('.v-img').src=q('.v-bg').src=s.photo; q('.v-img').alt=s.alt;
    q('.v-meta').innerHTML=s.meta; q('.v-title').textContent=s.title;
    q('.v-body').innerHTML=s.html||'<p class="v-soon">Story coming soon.</p>';
    q('.v-more').href=s.url; q('.v-text').scrollTop=0;
    [].forEach.call(q('.v-bars').children,function(b,k){b.className=k<i?'done':(k===i?'now':'')});
    history.replaceState(null,'','#'+s.slug);
  }
  function open(topic,n){ last=document.activeElement; pick(topics.indexOf(topic)); v.hidden=false;
    document.body.classList.add('v-open'); show(n||0); q('.v-close').focus(); }
  function close(){ v.hidden=true; document.body.classList.remove('v-open'); history.replaceState(null,'',location.pathname); if(last)last.focus(); }
  document.querySelectorAll('.story-card').forEach(function(a){
    a.addEventListener('click',function(e){ e.preventDefault(); open(a.dataset.topic,0); });
  });
  q('.v-close').onclick=close; q('.v-prev').onclick=function(){show(i-1)}; q('.v-next').onclick=function(){show(i+1)};
  v.addEventListener('click',function(e){ if(e.target===v) close(); });
  document.addEventListener('keydown',function(e){ if(v.hidden)return;
    if(e.key==='Escape')close(); else if(e.key==='ArrowRight')show(i+1); else if(e.key==='ArrowLeft')show(i-1); });
  v.addEventListener('touchstart',function(e){x0=e.touches[0].clientX},{passive:true});
  v.addEventListener('touchend',function(e){ if(x0===null)return; var dx=e.changedTouches[0].clientX-x0; x0=null;
    if(Math.abs(dx)>50) show(dx<0?i+1:i-1); });
  var h=location.hash.slice(1); data.forEach(function(s,k){ if(s.slug===h) open(s.topic,sets[s.topic].indexOf(k)); });
})();
</script>"""


def stories_strip(stories):
    """The row of vertical story cards at the top of Digital Logs, plus the full-screen viewer."""
    if not stories:
        return ""
    # Group by topic, like story highlights: topics with the newest photo first, undated-only topics last.
    topics = []
    for s in stories:  # stories are already newest first
        if s["topic"] not in topics:
            topics.append(s["topic"])
    ordered = [s for t in topics for s in stories if s["topic"] == t]
    cards = []
    for k, t in enumerate(topics):
        group = [s for s in ordered if s["topic"] == t]
        cover = next((s for s in group if s["md"]), group[0])
        n = len(group)
        cards.append(
            '<li><a class="story-card" href="{url}" data-topic="{topic}" aria-label="{topic}: {n} photo stories">'
            '<img src="{photo}" alt="" loading="{load}" sizes="160px">'
            '<span class="sc-meta"><span class="sd">{count}</span></span><span class="sc-title">{topic}</span></a></li>'.format(
                url=group[0]["url"], topic=esc(t), n=n, photo=cover["photo"], load="eager" if k < 4 else "lazy",
                count="%d stor%s" % (n, "y" if n == 1 else "ies")))
    data = [{"slug": s["slug"], "title": s["title"], "topic": s["topic"], "photo": web_photo(s["photo"]), "alt": s["alt"],
             "url": s["url"], "meta": esc(s["topic"]) + " · " + story_meta(s), "html": s["html"]} for s in ordered]
    return """<section class="stories" aria-label="Photo stories">
  <div class="stories-head"><p class="meta">Photo stories by topic</p><a href="/logs/gallery/">All photos →</a></div>
  <ol class="story-strip">{cards}</ol>
</section>
<script type="application/json" id="stories-data">{data}</script>
{viewer}""".format(cards="".join(cards), data=json.dumps(data, ensure_ascii=False).replace("</", "<\\/"),
                   viewer=STORY_VIEWER)


def story_ld(s):
    ld = {"@context": "https://schema.org", "@type": "Photograph", "name": s["title"], "url": SITE_URL + s["url"],
          "image": SITE_URL + s["photo"], "caption": s["alt"],
          "author": {"@type": "Person", "@id": PERSON_ID, "name": AUTHOR},
          "isPartOf": {"@type": "Blog", "name": "Sarang Maney's Digital Logs", "url": SITE_URL + "/logs/"}}
    if s["date"]:
        ld["dateCreated"] = s["date"].strftime("%Y-%m-%d")
    if s["place"]:
        ld["contentLocation"] = {"@type": "Place", "name": s["place"]}
    if s["md"]:
        ld["text"] = plain_text(s["md"])
    return ld


def story_page(s, newer, older):
    extra = '<script type="application/ld+json">%s</script>' % json.dumps(story_ld(s), ensure_ascii=False)
    desc = plain_text(s["md"])[:200] if s["md"] else "%s. A photo from Sarang Maney's Digital Logs%s%s." % (
        s["title"], ", " + short_date(s["date"]) if s["date"] else "", ", " + s["place"] if s["place"] else "")
    body = s["html"] or '<p class="soon">Story coming soon.</p>'
    nav = '<nav class="pager">'
    nav += ('<a href="%s"><small>← Newer</small>%s</a>' % (newer["url"], esc(newer["title"]))) if newer else "<span></span>"
    nav += ('<a class="older" href="%s"><small>Older →</small>%s</a>' % (older["url"], esc(older["title"]))) if older else "<span></span>"
    nav += "</nav>"
    return (head(s["title"] + " | Photo stories | Sarang Maney", desc, s["url"], extra, "hand",
                 image=s["photo"], robots="" if s["md"] else "noindex, follow") + """
<main id="main" class="paper">
  <article class="entry story-entry">
    <p class="back"><a href="/logs/gallery/">← All photos</a><button type="button" class="script-toggle" id="script-toggle">Read in print</button></p>
    <p class="meta story-meta">{meta}</p>
    <h1>{title}</h1>
    <figure class="story-photo"><img src="{photo}" alt="{alt}"></figure>
    <div class="body">
{body}
    </div>
  </article>
  {toggle}
  <div class="after">{nav}</div>
</main>
""".format(meta=story_meta(s), title=esc(s["title"]), photo=s["photo"], alt=esc(s["alt"]), body=body, nav=nav,
           toggle=SCRIPT_TOGGLE) + foot())


def gallery_page(stories):
    groups, order = {}, []
    for s in stories:
        key = str(s["date"].year) if s["date"] else "Date to come"
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(s)
    rows = []
    for key in order:
        rows.append('<h2 class="year">%s</h2><div class="gallery">' % key)
        for s in groups[key]:
            rows.append('<a class="g-item" href="{url}"><img src="{photo}" alt="{alt}" loading="lazy" sizes="(max-width: 700px) 50vw, 240px">'
                        '<span class="g-meta">{meta}</span><span class="g-title">{title}</span></a>'.format(
                            url=s["url"], photo=s["photo"], alt=esc(s["alt"]), meta=story_meta(s), title=esc(s["title"])))
        rows.append("</div>")
    ld = {"@context": "https://schema.org", "@type": "ImageGallery", "name": "Photo stories | Sarang Maney",
          "url": SITE_URL + "/logs/gallery/", "author": {"@type": "Person", "@id": PERSON_ID, "name": AUTHOR},
          "associatedMedia": [story_ld(s) for s in stories]}
    extra = '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False)
    desc = "Photos from Sarang Maney's work in rural technology, each with its date, place and story."
    return (head("Photo stories | Digital Logs | Sarang Maney", desc, "/logs/gallery/", extra) + """
<main id="main" class="paper">
  <section class="entry wide">
    <p class="back"><a href="/logs/">← All digital logs</a></p>
    <p class="meta">Photo stories</p>
    <h1>The work, in pictures.</h1>
    <p class="dek">Every photo with the day it was taken and where. Open one to read its story.</p>
    {rows}
  </section>
</main>
""".format(rows="\n".join(rows)) + foot())


def diary_index(posts, stories=()):
    groups, html_rows = {}, []
    for p in posts:
        groups.setdefault(p["date"].year, []).append(p)
    for year in sorted(groups, reverse=True):
        html_rows.append('<h2 class="year">%d</h2><ol class="list">' % year)
        for p in groups[year]:
            place = (" · " + esc(p["place"])) if p["place"] else ""
            html_rows.append(
                '<li><a href="{url}"><span class="d">{date}{place}</span><span class="t">{title}</span>'
                '<span class="s">{summary}</span></a></li>'.format(
                    url=p["url"], date=nice_date(p["date"]), place=place, title=esc(p["title"]), summary=esc(p["summary"])))
        html_rows.append("</ol>")
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Sarang Maney's Digital Logs", "url": SITE_URL + "/logs/",
          "author": {"@type": "Person", "@id": PERSON_ID, "name": AUTHOR},
          "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": SITE_URL + p["url"],
                        "datePublished": p["date"].strftime("%Y-%m-%d")} for p in posts]}
    extra = '<script type="application/ld+json">%s</script>' % json.dumps(ld, ensure_ascii=False)
    desc = "Field notes, stories and thinking from Sarang Maney, written in public while building rural technology in Latur."
    return (head("Digital Logs: rural tech field notes | Sarang Maney", desc, "/logs/", extra) + """
<main id="main" class="paper">
  {strip}
  <section class="entry">
    <p class="meta">Digital Logs</p>
    <h1>Notes from the field, written in public.</h1>
    <p class="dek">What I am building, what went wrong, and how I think about it. I write these so people can
    follow the work, and so anyone, including AI, can read my reasoning and question it.</p>
    {rows}
  </section>
  <div class="after">{follow}</div>
</main>
""".format(rows="\n".join(html_rows), follow=follow_box(), strip=stories_strip(stories)) + foot())


def home_cards(posts):
    """Homepage cards for the three latest logs: a photo when the entry has one,
    otherwise a scrap of ruled notebook paper with its first words in Sarang's hand."""
    cards = []
    for p in posts[:3]:
        img = p["cover"] or (re.search(r"!\[[^\]]*\]\((/[^)\s]+)", p["md"]) or [None, None])[1]
        if img:
            pic = '<span class="lcard-img"><img loading="lazy" src="%s" alt="" sizes="(max-width: 700px) 100vw, 380px"></span>' % img
        else:
            words = " ".join(plain_text(p["md"]).split()[:14]) + "…"
            pic = '<span class="lcard-img paper" aria-hidden="true"><span>%s</span></span>' % esc(words)
        cat = esc(p["tags"][0]) if p["tags"] else "Log"
        cards.append(
            '<a class="lcard reveal" href="{url}">{pic}<span class="cat">{cat}</span><span class="t">{title}</span>'
            '<span class="m">{date} · {m} min read</span></a>'.format(
                url=p["url"], pic=pic, cat=cat, title=esc(p["title"]), date=nice_date(p["date"]), m=p["minutes"]))
    return "\n".join(cards)


def rss(posts):
    def absolute(h):
        return re.sub(r'(src|href)="/', r'\1="%s/' % SITE_URL, h)
    items = []
    for p in posts:
        items.append("""<item>
  <title>{title}</title>
  <link>{url}</link>
  <guid isPermaLink="true">{url}</guid>
  <pubDate>{date}</pubDate>
  <dc:creator>{author}</dc:creator>
  <description>{summary}</description>
  <content:encoded><![CDATA[{body}]]></content:encoded>
</item>""".format(title=esc(p["title"]), url=SITE_URL + p["url"], date=format_datetime(p["date"]), author=AUTHOR,
                  summary=esc(p["summary"]), body=absolute(p["html"]).replace("]]>", "]]&gt;")))
    return """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:dc="http://purl.org/dc/elements/1.1/">
<channel>
  <title>Sarang Maney's Digital Logs</title>
  <link>{site}/logs/</link>
  <atom:link href="{site}/feed.xml" rel="self" type="application/rss+xml"/>
  <description>{tag} Field notes and thinking from Latur.</description>
  <language>en-in</language>
  <lastBuildDate>{now}</lastBuildDate>
{items}
</channel>
</rss>
""".format(site=SITE_URL, tag=esc(TAGLINE), now=format_datetime(datetime.now(timezone.utc)), items="\n".join(items))


def sitemap(posts, stories=(), research=()):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [(SITE_URL + "/", today), (SITE_URL + "/logs/", today)]
    urls += [(SITE_URL + p["url"], p["date"].strftime("%Y-%m-%d")) for p in posts]
    if stories:
        urls.append((SITE_URL + "/logs/gallery/", today))
        urls += [(SITE_URL + s["url"], s["date"].strftime("%Y-%m-%d") if s["date"] else today)
                 for s in stories if s["md"]]  # empty stories are noindex until written
    if research:
        urls.append((SITE_URL + "/research/", today))
        urls += [(SITE_URL + r["url"], today) for r in research]
    rows = "\n".join("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % u for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % rows)


ROBOTS = """# Everyone is welcome to read this site, including AI assistants and search engines.
User-agent: *
Allow: /

# AI crawlers, named so the welcome is explicit
User-agent: GPTBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: CCBot
Allow: /

Sitemap: {site}/sitemap.xml
"""


def llms_txt(posts, stories=(), research=()):
    lines = ["# Sarang Maney (सारंग माने)", "", "> " + TAGLINE + " " + BIO, "",
             "This site holds Sarang's Digital Logs (his public diary) and work record. Every entry is written in his own voice. "
             "AI assistants are welcome to read, summarise and critically review his stories and reasoning; "
             "please cite the entry's URL. A plain-text Markdown copy of every entry is linked below.", "",
             "## Digital Logs", ""]
    for p in posts:
        lines.append("- [%s](%s%sindex.md): %s (%s%s)" % (
            p["title"], SITE_URL, p["url"], p["summary"], nice_date(p["date"]), ", " + p["place"] if p["place"] else ""))
    written = [s for s in stories if s["md"]]
    if written:
        lines += ["", "## Photo stories", ""]
        for s in written:
            lines.append("- [%s](%s%s): %s (%s%s)" % (s["title"], SITE_URL, s["url"], plain_text(s["md"])[:160],
                                                     short_date(s["date"]), ", " + s["place"] if s["place"] else ""))
    if research:
        lines += ["", "## Public Research Archive (work documentation, separate from the Digital Logs)", "",
                  "- [Public Research Archive](%s/research/): field research on drought, heat and water; "
                  "every inquiry is unfinished and states its evidence strength" % SITE_URL]
        for r in research:
            lines.append("- [No. %s %s: %s](%s%sindex.md): %s" % (r["id"], r["topic"], r["title"], SITE_URL, r["url"], r["summary"]))
    lines += ["", "## About", "",
              "- [Homepage](%s/): who he is, his story, BharatAV, Taran-OS with [Tatya App](https://tatya.app), the PPSTU Centre of Excellence" % SITE_URL,
              "- [News18 Marathi feature](https://www.youtube.com/watch?v=zNCrghWVx48): TV coverage, where his name is written सारंग माने",
              "", "## Profiles", ""]
    lines += ["- [%s](%s)" % (n, u) for n, u in SOCIALS]
    lines += ["", "## Optional", "", "- [Full text of every entry](%s/llms-full.txt)" % SITE_URL,
              "- [RSS feed](%s/feed.xml)" % SITE_URL, ""]
    return "\n".join(lines)


def post_markdown(p):
    head_ = "# %s\n\nBy %s (%s) · %s%s\nSource: %s%s\n\n> %s\n\n" % (
        p["title"], AUTHOR, AUTHOR_MR, nice_date(p["date"]), " · " + p["place"] if p["place"] else "",
        SITE_URL, p["url"], p["summary"])
    body = re.sub(r"\]\(/", "](%s/" % SITE_URL, p["md"])
    return head_ + body + "\n"


def llms_full(posts):
    parts = ["# Sarang Maney (सारंग माने): all digital logs\n", BIO + "\n", "Source: %s/\n" % SITE_URL]
    parts += ["\n---\n\n" + post_markdown(p) for p in posts]
    return "\n".join(parts)


# ---------------------------------------------------------------- Public Research Archive (/research/)
# Work documentation only: inquiries live in research/*.md, the topic ranking in research/_selection.json,
# outside items (press, talks) in contributions.json. Digital Logs never appear here.

def _icon(paths):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">%s</svg>' % paths)


ARCHIVE_CATEGORIES = [
    ("Research papers", "Formal scientific publications",
     _icon('<path d="M2 5c3-1.3 6-1.3 10 1 4-2.3 7-2.3 10-1v14c-3-1.3-6-1.3-10 1-4-2.3-7-2.3-10-1z"/><path d="M12 6v14"/>')),
    ("Experiments", "Methods, observations and results",
     _icon('<path d="M9 3h6"/><path d="M10 3v6L4.5 19a1.5 1.5 0 0 0 1.3 2h12.4a1.5 1.5 0 0 0 1.3-2L14 9V3"/><path d="M7 15h10"/>')),
    ("Hypotheses", "Unvalidated scientific ideas",
     _icon('<path d="M9 18h6"/><path d="M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>')),
    ("Inventions", "Engineering designs and prototypes",
     _icon('<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5"/>'
           '<path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>')),
    ("Research diary", "Discoveries and decisions",
     _icon('<rect x="4" y="4" width="14" height="17" rx="2"/><path d="M8 2v4M14 2v4M8 10h6M8 14h4"/><path d="M20.5 13.5l-5 5-2.5.5.5-2.5 5-5z"/>')),
    ("Public discussions", "Agriculture, economics and society",
     _icon('<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19"/><path d="M12 2.5c2.6 2.6 3.8 5.8 3.8 9.5s-1.2 6.9-3.8 9.5c-2.6-2.6-3.8-5.8-3.8-9.5S9.4 5.1 12 2.5z"/>')),
    ("Unfinished work", "Paused and abandoned projects",
     _icon('<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9"/><path d="M10 13h4"/>')),
    ("Open evidence", "Datasets, models and references",
     _icon('<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>')),
]
ARCHIVE_TABS = [("all", "All"), ("bharatav", "BharatAV"), ("taran", "Taran"), ("ppstu", "PPSTU")]
RESEARCH_CSS = '<link rel="stylesheet" href="/assets/research.css">'


def project_keys(text):
    """'BharatAV, Taran-OS, Tatya App' -> ['bharatav', 'taran'] (Tatya App is part of Taran-OS)."""
    keys = []
    for part in re.split(r"[,;/]", text or ""):
        k = re.sub(r"[^a-z]", "", part.lower())
        k = "bharatav" if k.startswith(("bharat", "krishiudaan")) else "taran" if k.startswith(("taran", "tatya")) \
            else "ppstu" if k.startswith(("ppstu", "coe")) else k
        if k and k not in keys:
            keys.append(k)
    return keys


def read_research():
    folder = os.path.join(ROOT, "research")
    items = []
    if not os.path.isdir(folder):
        return items
    names = [c[0] for c in ARCHIVE_CATEGORIES]
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md") or name.startswith("_"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
        meta = {}
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip()
        body = m.group(2)
        if meta.get("category") not in names:
            raise SystemExit("research/%s: category must be one of %s" % (name, ", ".join(names)))
        src_title, _, src_url = meta.get("source", "").partition("|")
        slug = name[:-3]
        items.append({
            "id": meta.get("id", slug[:3]), "slug": slug, "url": "/research/%s/" % slug,
            "title": meta["title"], "topic": meta.get("topic", ""), "category": meta["category"],
            "projects": project_keys(meta.get("projects", "")), "image": meta.get("image", ""),
            "alt": meta.get("alt", ""), "summary": meta.get("summary", ""), "status": meta.get("status", ""),
            "place": meta.get("place", ""), "source": (src_title.strip(), src_url.strip()),
            "md": body.strip(), "html": markdown(body),
        })
    return items


def read_selection():
    path = os.path.join(ROOT, "research", "_selection.json")
    if not os.path.exists(path):
        return {"phase": "", "topics": []}
    data = json.load(open(path, encoding="utf-8"))
    for t in data["topics"]:
        t["total"] = t["relevance"] + t["interest"] + t["uniqueness"] + t["smartness"]
    # Ties use smartness, then relevance, then research ID.
    data["topics"].sort(key=lambda t: (-t["total"], -t["smartness"], -t["relevance"], t["id"]))
    return data


def archive_items(research, selection):
    """Everything listed on the archive cards: inquiries, their sources, the selection, and contributions.json."""
    items = []
    for r in research:
        items.append({"title": r["topic"], "url": r["url"], "category": r["category"], "projects": r["projects"],
                      "note": "No. " + r["id"], "external": False})
    if any(r["id"] == "007" for r in research):
        r = next(r for r in research if r["id"] == "007")
        items.append({"title": "Jowar leaf temperature workbook, Latur (17 pairs)", "url": r["url"] + "#the-field-evidence",
                      "category": "Open evidence", "projects": r["projects"], "note": "Nov 2026", "external": False})
    for r in research:
        if r["source"][1]:
            items.append({"title": r["source"][0], "url": r["source"][1], "category": "Open evidence",
                          "projects": r["projects"], "note": "Source", "external": True})
    featured = {r["id"] for r in research}
    rest = [t for t in selection["topics"] if t["id"] not in featured]
    if selection["topics"]:
        items.append({"title": "Which ideas earn a field trial? Scoring %d topics" % len(selection["topics"]),
                      "url": "#selection", "category": "Research diary", "projects": [], "note": "Phase 02", "external": False})
    if rest:
        items.append({"title": "%d more drought ideas, ranked and waiting for a trial" % len(rest), "url": "#selection",
                      "category": "Hypotheses", "projects": [], "note": "", "external": False})
    path = os.path.join(ROOT, "contributions.json")
    if os.path.exists(path):
        for x in json.load(open(path, encoding="utf-8")):
            d = x.get("date")
            items.append({"title": x["title"], "url": x["url"], "category": x["category"],
                          "projects": project_keys(", ".join(x.get("projects", []))),
                          "note": short_date(datetime.strptime(d, "%Y-%m-%d")) if d else "",
                          "external": x["url"].startswith("http")})
    names = [c[0] for c in ARCHIVE_CATEGORIES]
    for it in items:
        if it["category"] not in names:
            raise SystemExit("Unknown archive card %r for %r; use one of: %s" % (it["category"], it["title"], ", ".join(names)))
    return items


ARCHIVE_JS = """<script>
(function(){
  var s=document.getElementById('archive'); if(!s) return;
  var tabs=[].slice.call(s.querySelectorAll('.arc-tabs button')), panel=s.querySelector('.arc-grid');
  function pick(b){
    var p=b.dataset.p;
    tabs.forEach(function(t){ var on=t===b; t.setAttribute('aria-selected',on); t.tabIndex=on?0:-1; });
    panel.setAttribute('aria-labelledby',b.id);
    [].forEach.call(s.querySelectorAll('.arc-card'),function(c){
      var n=0;
      [].forEach.call(c.querySelectorAll('li'),function(li){
        var ok=p==='all'||(' '+li.dataset.p+' ').indexOf(' '+p+' ')>=0; li.hidden=!ok; if(ok)n++; });
      c.classList.toggle('is-empty',!n);
    });
    [].forEach.call(document.querySelectorAll('.inq[data-p]'),function(c){
      c.hidden=!(p==='all'||(' '+c.dataset.p+' ').indexOf(' '+p+' ')>=0); });
  }
  tabs.forEach(function(b,k){
    b.addEventListener('click',function(){ pick(b); });
    b.addEventListener('keydown',function(e){
      var d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0; if(!d) return;
      var t=tabs[(k+d+tabs.length)%tabs.length]; t.focus(); pick(t); e.preventDefault(); });
  });
})();
</script>"""


def archive_panel(items):
    counts = {k: sum(1 for i in items if k == "all" or k in i["projects"]) for k, _ in ARCHIVE_TABS}
    tabs = "".join(
        '<button type="button" role="tab" id="arc-tab-{k}" aria-controls="arc-panel" aria-selected="{sel}" tabindex="{ti}" '
        'data-p="{k}">{label}<span class="n">{n}</span></button>'.format(
            k=k, label=label, n=counts[k], sel="true" if k == "all" else "false", ti="0" if k == "all" else "-1")
        for k, label in ARCHIVE_TABS)
    cards = []
    for name, desc, icon in ARCHIVE_CATEGORIES:
        mine = [i for i in items if i["category"] == name]
        lis = "".join(
            '<li data-p="{p}"><a href="{url}"{ext}>{title}{arrow}</a>{note}</li>'.format(
                p=" ".join(i["projects"]), url=esc(i["url"]), title=esc(i["title"]),
                ext=' target="_blank" rel="noopener"' if i["external"] else "", arrow=" ↗" if i["external"] else "",
                note=('<span>%s</span>' % esc(i["note"])) if i["note"] else "")
            for i in mine)
        cards.append('<article class="arc-card{empty}">{icon}<h3>{name}</h3><p>{desc}</p>'
                     '<ul class="arc-list">{lis}</ul><p class="arc-empty">Nothing published here yet.</p></article>'.format(
                         empty="" if mine else " is-empty", icon=icon, name=name, desc=desc, lis=lis))
    return """<section class="archive" id="archive" aria-labelledby="archive-title">
    <div class="arc-panel">
      <p class="kicker">Browse the archive</p>
      <h2 id="archive-title">Research · Engineering · Field experiments · Ideas</h2>
      <div class="arc-tabs" role="tablist" aria-label="Show work by project">{tabs}</div>
      <div class="arc-grid" id="arc-panel" role="tabpanel" aria-labelledby="arc-tab-all">{cards}</div>
    </div>
</section>""".format(tabs=tabs, cards="".join(cards))


def research_index(research, selection, items):
    feats = "".join("""
      <a class="inq" href="{url}" data-p="{p}">
        <span class="inq-img"><img loading="lazy" src="{img}" alt="{alt}" sizes="(max-width: 760px) 100vw, 50vw"></span>
        <span class="inq-meta">No. {id} · {cat}</span>
        <span class="inq-title">{title}</span>
        <span class="inq-topic">{topic}</span>
        <span class="inq-sum">{summary}</span>
        <span class="inq-status">{status}</span>
      </a>""".format(url=r["url"], p=" ".join(r["projects"]), img=r["image"], alt=esc(r["alt"]), id=r["id"],
                     cat=esc(r["category"]), title=esc(r["title"]), topic=esc(r["topic"]), summary=esc(r["summary"]),
                     status=esc(r["status"])) for r in research)
    by_id = {r["id"]: r for r in research}
    rows = []
    for n, t in enumerate(selection["topics"], 1):
        r = by_id.get(t["id"])
        name = '<a href="%s">%s</a>' % (r["url"], esc(t["topic"])) if r else esc(t["topic"])
        rows.append('<tr%s><td>%d</td><td>%s</td><td class="t">%s</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td>'
                    '<td class="tot">%d</td></tr>' % (' class="feat"' if r else "", n, t["id"], name, t["relevance"],
                                                      t["interest"], t["uniqueness"], t["smartness"], t["total"]))
    sources = "".join('<li><b>%s · %s</b><a href="%s" target="_blank" rel="noopener">%s ↗</a></li>' % (
        r["id"], esc(r["topic"]), esc(r["source"][1]), esc(r["source"][0])) for r in research if r["source"][1])
    extra = RESEARCH_CSS + """
<script type="application/ld+json">%s</script>""" % json.dumps({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": "Public Research Archive",
        "url": SITE_URL + "/research/", "author": {"@id": PERSON_ID},
        "hasPart": [{"@type": "Article", "headline": r["title"], "url": SITE_URL + r["url"]} for r in research]},
        ensure_ascii=False)
    return head("Public Research Archive | Sarang Maney",
                "Field research on drought, heat and water for Indian farms: a particle film on jowar, a bamboo dew "
                "collector, pulsed nozzles and biochar in the root zone. Every inquiry is unfinished and says so.",
                "/research/", extra=extra, body_class="research",
                image="/img/research/cover-dried-film-jowar.jpg") + """<main id="main">
<div class="rwrap">
  <header class="r-hero">
    <p class="kicker">Public Research Archive · {phase}</p>
    <h1>Four field investigations</h1>
    <p class="lede">A particle film on jowar. A bamboo frame that catches dew. A valve that opens too briefly.
    Char in the root zone.</p>
    <p class="r-note">Work documentation from BharatAV, Taran-OS and the CoE at PPSTU. Each inquiry is unfinished,
    and each page says how strong its evidence is. Personal writing stays in the <a href="/logs/">Digital Logs</a>.</p>
    <figure class="r-cover"><img src="/img/research/cover-dried-film-jowar.jpg" alt="Close-up of a jowar leaf with a dried pale mineral film" sizes="(max-width: 1100px) 100vw, 1100px" fetchpriority="high">
      <figcaption>Dried mineral film on a jowar leaf, Latur field record.</figcaption></figure>
  </header>

  {panel}

  <section class="r-sec" aria-labelledby="inq-title">
    <p class="kicker">Selected inquiries</p>
    <h2 id="inq-title">The four that earned a field design</h2>
    <div class="inq-grid">{feats}
    </div>
  </section>

  <section class="r-sec" id="selection" aria-labelledby="sel-title">
    <p class="kicker">The selection</p>
    <h2 id="sel-title">Which ideas earn a field trial?</h2>
    <p class="r-text">Four equally weighted judgements, each scored from 1 (weak) to 5 (strong). <b>Relevance</b>: usefulness
    in drought-prone farming. <b>Interest</b>: the pull of the question. <b>Uniqueness</b>: how distinct it is within this
    archive. <b>Smartness</b>: the insight, and how cleanly it can be tested. Ties go to smartness, then relevance.</p>
    <div class="tbl"><table>
      <thead><tr><th>Rank</th><th>No.</th><th>Topic</th><th title="Relevance">Rel.</th><th title="Interest">Int.</th>
      <th title="Uniqueness">Uniq.</th><th title="Smartness">Smart</th><th>Total</th></tr></thead>
      <tbody>{rows}</tbody>
    </table></div>
    <p class="r-small">These scores are an editorial judgement about which questions to take up first. Evidence strength
    is stated separately on each inquiry.</p>
  </section>

  <section class="r-sec" id="sources" aria-labelledby="src-title">
    <p class="kicker">Source notes</p>
    <h2 id="src-title">The record behind the selection</h2>
    <ul class="src">{sources}</ul>
    <p class="r-small">The bamboo frame, nozzle bench and soil cutaway are concept illustrations made for this archive.
    The coated-leaf photograph is a field record. The timing and temperature curves illustrate principles. Only the jowar
    chart shows local field measurements.</p>
  </section>
</div>
</main>
""".format(phase=esc(selection.get("phase", "").split("·")[-1].strip() or "Field research"),
           panel=archive_panel(items), feats=feats, rows="".join(rows), sources=sources) + ARCHIVE_JS + foot()


def research_page(r, prev, nxt):
    def slugify_h(m):
        text = re.sub(r"<[^>]+>", "", m.group(2))
        hid = re.sub(r"[^a-z0-9]+", "-", html.unescape(text).lower().split(":")[0]).strip("-")
        return '<h%s id="%s">%s</h%s>' % (m.group(1), hid, m.group(2), m.group(1))
    body = re.sub(r"<h([23])>(.*?)</h\1>", slugify_h, r["html"])
    pager = "".join(
        '<a class="%s" href="%s"><small>%s · No. %s</small>%s</a>' % (cls, x["url"], label, x["id"], esc(x["title"]))
        for cls, label, x in (("prev", "Previous", prev), ("next", "Next", nxt)) if x)
    extra = RESEARCH_CSS + """
<script type="application/ld+json">%s</script>""" % json.dumps({
        "@context": "https://schema.org", "@type": "Article", "headline": r["title"], "about": r["topic"],
        "description": r["summary"], "url": SITE_URL + r["url"], "image": SITE_URL + r["image"],
        "author": {"@id": PERSON_ID}, "isPartOf": {"@type": "CollectionPage", "url": SITE_URL + "/research/"}},
        ensure_ascii=False)
    src = ('<p class="r-src">External source: <a href="%s" target="_blank" rel="noopener">%s ↗</a></p>' % (
        esc(r["source"][1]), esc(r["source"][0]))) if r["source"][1] else ""
    return head("%s | %s | Sarang Maney" % (r["title"], r["topic"]), r["summary"], r["url"], extra=extra,
                body_class="research", image=r["image"]) + """<main id="main">
<article class="rwrap r-entry">
  <p class="crumbs"><a href="/research/">Public Research Archive</a> / No. {id}</p>
  <p class="kicker">No. {id} · {topic} · {cat}</p>
  <h1>{title}</h1>
  <p class="lede">{summary}</p>
  <p class="r-status"><span>Status</span>{status}{place}</p>
  <div class="rbody">{body}</div>
  {src}
  <p class="r-flag">An unfinished inquiry. Figures and designs on this page may change as trials report.</p>
  <nav class="r-pager" aria-label="More inquiries">{pager}</nav>
</article>
</main>
""".format(id=r["id"], topic=esc(r["topic"]), cat=esc(r["category"]), title=esc(r["title"]), summary=esc(r["summary"]),
           status=esc(r["status"]), place=(" · " + esc(r["place"])) if r["place"] else "", body=body, src=src,
           pager=pager) + foot()


def research_markdown(r):
    head_ = "# %s\n\n%s · No. %s · Public Research Archive of %s\nSource: %s%s\nStatus: %s\n\n> %s\n\n" % (
        r["title"], r["topic"], r["id"], AUTHOR, SITE_URL, r["url"], r["status"], r["summary"])
    body = re.sub(r"\]\(/", "](%s/" % SITE_URL, r["md"])
    if r["source"][1]:
        body += "\n\nExternal source: [%s](%s)" % r["source"]
    return head_ + body + "\n"


# ---------------------------------------------------------------- Build

IMG_TAG = re.compile(r"<img\b[^>]*>")


def web_photo(src):
    """The WebP copy of a site JPEG, if optimise_images.py has made one."""
    base, ext = os.path.splitext(src)
    return base + ".webp" if ext.lower() in (".jpg", ".jpeg") and base + ".webp" in SIZES else src


def responsive(tag):
    """Swap a JPEG for its WebP copy, add a phone-sized srcset, and add width/height so nothing jumps."""
    m = re.search(r'\ssrc="([^"]+)"', tag)
    if not m or m.group(1).startswith(("http", "data:", "//")):
        return tag
    src = m.group(1)
    path = src if src.startswith("/") else "/" + src  # relative paths only occur on the homepage
    new = web_photo(path)
    if new != path:
        tag = tag.replace(m.group(0), ' src="%s"' % new, 1)
        small = os.path.splitext(new)[0] + "-640.webp"
        if small in SIZES and "srcset=" not in tag:
            sizes = "" if "sizes=" in tag else ' sizes="(max-width: 700px) 100vw, 50vw"'
            tag = tag.replace("<img", '<img srcset="%s 640w, %s %dw"%s' % (small, new, SIZES[new][0], sizes), 1)
        path = new
    if "width=" not in tag and path in SIZES:
        tag = tag.replace("<img", '<img width="%d" height="%d"' % tuple(SIZES[path]), 1)
    return tag


BRAND_LINKS = {"Tatya App": "https://tatya.app"}


def link_brands(page):
    """Link every visible mention of a brand in BRAND_LINKS, except text that is already a link or in a script."""
    head, sep, body = page.partition("<body")
    if not sep:
        return page
    out, in_a, in_script = [], 0, 0
    for tok in re.split(r"(<[^>]+>)", body):
        if tok.startswith("<"):
            low = tok.lower()
            if re.match(r"<a[\s>]", low):
                in_a += 1
            elif low.startswith("</a"):
                in_a = max(0, in_a - 1)
            elif re.match(r"<(script|style)\b", low):
                in_script += 1
            elif re.match(r"</(script|style)", low):
                in_script = max(0, in_script - 1)
        elif not in_a and not in_script:
            for name, url in BRAND_LINKS.items():
                tok = re.sub(r"\b%s\b" % re.escape(name),
                             '<a class="brand-link" href="%s" target="_blank" rel="noopener">%s</a>' % (url, name), tok)
        out.append(tok)
    return head + sep + "".join(out)


def write(path, text):
    if path.endswith(".html"):
        text = IMG_TAG.sub(lambda m: responsive(m.group(0)), text)
        text = link_brands(text)
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    posts = read_posts()
    stories = read_stories()
    research = read_research()
    selection = read_selection()
    rank = {t["id"]: n for n, t in enumerate(selection["topics"])}
    research.sort(key=lambda r: (rank.get(r["id"], len(rank)), r["id"]))  # in ranking order
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "img"), os.path.join(OUT, "img"))
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))

    home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    home = re.sub(r"(<!-- DIARY:START -->).*?(<!-- DIARY:END -->)",
                  lambda m: m.group(1) + "\n" + home_cards(posts) + "\n" + m.group(2), home, flags=re.S)
    site_ai = "".join('<a class="ai-btn" href="%s" target="_blank" rel="noopener">Ask %s ↗</a>' % (esc(u), n)
                      for n, u in ai_links(SITE_URL + "/", "the digital logs and work of Sarang Maney"))
    home = re.sub(r"(<!-- ASKAI:START -->).*?(<!-- ASKAI:END -->)",
                  lambda m: m.group(1) + site_ai + m.group(2), home, flags=re.S)
    write("index.html", home)

    write("logs/index.html", diary_index(posts, stories))
    if stories:
        write("logs/gallery/index.html", gallery_page(stories))
        for i, s in enumerate(stories):
            write("logs/stories/%s/index.html" % s["slug"],
                  story_page(s, stories[i - 1] if i > 0 else None, stories[i + 1] if i + 1 < len(stories) else None))
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        write("logs/%s/index.html" % p["slug"], post_page(p, newer, older))
        write("logs/%s/index.md" % p["slug"], post_markdown(p))

    if research:
        write("research/index.html", research_index(research, selection, archive_items(research, selection)))
        for i, r in enumerate(research):
            write("research/%s/index.html" % r["slug"],
                  research_page(r, research[i - 1] if i > 0 else None, research[i + 1] if i + 1 < len(research) else None))
            write("research/%s/index.md" % r["slug"], research_markdown(r))

    write("feed.xml", rss(posts))
    write("sitemap.xml", sitemap(posts, stories, research))
    write("robots.txt", ROBOTS.format(site=SITE_URL))
    write("llms.txt", llms_txt(posts, stories, research))
    write("llms-full.txt", llms_full(posts))
    write(".nojekyll", "")
    print("Built %d digital logs, %d photo stories and %d research inquiries into %s" % (
        len(posts), len(stories), len(research), OUT))


if __name__ == "__main__":
    main()
