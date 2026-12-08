"""Add a photo story or a digital log entry from text (for example, an email Sarang sent himself).

    python3 add_story.py story --title "Up the hill together" --body-file body.txt \
        [--photo ~/Downloads/IMG_1234.jpg] [--date 2023-06-21] [--place "Pune, Maharashtra"] [--alt "..."] [--topic Drones]
    python3 add_story.py log --title "Why drones need roads" --body-file body.txt [--photo ...] [--date ...]

story: if a photo story with the same title already exists (for example one waiting for its text),
       its text is filled in; otherwise a new story is made, and then --photo is required.
log:   a new Digital Logs entry; an optional photo becomes its cover.

Lines at the top of the body such as "Date: 18 Sep 2026", "Place: Pune" or "Topic: Drones" are read and removed.
Photos are turned upright, resized to at most 1800 px and saved without any camera or GPS data.
Needs Pillow. Prints a JSON line saying what it wrote. Then run optimise_images.py and build.py.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
DATE_FORMATS = ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%b %d %Y", "%B %d %Y")
SIGNOFF = re.compile(r"^(sent from my .*|get outlook for .*|-- ?)$", re.I)


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:60].rstrip("-") or "story"


def parse_date(text):
    text = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text.strip().replace(",", ""))
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    sys.exit("Could not read the date %r; use YYYY-MM-DD or '18 Sep 2026'." % text)


def clean_body(raw):
    """Pull Date:/Place: lines off the top, drop phone sign-offs, keep the paragraphs."""
    meta, lines = {}, raw.replace("\r\n", "\n").strip().split("\n")
    while lines and (re.match(r"^\s*(date|place|where|when|topic)\s*:", lines[0], re.I) or not lines[0].strip()):
        if lines[0].strip():
            k, v = lines[0].split(":", 1)
            meta[{"when": "date", "where": "place"}.get(k.strip().lower(), k.strip().lower())] = v.strip()
        lines.pop(0)
    out = []
    for line in lines:
        if SIGNOFF.match(line.strip()):
            break
        out.append(line.rstrip())
    body = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return meta, body


def exif_date(path):
    try:
        exif = Image.open(path).getexif()
        raw = exif.get_ifd(0x8769).get(36867) or exif.get(306)  # DateTimeOriginal, DateTime
        return datetime.strptime(raw[:10], "%Y:%m:%d").strftime("%Y-%m-%d") if raw else ""
    except Exception:
        return ""


def save_photo(src, dest_rel):
    """Upright, at most 1800 px, JPEG, no EXIF/GPS. HEIC goes through macOS sips first."""
    src = os.path.expanduser(src)
    tmp = None
    if src.lower().endswith((".heic", ".heif")):
        tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False).name
        subprocess.run(["sips", "-s", "format", "jpeg", src, "--out", tmp], check=True, capture_output=True)
        src = tmp
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((1800, 1800), Image.LANCZOS)
    dest = os.path.join(ROOT, dest_rel.lstrip("/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    im.save(dest, "JPEG", quality=86, optimize=True, progressive=True)  # no exif= argument: metadata dropped
    if tmp:
        os.unlink(tmp)
    return dest_rel


def read_front(path):
    text = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    return (m.group(1), m.group(2)) if m else ("", text)


def set_field(front, key, value):
    if re.search(r"^%s:.*$" % key, front, re.M):
        return re.sub(r"^%s:.*$" % key, "%s: %s" % (key, value), front, count=1, flags=re.M)
    return front + "\n%s: %s" % (key, value)


def unique(path):
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.exists(path):
        path = "%s-%d%s" % (base, n, ext)
        n += 1
    return path


def add_story(a, meta, body):
    folder = os.path.join(ROOT, "stories")
    want = re.sub(r"\W+", " ", a.title.lower()).strip()
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md") or name.startswith("_"):
            continue
        front, old = read_front(os.path.join(folder, name))
        t = re.search(r"^title:[ \t]*(.*)$", front, re.M)
        if t and re.sub(r"\W+", " ", t.group(1).lower()).strip() == want:
            if a.date and not re.search(r"^date:[ \t]*\S", front, re.M):
                front = set_field(front, "date", a.date)
            if a.place and not re.search(r"^place:[ \t]*\S", front, re.M):
                front = set_field(front, "place", a.place)
            if a.topic and not re.search(r"^topic:[ \t]*\S", front, re.M):
                front = set_field(front, "topic", a.topic)
            if a.photo:
                ph = re.search(r"^photo:[ \t]*(\S+)", front, re.M).group(1)
                save_photo(a.photo, ph)
            open(os.path.join(folder, name), "w", encoding="utf-8").write("---\n%s\n---\n%s\n" % (front.strip("\n"), body))
            return {"action": "filled existing story", "file": "stories/" + name, "had_text": bool(old.strip())}
    if not a.photo:
        sys.exit("No photo story is titled %r, and a new story needs a photo (--photo)." % a.title)
    date = a.date or exif_date(os.path.expanduser(a.photo))
    slug = slugify(a.title)
    photo = save_photo(a.photo, unique(os.path.join("img/stories", slug + ".jpg")).replace(os.sep, "/"))
    path = unique(os.path.join(folder, "%s-%s.md" % (date or "undated", slug)))
    front = "title: %s\ndate: %s\nplace: %s\ntopic: %s\nphoto: /%s\nalt: %s" % (a.title, date, a.place or "", a.topic or "Moments", photo.lstrip("/"),
                                                                 a.alt or "Photo: " + a.title)
    open(path, "w", encoding="utf-8").write("---\n%s\n---\n%s\n" % (front, body))
    return {"action": "new story", "file": os.path.relpath(path, ROOT), "photo": "/" + photo.lstrip("/"), "date": date}


def add_log(a, meta, body):
    date = a.date or datetime.now().strftime("%Y-%m-%d")
    slug = slugify(a.title)
    folder = os.path.join(ROOT, "posts")
    n = 1 + sum(1 for f in os.listdir(folder) if f.startswith(date))
    lines = ["title: %s" % a.title, "date: %s" % date]
    if a.place:
        lines.append("place: %s" % a.place)
    if a.summary:
        lines.append("summary: %s" % a.summary)
    if a.tags:
        lines.append("tags: %s" % a.tags)
    if a.archive:
        lines.append("archive: %s" % a.archive)
    if a.projects:
        lines.append("projects: %s" % a.projects)
    if a.photo:
        lines.append("cover: /" + save_photo(a.photo, "img/logs/%s.jpg" % slug).lstrip("/"))
    path = unique(os.path.join(folder, "%s-%d-%s.md" % (date, n, slug)))
    open(path, "w", encoding="utf-8").write("---\n%s\n---\n%s\n" % ("\n".join(lines), body))
    return {"action": "new log", "file": os.path.relpath(path, ROOT), "url": "/logs/%s/" % slug}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=["story", "log"])
    p.add_argument("--title", required=True)
    p.add_argument("--body-file", required=True)
    p.add_argument("--photo")
    p.add_argument("--date")
    p.add_argument("--place")
    p.add_argument("--alt")
    p.add_argument("--summary")
    p.add_argument("--tags")
    p.add_argument("--topic", help="story topic, e.g. Drones; reuse an existing one when it fits")
    p.add_argument("--archive", help="log only: research archive card, e.g. Experiments or Research diary")
    p.add_argument("--projects", help="log only: BharatAV, Taran and/or PPSTU, comma separated")
    a = p.parse_args()
    meta, body = clean_body(open(os.path.expanduser(a.body_file), encoding="utf-8").read())
    a.date = parse_date(a.date or meta.get("date")) if (a.date or meta.get("date")) else ""
    a.place = a.place or meta.get("place", "")
    a.topic = a.topic or meta.get("topic", "")
    if not body:
        sys.exit("The body is empty; nothing to add.")
    print(json.dumps(add_story(a, meta, body) if a.kind == "story" else add_log(a, meta, body)))


if __name__ == "__main__":
    main()
