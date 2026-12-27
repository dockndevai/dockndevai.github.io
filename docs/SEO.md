# SEO and AI-search (GEO) notes for dockndevai.github.io

Last updated 2026-12-27. Nothing has been registered with any search engine. Everything below is on the site or documented here for you to do.

Check the work at any time with:

```
python3 scripts/check_seo.py            # all checks
python3 scripts/check_seo.py --selftest # proves the checks catch broken copies
python3 scripts/build_llms.py           # regenerate llms.txt / llms-full.txt from index.html
```

The server list on `index.html` is refreshed daily by `.github/workflows/update-servers.yml` (`scripts/build-servers.mjs`). When the number of servers changes, run `build_llms.py`, update the hand-written "22" in the title area, hero, H2 and `description`, and run `check_seo.py`. The check compares every one of those numbers with the number of server cards.

A *server card* is an `<article class="srv">` with an `id` starting `p-` inside `<section id="products">`. There are 22. Other `article.srv` elements (approach, identity, platforms, on-device, labs) are not server cards.

## Audit

| Area | Status | Notes |
|---|---|---|
| Title / meta description | changed | Title was fine. The description was about 400 characters (Google cuts at about 160). It is now 143 characters and says 22 MCP servers. `og:description` and `twitter:description` were already short and factual: left alone. |
| Canonical | was present | One `<link rel="canonical" href="https://dockndevai.github.io/">`. Left alone. |
| Open Graph | added | Existing type, site name, title, description, url, image and size were present. Added `og:locale` and `og:image:alt`. |
| Twitter card | added | `summary_large_image` was present. Added `twitter:site` and `twitter:creator` (`@dockndevai`). |
| sitemap.xml | changed | One URL (the only indexable page: `404.html` is `noindex`, and `google6dc557e3849ea8c6.html` is a verification file). `lastmod` was 2026-09-17, now 2026-12-27. |
| robots.txt | changed | Was `User-agent: *` / `Allow: /` plus the sitemap line. Added explicit `Allow: /` groups for Googlebot, Bingbot, GPTBot, OAI-SearchBot, ChatGPT-User, PerplexityBot, Perplexity-User, ClaudeBot, Claude-SearchBot, Claude-User, Google-Extended, Applebot, Applebot-Extended and CCBot. A comment explains how to opt out of training-only bots. |
| JSON-LD | changed | Was present: ProfilePage with Person, ItemList of 22 SoftwareApplications, Blog. Added `@id` on the Person, a linked `WebSite`, a `FAQPage`, and `author` and `downloadUrl` on every ItemList item. The ItemList is generated, so `scripts/build-servers.mjs` was updated to emit the same fields. The Person `sameAs` was left alone (all URLs are already linked on the page). |
| llms.txt | added | `llms.txt` (short map) and `llms-full.txt` (every server with description, install command, GitHub and package link; governance; platforms; Otto; labs; the Claude config example). |
| Heading structure | changed / left alone | One `<h1>` (index.html:456). Added a visible FAQ section (`#faq`) with an `<h2>` and six `<h3>` questions. Left alone: the four dropdown group labels are `<h4>` (index.html:397-420) and come before the `<h1>` in the source. Making them non-headings touches the dropdown CSS, so it was not done. |
| Internal links | changed | Added an `FAQ` link in the nav and links to `#faq` and `/llms.txt` in the footer. Every server card already has an anchor (`#p-<name>`) linked from the Products menu. |
| Image alt | left alone | The only `<img>` (index.html:751, the confirmation demo GIF) has descriptive alt text and `loading="lazy"`. |
| Hero counters | changed | The four hero numbers were `0` in the HTML and only filled in by JavaScript, so crawlers that do not run JS saw `0 MCP servers`. They now hold the real values (22, 30k+, 40+, 6) in the HTML; the JS count-up still animates them. These figures were already on the page (`data-count`). |
| Speed | left alone | One HTML file with inline CSS and JS. Third-party scripts: Google tag (gtag) and GoatCounter. `og-image.png` is not optimised. Left as is. |
| Mobile | left alone | The viewport meta tag exists and the CSS has mobile rules down to a folding phone. |
| Copy that contradicts mcp-laya | left alone (why) | index.html:546 ("installs with a single `npx` command") and index.html:930 ("Every server is a standard stdio MCP server on npm") are not true for mcp-laya, which installs with `pipx` from PyPI. This task keeps existing card and section text unchanged. The new FAQ, `llms.txt` and `llms-full.txt` state the `pipx` exception. Consider rewording those two sentences. |
| LinkedIn and Hacker News links | left alone (why) | They are already public on the site (nav, hero, footer, "Around the web"). Removing them is your call. |

## Verify the site

### Google Search Console

The site is already verified: `index.html` has the `google-site-verification` meta tag and the repo has `google6dc557e3849ea8c6.html`. Nothing was submitted.

1. Open Search Console and choose the property `https://dockndevai.github.io/`.
2. Sitemaps, then add `sitemap.xml`, then Submit.
3. URL Inspection: paste `https://dockndevai.github.io/`, then Request indexing.
4. After a few days, check Pages for indexing problems and Enhancements for the structured data (FAQ, Breadcrumb-style reports appear if eligible).
5. Also test the page in the Rich Results Test (`search.google.com/test/rich-results`).

### Bing Webmaster Tools

Nothing is registered. Pick one:

- **Import from Google:** sign in at Bing Webmaster Tools, choose Import from Google Search Console, and approve. Sitemaps carry over.
- **Manual:** Add a site, choose the HTML meta tag method, copy the `content` value. In `index.html` find the comment `<!-- <meta name="msvalidate.01" content="TODO-BING-CODE" /> -->`, replace `TODO-BING-CODE` with the code and remove the comment markers. Publish, then press Verify.

Then, in Bing: Sitemaps, submit `https://dockndevai.github.io/sitemap.xml`. Bing also feeds ChatGPT search and Copilot, so this step matters for AI answers.

### AI answer engines

There is no registration. They read `robots.txt`, `sitemap.xml`, `llms.txt` and the page itself. To check, ask ChatGPT, Perplexity, Claude and Gemini questions such as "What MCP servers does dockndevai publish?" a few weeks after indexing.

## Training crawlers

`robots.txt` allows everything. To stay in search and AI answers but opt out of model training, change `Allow: /` to `Disallow: /` for GPTBot, CCBot, Google-Extended and Applebot-Extended only.

## Privacy rule used

No employer, compensation or personal details are added anywhere. Only public handles that are already on the site are used. `scripts/check_seo.py` fails if certain words appear in the public files.

## TODO: facts the site does not hold

- Medium: the page already links `https://medium.com/@dockndev`, but add any other Medium URL only if you want it in `sameAs`.
- Download counts: the page shows `30k+` and per-server figures from the daily job. No other figures were added. Supply exact numbers if you want them in the structured data.
- The brief mentioned 4 more servers than the 22 cards on the site. If they exist, add them to GitHub (the daily job will pick them up) or give their names, descriptions and install commands.
- Bing verification code (see above).
- Per-server pages (for example `/mcp-kafka/`) could help ranking but are a larger content job: not done.
