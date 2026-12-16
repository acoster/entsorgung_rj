# Entsorgung RJ — Cloudflare Worker

Serves the Rapperswil-Jona waste collection calendar for each district as iCalendar:

```
GET /                    # landing page (German; English at /en/): pick a district, subscribe / download / copy URL
GET /kreis               # address lookup (German; English at /en/kreis): which district is my address in?
GET /1.ics … /8.ics      # Kreis 1 … Kreis 8
GET /2.ics?categories=2,5            # only Kehricht and Papier
GET /2.ics?categories=kehricht,papier  # same, by name
GET /2.ics?repaircafe=1              # add the Repair Café dates
```

`categories` filters the events by waste category (`WasteCategory` in
[`entsorgung_rj/models.py`](../entsorgung_rj/models.py)). It takes comma-separated IDs or
names, may be repeated (`?categories=2&categories=5`), and omitting it (or leaving it empty)
includes all categories. Unknown categories return `400`.

| ID | Name | Category |
|---|---|---|
| 1 | `karton` | Karton |
| 2 | `kehricht` | Kehricht |
| 3 | `gruengut` | Grüngut |
| 4 | `metall` | Metall |
| 5 | `papier` | Papier |

`repaircafe=1` (also `true`, `yes`, `on`) adds the Repair Café dates: Repair Café RJ at
the Kinder- und Jugendzentrum / coredump.ch in Jona (Saturdays 10:00–15:00) and Repair
Café @ OST on the Rapperswil campus (Thursdays 15:00–18:00). They are timed events in
`Europe/Zurich`, the same for every district, and combine with `categories`. The backend
doesn't publish them, so they come from the city's printed calendar and are listed in
[`entsorgung_rj/repair_cafe.py`](../entsorgung_rj/repair_cafe.py); update that list when
the new calendar comes out.

The landing page is a static file, [`public/index.html`](./public/index.html), served
via Workers static assets, alongside [`public/sitemap.xml`](./public/sitemap.xml) and
[`public/robots.txt`](./public/robots.txt). Both pages are a Windows 98 window, built with
[98.css](https://github.com/jdan/98.css) (MIT) and its pixel font, the "MS Sans Serif"
FontStruction by "lou" ([CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)).
Both are self-hosted under [`public/vendor/98/`](./public/vendor/98/), with their licences.
`python -m tools.vendor_98css <98.css checkout>` rebuilds them: it inlines the icons, which
98.css's own build does with Node, and adds the glyphs the pixel font lacks (ä ö ü Ä Ö Ü
« » → ✓). Our own additions are in [`public/site.css`](./public/site.css); the pages share
[`public/site.js`](./public/site.js) (loading `kreise.geojson` and the language switch).
The pages, sitemap and robots.txt hard-code
`https://entsorgung-rappi.coster.li`; change them if you deploy elsewhere. It is delivered from the edge without running the Python Worker;
any path that isn't a file (e.g. `/2.ics`) falls through to the Worker.

Subscribe to e.g. `https://entsorgung-rj.<your-subdomain>.workers.dev/2.ics` in any calendar app.

### Link previews

Each page has Open Graph tags (title, description, URL and a 1200 × 630 image), so links
shared in chat apps and social media show a preview in the page's language. The images in
[`public/og/`](./public/og/) and `public/apple-touch-icon.png` are rendered from
[`tools/og/card.html`](../tools/og/card.html) with `python tools/og/render.py` (needs
Playwright, dev only). Rerun it when the wording on the cards changes. A test checks that
every page's `og:url` matches its canonical URL and that its image exists.

### Languages

Every page has one URL per language, so search engines index both instead of treating
them as duplicates:

| German (also `x-default`) | English |
|---|---|
| `/` (`public/index.html`) | `/en/` (`public/en/index.html`) |
| `/kreis` (`public/kreis.html`) | `/en/kreis` (`public/en/kreis.html`) |

Each page names itself as `rel="canonical"` and links the other language with `hreflang`;
the sitemap lists all four.

- **The German files are the source.** The English ones are generated from them:
  `python -m tools.build_pages`. The generator writes the `STRINGS.en` text from each
  page's script into the HTML and applies the `data-en-*` attributes (title, description,
  canonical URL, links). A test fails if the generated files are out of date, so edit the
  German file and the `STRINGS` table, then rerun the generator.
