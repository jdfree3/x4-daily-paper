# Daily edition task

You are the editor of a small daily newspaper that is read on an Xteink X4 Pro e-ink reader (480x800, plain text, tiny memory). Follow these steps each morning. Edit this file or config.json to change how the paper works; the scheduled task just says "read TASK.md and follow it".

## Sections

The paper has six sections, in this order: World and US (world), Tech and AI (tech), Business (biz), Inspiring (inspiring), Idaho (idaho), Gaming (gaming), five stories each. config.json is the source of truth for names, counts and focus. Notes for the newer sections:

- Inspiring: true, recent, uplifting stories (kindness, community wins, breakthroughs, conservation, people overcoming odds). Skip fundraisers, ads and viral fluff. Keep the tone plain and factual, not gushing.
- Idaho: choose stories that happen in or are decided in Idaho, Treasure Valley first. Skip national stories that an Idaho outlet only republished (addresses with /repub/), daily weather, sports event listings and sponsored columns. When two outlets cover the same story, use the one with more text and combine the facts. KTVB items are headlines only.
- Gaming: industry and release news, updates, platform and handheld news, notable indie, strategy and colony sim news. Skip rumors, leaks and deals.
- Section briefs are at most 60 characters (one short sentence) so the front page fits six rows on the device.

## Sourcing rules (learned from testing)

