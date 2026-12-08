# sarangmaney.github.io

Sarang Maney's personal site and Digital Logs (a public diary).

## Write a log entry

1. Add a file to `posts/` named `YYYY-MM-DD-short-title.md`, for example `2026-12-20-first-heat-shield-readings.md`.
   You can do this on github.com from your phone: open `posts/`, choose **Add file → Create new file**.
2. Start it with this header, then write below it:

```
---
title: First Heat Shield readings
date: 2026-12-20
place: Latur, Maharashtra
summary: One or two sentences. This shows on the homepage, in the feed and to AI assistants.
tags: field notes, Project Heat Shield
cover: /img/heat-shield-meter.jpg
---
Your text here. Leave an empty line between paragraphs.
```

Only `title` and `date` are required. Add `draft: true` to keep an entry off the site while you work on it.
Write `lang: mr` for an entry in Marathi.

3. Commit. The site rebuilds and goes live in about a minute.

### Formatting you can use

- `## Heading` and `### Smaller heading`
- `**bold**` and `*italic*`
- `[link text](https://example.com)`
- `- item` for a list, `1. item` for a numbered list
- `> A line you want to stand out`
- `![What the photo shows](/img/photo.jpg "Caption under the photo")`. Put photos in `img/`.
- `---` for a dividing line

## What the build makes

`python3 build.py` writes the whole site to `_site/`:

- the homepage, with the three newest entries
- `/logs/` and one page per entry, each with "Ask Claude / ChatGPT / Perplexity" review buttons
- `feed.xml` (RSS, full text) so people can follow
- `sitemap.xml` and `robots.txt` (search engines and AI crawlers are welcome)
- `llms.txt` and `llms-full.txt`, plus `index.md` next to every entry, so AI assistants can read the logs as plain text

## Write a story by email (published every Sunday)

Email yourself. The subject decides what it becomes:

- `Story: <title>`: a photo story. Attach the photo. To write the text for a photo already on the site,
  use its title (for example `Story: Talking about the builder phase`); no photo is needed then.
- `Log: <title>`: a longer Digital Logs entry. A photo is optional and becomes its cover.

Optional first lines: `Date: 18 Sep 2026`, `Place: Pune` and `Topic: Drones`. Then write the story.
Stories are grouped by topic at the top of Digital Logs (Talks & awards, Meetings, Life, Drones, In the field);
a new topic is made only if none of these fits.

Every Sunday at 10:00 a scheduled Claude task (Claude app, "Scheduled") picks up new emails, corrects
spelling and grammar, puts the story in a clear order, and publishes it. It holds back anything that names
suppliers, team members, officials or companies you have not cleared, announces a government system, gives
unverified numbers or an exact location. In Gmail each email gets the label Website/Published or Website/Held.
To fix a held story, reply to the same email with the corrected text and remove the Website/Held label.
The task runs while this Mac is awake and the Claude app is open; otherwise at the next launch.
It writes files with `add_story.py` (see its header).

## Public Research Archive (/research/)

Work documentation lives on its own page, `/research/`, linked from the "Public Research Archive" button in the
Work section. It never lists Digital Logs: personal writing and work documents stay apart.
Pages use plain type only (Inter and Archivo Black), never the handwritten font.

- One inquiry = one Markdown file in `research/`, named `NNN-short-name.md` (NNN = research number).
  Front matter: `id`, `title`, `topic`, `category` (one of the eight cards: Research papers, Experiments,
  Hypotheses, Inventions, Research diary, Public discussions, Unfinished work, Open evidence), `projects`
  (BharatAV, Taran and/or PPSTU; Tatya App counts as Taran), `image`, `alt`, `summary`, `status`, optional
  `place`, `order` (position on the page), optional `featured: no` (listed on its card only, no picture card) and `label` (card text), and `source: Title | https://...` for the outside study it builds on.
- Images go in `img/research/`; run `optimise_images.py` after adding them.
- Outside items (press, talks, papers hosted elsewhere) go in `contributions.json`.
- Keep each page's evidence caveats. Show only figures that trace to a field record; never link private
  chat or document URLs.

## Adding photos

Put the JPEG in `img/` (or `img/stories/`), then run:

    python3 optimise_images.py   # needs Pillow; makes .webp copies and img/_sizes.json
    python3 build.py

The build swaps each JPEG for its WebP copy, adds a phone-sized version and width/height, so pages load
fast and don't jump. The JPEG is kept and used as the share image on social sites.
The default share card is `img/og-sarang-maney.jpg` (1200×630); its source is `backup/og-card-source.html`.

A photo story with no text yet is marked `noindex` and left out of the sitemap. Once you write it, the next
build lets search engines index it.

## Publish

GitHub repository `sarangmaney/sarangmaney.github.io`, then Settings → Pages → Source: **GitHub Actions**.
`.github/workflows/publish.yml` runs `build.py` on every push to `main`.

## Cursive font

Log pages, card titles and accent words are set in **Playwrite IN** (Google Fonts, weight 300), a joined
Indian school cursive chosen as the closest match to Sarang's handwriting. Marathi falls back to Kalam.
Readers can switch a log page to print with the button at the top; the choice is remembered.
The earlier traced font (`assets/fonts/SarangHand.woff`) is no longer loaded; its scripts are in
`font-source/` (local only).