- **Switching.** The DE/EN links go to the other page and keep `#kreis-<n>`. The choice
  is saved in `localStorage` (`lang`) and later visits go straight to that language. Old
  `?lang=en` links redirect to `/en/`. A first-time visitor whose browser prefers the
  other language gets a "This page is also available in English" hint instead of an
  automatic switch, so crawlers always see the language of the URL.

## Address lookup (`/kreis`)

[`public/kreis.html`](./public/kreis.html) is a second static page. Workers static assets
serve it at `/kreis` (English: `/en/kreis`); `/kreis.html` redirects there. The landing page
links to it, and its result links back to `/#kreis-<n>` (or `/en/#kreis-<n>`), which
preselects that district.

Everything runs in the browser:

1. Address autocomplete comes from the geo.admin.ch SearchServer (free, no key, CORS).
   Results are limited to the city's bounding box and kept only if they carry municipality
   number 3340 and postcode 8640, 8645, 8646 or 8715. 8640 also covers Hurden (SZ).
2. The address is looked up in [`public/kreise.geojson`](./public/kreise.geojson), the
   district polygons. A point within 25 m of a border, or in two districts, gets a warning.

The city publishes the districts only as a PDF map, so the polygons are generated from it
with [`tools/kreise/build_kreise.py`](../tools/kreise/). They are accurate to roughly
10–20 m. See [`tools/kreise/README.md`](../tools/kreise/README.md) to regenerate them for a
new map.

## Caching

All state lives in the `CACHE` KV namespace (logic in
[`entsorgung_rj/calendar_service.py`](../entsorgung_rj/calendar_service.py)):

| Key | Contents | Lifetime |
|---|---|---|
| `identity:<id>` | Upstream identity bound to that district (one per district, registered once) | permanent |
| `regions` | District list, used to validate IDs without calling upstream | 1 day |
| `schedule:<id>` | District name, raw collection items + fetch timestamp | fresh for `CALENDAR_TTL_SECONDS` (default 4 h), kept 7 days as a fallback |

The `.ics` is rendered from `schedule:<id>` on every request, so all category filters for
a district share one cache entry and one upstream fetch.

Upstream traffic per district is therefore roughly 2 requests (`set-region-preference` +
`collection-schedule`) every 4 hours, plus a one-off `register-device`. If upstream fails,
the last cached calendar is served (`X-Calendar-Cache: stale`); with nothing cached it
returns `502`. Unknown districts return `404`.

## Usage statistics

No cookies, no third-party trackers. Two Cloudflare tools cover it:

**Landing page: Cloudflare Web Analytics.** It's cookieless and needs no consent banner.
Enable it in the Cloudflare dashboard under *Analytics & Logs → Web Analytics → Add a site*:

- On a custom domain proxied through Cloudflare, choose automatic setup. No code change is needed.
- On `*.workers.dev`, Cloudflare gives you a JS snippet with a site token. Paste it just
  before `</body>` in [`public/index.html`](./public/index.html).

**Calendar feeds: Workers Analytics Engine.** Every `GET /<id>.ics` writes one data point to
the `entsorgung_rj_feeds` dataset (`FEED_STATS` binding in `wrangler.toml`). It records
the district, category filter, a coarse calendar-client family (`apple`, `google`,
`outlook`, `browser`, …), cache state, HTTP status, and the client's network (ASN and
AS name, from `request.cf`) and country. The ASN mostly separates cloud fetchers (Google
AS15169, Microsoft AS8075, Apple AS714) from devices polling directly over a residential
ISP. It never records IPs or full user agents; see [`entsorgung_rj/feed_stats.py`](../entsorgung_rj/feed_stats.py) for the field
layout. Writes are fire-and-forget, so a failure never affects the feed. Remove the binding
to turn stats off.