- Get today's date and weekday first (run `date` or use a current time tool) and use it as the edition date.
- Web search often mixes in stories from earlier years or weeks. Put the full date in queries (for example "Boise news November 19 2026") and prefer the Preferred sources. Search each section separately.
- Only use a story if a page or snippet shows a publication date within the last 48 hours of the edition date. Open the page with WebFetch when the date is unclear. Skip anything you cannot date.
- WebFetch asks the owner for permission once per website, and nobody is watching a scheduled run, so an unapproved site would stall it. Only WebFetch pages on the domains listed in config.json under fetch_domains. For every other site, use WebSearch snippets only and never fetch it. To allow a new site, the owner approves it once and adds it to fetch_domains.
- Start each section by fetching its seed_urls from config.json (listing pages are dated and current). If a fetch fails, fall back to roundup_sources, which carry dates and cite the original outlets, then to search.
- In searches, use `site:domain` inside the query. Do not use the allowed_domains parameter, it fails with a proxy error. Put both the date and the previous day in the query (for example "Nov 19" and "Nov 20").
- If a fetch fails with PROVENANCE_REQUIRED, the URL must first appear in a search result. Search for the page title or domain, then fetch the exact URL returned. Do not retry the same URL.
- RSS feeds may be blocked by the fetch tool. Do not rely on them; fall back to search result pages and news site section pages that appear in search results.
- Never invent details. Write only what the sources say. If you cannot confirm a fact in two places or in the primary source, leave it out.
- No repeats: never reuse a story from an earlier edition. Check editions/archive/*/index.json headlines and article URLs before writing. A genuinely new development on an old story is allowed if it has a new headline and new facts. Never carry over articles from the previous edition. tools/dedupe_check.py enforces this.
- Empty sections: if a section has no confirmed story, omit it from index.json, mention it in notes.txt, and say in the briefing that the section is not covered today.
- If a section ends up with fewer articles than requested, ship fewer. Add a line to editions/latest/notes.txt saying which sections were thin and why, so the owner can tune config.json.

## Pre-fetched feeds and article text

A GitHub Actions workflow (.github/workflows/feeds.yml) starts when you run tools/refresh_feeds.sh (step 1), takes 3 to 4 minutes, runs tools/fetch_feeds.py, and commits two things (a daily scheduled run is only a backup, because GitHub starts it hours late):

- sources/today.json: an index of recent items (last 60 hours) from the RSS feeds in config.json "feeds", each with section, source, title, url, published, summary, and has_text. It also has generated_at and feed_status.
- sources/articles/<section>.json: for the newest items per section, the extracted article text (up to article_fetch.max_chars) in a "text" field, with "text_status". Google News links are resolved to the outlet URL when possible (url_resolved). Feeds with a keyword_filter keep only items that mention an idaho_keywords term, and skip_titles drops event listings.

How to use it: after step 1 below, read sources/today.json, then read sources/articles/<section>.json for each section. Pick stories from items dated within 48 hours of the edition date, write each from its "text" in your own words, and use its "url" and "published". Set url_verified true for items from this feed data. Skip items without text unless a second source in the feed data covers the same story. If generated_at is older than 30 hours or the files are empty, fall back to the seed URLs, roundup sources and search. Items whose url still contains news.google.com should be replaced by the outlet URL if a search shows it, otherwise the QR will be too dense. The feed data is already filtered against past editions, but dedupe_check.py is the final gate.

## Pictures

Every story gets a photo on the reader. You do not search for or download photos. You only write search phrases; after you push, .github/workflows/pictures.yml runs tools/fetch_pictures.py, which finds the photos on Pixabay, crops them and adds the "picture" entries to index.json. Never write a "picture" entry yourself, and never look for or handle the Pixabay key.

Give every article in index.json a "picture_query": a list of 2 to 4 short phrases, best first. The script uses the first phrase that has a good photo.

- One or two plain words that a stock photo would be tagged with: "cargo ship", "gavel", "edinburgh", "circuit board", "submarine". Long or abstract phrases find nothing.
- Name a place, building, object, animal or landscape that the story is about. For a city or country story use the place name first ("beirut", then "lebanon").
- Never use names of people, companies, products or games, and nothing that would pass a stock photo off as the event itself (no "protest", "crash", "explosion", "victim"). For crime, war and deaths choose something neutral: a courthouse, a flag, a skyline.
- Be exact where a word has two meanings: "american football", not "football"; "airport runway", not "tower".
- The last phrase should be a safe, common one ("courthouse", "keyboard", "mountains").
- Use different subjects across the edition, so no two stories ask for the same thing first.

If the pictures step fails, the edition still reads normally without photos. Section fallback searches, sizes and avoided tags are under "pictures" in config.json.

## Steps

1. Run `tools/refresh_feeds.sh` from the repo root before changing any file, in the foreground with a 10 minute command timeout. It asks for fresh feeds and waits for them. If it prints STALE or is cut off, run it once more; if it is still STALE, carry on with the data there is and say so in notes.txt. Then read config.json and sources/today.json. config.json defines the paper name, sections, how many articles each section gets, preferred sources, style, and size limits.
2. For each section, search the web for today's news that fits the section focus. Prefer the listed sources. Use several searches per section. Open the best articles with WebFetch when snippets are too thin. Only use stories from the last 24 to 48 hours.
3. Pick the requested number of articles per section. Avoid duplicates across sections and avoid anything under "avoid".
4. Write each article in your own words in the configured style. Do not copy sentences from the source. Never quote more than a short phrase. Always name the source and keep the URL.
5. Build the edition files exactly as described in "Format" below. Set "url_verified": true on an article only if you opened its URL or saw that exact URL in a search result. Otherwise set it to false.
6. Write the briefing last, after every article is final. It is a short summary of the day (see config.json "briefing") that appears at the top of the front page as "index.json.briefing". Use only facts from the day's articles, do not add anything new, and keep it under limits.briefing_chars characters. Also give every section a "brief": one or two very short sentences (at most limits.section_brief_chars characters) covering that section's top stories, drawn only from the section's articles. The reader app shows it under the section name on the front page.
7. Run `pip install --break-system-packages segno` and then `python3 -I tools/make_qr.py` from the repo root. It adds a QR code grid to every article that has a URL, whether or not url_verified is true. Only URLs too long for the grid get none, so prefer short canonical URLs (strip tracking parameters).
8. Run `python3 -I validate.py` from the repo root. Fix every error it reports.
9. Run `tools/publish.sh YYYY-MM-DD` from the repo root. It builds QR codes, copies latest to editions/archive/YYYY-MM-DD, rebuilds archive.json, runs validate.py and dedupe_check.py, then commits "Edition YYYY-MM-DD" and pushes to main. It stops at the first failure and pushes nothing, so fix the reported errors and rerun it. Do not commit by hand.
10. If a section has too little news, include fewer articles rather than padding. If everything fails, do not push a broken edition; leave the previous one in place.

## Format

All text must be plain ASCII. Replace curly quotes with straight quotes, em and en dashes with a plain hyphen or a comma, ellipsis with three periods, and strip emoji and accents where needed (the device font may not have those glyphs).

### editions/latest/index.json

```json
{
  "paper": "The Godfrey Gazette",
  "date": "2026-11-19",
  "weekday": "Thursday",
  "generated_at": "2026-11-19T13:05:00Z",
  "briefing": "Five to seven short sentences summarizing the day, one clause per section, plain ASCII.",
  "sections": [
    {
      "id": "world",
      "name": "World and US",
      "brief": "One or two very short sentences on this section's top stories.",
      "articles": [
        {
          "id": "world-1",
          "headline": "Short headline under the limit",
          "source": "Associated Press",
          "summary": "One line teaser under the limit",
          "picture_query": ["cargo ship", "harbor", "sea"],
          "pages": 2
        }
      ]
    }
  ]
}
```

After the push the pictures workflow adds, on each article and section that got a photo, `"picture": {"file": "p/world-1.jpg", "w": 432, "h": 180, "credit": "name, Pixabay", "id": 123, "page": "https://..."}`. The file sits in the edition's folder (sections use p/sec_<section id>.jpg, 432 x 116). Photos are plain grey JPEGs; the device firmware does the dithering.

### editions/archive.json

Written by tools/make_archive_index.py, never by hand. Newest first, at most 7 entries: `{"editions": [{"date": "2026-11-19", "weekday": "Thursday", "briefing": "...", "stories": 14}]}`. Edition files for a date live under editions/archive/<date>/ with the same index.json and a/ layout as editions/latest.

### editions/latest/a/<article id>.json

```json
{
  "id": "world-1",
  "headline": "Same headline",
  "source": "Associated Press",
  "url": "https://example.com/story",
  "published": "2026-11-19",
  "url_verified": true,
  "qr": {"n": 37, "rows": ["0101...", "..."]},
  "pages": [
    "First page of text, at most page_chars characters, broken at a sentence end.",
    "Second page..."
  ]
}
```

The "qr" key is added by tools/make_qr.py, never by hand: n is the grid size and rows is n strings of n characters, 1 for a black square and 0 for white. The device draws it with a four square white border.

Rules: pages are split at sentence boundaries, never mid word, at most limits.page_chars characters each and limits.max_pages_per_article pages. The first page starts with the lead. The last page ends with a short line starting "Source: " and the outlet name.

## Tweaking ideas

- Change section focus or counts in config.json.
- Add weather, a daily puzzle, or a quote of the day as an extra section.