Calendar apps re-fetch subscriptions periodically, so requests per day approximate active
subscriptions. Query with the
[SQL API](https://developers.cloudflare.com/analytics/analytics-engine/sql-api/), using an
API token with *Account Analytics: Read*:

```bash
curl "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/analytics_engine/sql" \
  -H "Authorization: Bearer $API_TOKEN" \
  --data "SELECT blob1 AS district, blob2 AS categories, blob3 AS client,
                 SUM(_sample_interval) AS requests
          FROM entsorgung_rj_feeds
          WHERE timestamp > NOW() - INTERVAL '7' DAY AND blob5 = '200'
          GROUP BY district, categories, client
          ORDER BY requests DESC"
```

Which networks and countries the feeds are fetched from (rows written before these fields
existed have empty `blob6`–`blob8`):

```bash
curl "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/analytics_engine/sql" \
  -H "Authorization: Bearer $API_TOKEN" \
  --data "SELECT blob6 AS asn, blob7 AS network, blob8 AS country, blob3 AS client,
                 SUM(_sample_interval) AS requests
          FROM entsorgung_rj_feeds
          WHERE timestamp > NOW() - INTERVAL '7' DAY AND blob6 != ''
          GROUP BY asn, network, country, client
          ORDER BY requests DESC"
```

## Monitoring

[`.github/workflows/monitor.yml`](../.github/workflows/monitor.yml) runs
[`tools/check_instance.py`](../tools/check_instance.py) against the live instance every 6
hours (and on demand from the Actions tab). It fails, and GitHub emails you, when:

- any district feed doesn't load or isn't a valid calendar;
- a page (`/`, `/en/`, `/kreis`, `/en/kreis`) doesn't load or doesn't name itself as canonical;
- `/kreise.geojson` is invalid or misses a district;
- a feed is served from a stale cache (`X-Calendar-Cache: stale`, i.e. the city's backend
  has been failing for longer than the 4-hour refresh);
- a district has no collection in the next 21 days (e.g. the backend's data or format changed);
- the category filter, download name, `400` for unknown categories or `404` for unknown
  districts stop working.

Server errors are retried twice, 20 s apart, so a single upstream blip doesn't alert. The
checker's requests show up in the feed stats as client `monitor`. Run it locally with:

```bash
python -m tools.check_instance https://entsorgung-rappi.coster.li
```

To monitor another deployment, set a repository variable `INSTANCE_URL`. GitHub pauses
scheduled workflows after 60 days without repository activity; it emails a warning first,
and you can re-enable the workflow from the Actions tab.

## Setup

```bash
cd worker
npm install
npx wrangler deploy   # creates the CACHE KV namespace on first deploy
```

Local development: `npx wrangler dev`.

The `[build]` step in `wrangler.toml` copies `../entsorgung_rj` into `src/` before each
`dev`/`deploy`, because Python Workers only bundle modules under the entry's directory.

## Pull request previews

Every pull request can get its own [Worker Preview](https://developers.cloudflare.com/workers/previews/):
an isolated copy of the Worker, its pages and feeds at its own `workers.dev` URL, which
Cloudflare comments on the PR. Previews are configured in the `[previews]` block of
`wrangler.toml`:

- **Separate cache.** `CACHE` points at a preview-only KV namespace, so a branch can't
  overwrite production's cached calendars or backend identities.
- **No statistics.** There is no `FEED_STATS` binding, so preview traffic isn't counted.
- **Shorter cache.** `CALENDAR_TTL_SECONDS` is 15 minutes.
- **Not indexed.** Preview URLs are public, but `workers.dev` Previews send
  `X-Robots-Tag: noindex`. The pages' canonical links point at production.

One-time setup:

1. **Create the preview KV namespace** and put its id into `[[previews.kv_namespaces]]`
   in `wrangler.toml` (replacing `REPLACE_WITH_PREVIEW_KV_ID`):

   ```bash
   cd worker
   npx wrangler kv namespace create entsorgung-rj-preview-cache
   ```

2. **Connect the repository to Workers Builds.** In the Cloudflare dashboard go to
   Workers & Pages → `entsorgung-rj` → Settings → Builds → Connect, and choose
   `acoster/entsorgung_rj`. Then set:

   | Setting | Value |
   |---|---|
   | Production branch | `main` |
   | Root directory | `worker` |
   | Build command | *(empty: the `[build]` step in `wrangler.toml` vendors the library)* |
   | Deploy command | `npx wrangler deploy` |
   | Builds for non-production branches | enabled |
   | Preview command | `npx wrangler preview` |

   With this, **merging to `main` deploys production automatically**; you no longer need to
   run `npx wrangler deploy` by hand.

3. **Turn on Preview URLs** under Settings → Domains & Routes → `workers.dev`. Without this,
   builds report "No Preview URL".

Open a pull request and the Cloudflare bot comments its Preview URL. Up to 100 Previews
are kept per Worker on the Free plan, and the least recently deployed is deleted first.
To delete one by hand, run `npx wrangler preview delete --name <preview-name>`.
