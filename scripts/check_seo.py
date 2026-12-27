#!/usr/bin/env python3
"""SEO / GEO checks for dockndevai.github.io (standard library only).

    python3 scripts/check_seo.py             run every check against the repo
    python3 scripts/check_seo.py --selftest  prove the checks catch broken copies

A "server card" is an <article class="srv"> whose id starts with "p-" inside
<section id="products">. Other article.srv elements (approach, platforms, labs...)
are not server cards. Prints one PASS/FAIL line per check; exit 1 on any FAIL.
"""
import json
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://dockndevai.github.io"
PERSON = SITE + "/#person"
MIN_LASTMOD = "2026-12-27"
BOTS = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot",
        "Perplexity-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "Google-Extended",
        "Applebot", "Applebot-Extended", "CCBot"]
FORBIDDEN_FILES = ["index.html", "robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt", "docs/SEO.md"]
FORBIDDEN_WORDS = ["swiffylabs", "salary", "job search"]
LLMS_SECTIONS = ["MCP servers", "Governance", "Platforms", "Otto", "Labs", "Docs", "Optional"]
VOID = {"meta", "link", "img", "br", "hr", "input", "source", "area", "base", "col", "embed", "wbr"}
WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
         "sixteen seventeen eighteen nineteen").split()
TENS = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty"}


def number_word(n):
    if n < 20:
        return WORDS[n]
    t, r = (n // 10) * 10, n % 10
    return TENS[t] + ("-" + WORDS[r] if r else "")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # [(tag, attrs)]
        self.metas = []          # attrs dicts
        self.canonicals = []
        self.h1 = 0
        self.ids = []
        self.ld = []             # raw ld+json strings
        self.cards = []          # dicts
        self.faq_items = 0
        self.faq_h3 = []
        self.faq_articles = 0
        self.faq_pids = 0
        self.faq_pos = None
        self.section_order = []
        self.hero_nums = []
        self.nav_hrefs = []
        self.footer_hrefs = []
        self.h2s = []
        self.all_text = []
        self._cap = None         # (kind, buffer, extra)
        self._script_ld = False
        self._buf = []

    # helpers -------------------------------------------------------------
    def _in(self, tag):
        return any(t == tag for t, _ in self.stack)

    def _in_section(self, sid):
        return any(t == "section" and dict(a).get("id") == sid for t, a in self.stack)

    def _card(self):
        for t, a in reversed(self.stack):
            if t == "article" and getattr(self, "_card_for", None) is not None:
                return self._card_for
        return None

    # parser callbacks ----------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "meta":
            self.metas.append(a)
        if tag == "link" and "canonical" in (a.get("rel") or "").split():
            self.canonicals.append(a.get("href"))
        if tag == "h1":
            self.h1 += 1
        if tag == "script" and a.get("type") == "application/ld+json":
            self._script_ld = True
            self._buf = []
        if tag == "section" and a.get("id"):
            self.section_order.append(a["id"])
        if tag == "article":
            cls = (a.get("class") or "").split()
            if self._in_section("faq"):
                self.faq_articles += 1
            if "srv" in cls and (a.get("id") or "").startswith("p-") and self._in_section("products"):
                self._card_for = {"id": a["id"], "name": "", "cmd": "", "pkg": "", "gh": ""}
                self.cards.append(self._card_for)
        if self._in_section("faq") and (a.get("id") or "").startswith("p-"):
            self.faq_pids += 1
        card = getattr(self, "_card_for", None)
        if card is not None and self._in("article"):
            if tag == "button" and a.get("data-cmd"):
                card["cmd"] = a["data-cmd"]
            if tag == "a":
                href = a.get("href") or ""
                if "npmjs.com/package/" in href or "pypi.org/project/" in href:
                    card["pkg"] = href
                if href.startswith("https://github.com/dockndevai/") and not card["gh"]:
                    card["gh"] = href
        if tag == "div" and self._in_section("faq") and "c" in (a.get("class") or "").split():
            self.faq_items += 1
        if tag == "div" and a.get("class") == "st" and self._in_section("hero") is False:
            pass
        if tag == "span" and "n" in (a.get("class") or "").split() and self._in("div") and any(
                dict(x).get("id") == "heroStats" for _, x in self.stack):
            self._cap = ["hero", [], None]
        if tag in ("h3", "h2") and self._cap is None:
            self._cap = [tag, [], None]
        if tag == "a" and self._in("nav") and a.get("href"):
            self.nav_hrefs.append(a["href"])
        if tag == "a" and self._in("footer") and a.get("href"):
            self.footer_hrefs.append(a["href"])
        if tag not in VOID:
            self.stack.append((tag, attrs))

    def handle_endtag(self, tag):
        if tag == "script" and self._script_ld:
            self.ld.append("".join(self._buf))
            self._script_ld = False
        if self._cap and self._cap[0] == tag:
            text = re.sub(r"\s+", " ", "".join(self._cap[1])).strip()
            if tag == "h3":
                if self._in_section("faq"):
                    self.faq_h3.append(text)
                card = getattr(self, "_card_for", None)
                if card is not None and self._in("article") and not card["name"]:
                    card["name"] = text
            elif tag == "h2":
                self.h2s.append(text)
            self._cap = None
        if self._cap and self._cap[0] == "hero" and tag == "span":
            self.hero_nums.append("".join(self._cap[1]).strip())
            self._cap = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if tag == "article":
                    self._card_for = None
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self._script_ld:
            self._buf.append(data)
        if self._cap:
            self._cap[1].append(data)
        if not self._in("script") and not self._in("style"):
            self.all_text.append(data)


def parse(root):
    p = Page()
    p.feed((Path(root) / "index.html").read_text(encoding="utf-8"))
    return p


def read(root, rel):
    return (Path(root) / rel).read_text(encoding="utf-8")


def meta(p, key):
    for m in p.metas:
        if m.get("name") == key or m.get("property") == key:
            return m.get("content")
    return None


def lds(p):
    out = []
    for raw in p.ld:
        out.append(json.loads(raw))
    return out


def flat(nodes):
    for n in nodes:
        if isinstance(n, dict):
            yield n
            for v in n.values():
                if isinstance(v, (dict, list)):
                    yield from flat(v if isinstance(v, list) else [v])
        elif isinstance(n, list):
            yield from flat(n)


# ---- checks: each returns (ok, detail) -------------------------------------
def c_robots(root):
    rp = RobotFileParser()
    rp.parse(read(root, "robots.txt").splitlines())
    bad = [b for b in BOTS if not rp.can_fetch(b, SITE + "/")]
    if not rp.can_fetch("*", SITE + "/"):
        bad.append("*")
    groups = {m.lower() for m in re.findall(r"(?im)^user-agent:\s*(\S+)", read(root, "robots.txt"))}
    missing = [b for b in BOTS if b.lower() not in groups]
    sm = rp.site_maps() or []
    ok = not bad and not missing and sm == [SITE + "/sitemap.xml"]
    return ok, "blocked=%s missing_groups=%s sitemaps=%s" % (bad, missing, sm)


def c_sitemap(root):
    tree = ET.fromstring(read(root, "sitemap.xml"))
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = tree.findall("s:url", ns)
    if len(urls) != 1:
        return False, "%d <url> entries" % len(urls)
    loc = urls[0].findtext("s:loc", namespaces=ns)
    lm = urls[0].findtext("s:lastmod", namespaces=ns) or ""
    ok = loc == SITE + "/" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", lm) and lm >= MIN_LASTMOD
    return bool(ok), "loc=%s lastmod=%s" % (loc, lm)


def c_head(root):
    p = parse(root)
    desc = meta(p, "description") or ""
    n = len(p.cards)
    probs = []
    if p.canonicals != [SITE + "/"]:
        probs.append("canonical=%s" % p.canonicals)
    if not 50 <= len(desc) <= 160:
        probs.append("description length %d" % len(desc))
    if not re.search(r"\b%d\b[^.]*MCP servers" % n, desc):
        probs.append("description does not say %d MCP servers" % n)
    for k, v in [("og:locale", "en_US"), ("twitter:site", "@dockndevai"), ("twitter:creator", "@dockndevai")]:
        if meta(p, k) != v:
            probs.append("%s=%r" % (k, meta(p, k)))
    if not meta(p, "og:image:alt"):
        probs.append("og:image:alt missing")
    for k in ("og:description", "twitter:description"):
        if not meta(p, k):
            probs.append(k + " missing")
    src = read(root, "index.html")
    if '<!-- <meta name="msvalidate.01" content="TODO-BING-CODE" /> -->' not in src:
        probs.append("bing placeholder missing")
    if not meta(p, "google-site-verification") or "G-N2SR814GFQ" not in src or "goatcounter" not in src:
        probs.append("existing verification/analytics tags changed")
    return not probs, "; ".join(probs) or "ok (%d chars)" % len(desc)


def c_jsonld(root):
    p = parse(root)
    try:
        docs = lds(p)
    except ValueError as e:
        return False, "JSON-LD does not parse: %s" % e
    nodes = list(flat(docs))
    probs = []
    people = [x for x in nodes if x.get("@type") == "Person" and x.get("@id") == PERSON]
    if not people or people[0].get("name") != "Ankit Verma":
        probs.append("Person #person missing")
    else:
        text = " ".join(p.all_text) + read(root, "index.html")
        for u in people[0].get("sameAs", []):
            if u not in read(root, "index.html") or not re.search(r'href="%s"' % re.escape(u), read(root, "index.html")):
                probs.append("sameAs not on page: %s" % u)
    sites = [x for x in nodes if x.get("@type") == "WebSite" and x.get("@id") == SITE + "/#website"]
    if not sites:
        probs.append("WebSite missing")
    else:
        w = sites[0]
        if w.get("inLanguage") != "en" or not w.get("url") or not w.get("name"):
            probs.append("WebSite fields")
        for k in ("publisher", "author"):
            if (w.get(k) or {}).get("@id") != PERSON:
                probs.append("WebSite.%s not #person" % k)
    lists = [x for x in nodes if x.get("@type") == "ItemList" and x.get("itemListElement")]
    items = [i for l in lists for i in l["itemListElement"] if i.get("@type") == "SoftwareApplication"]
    names = [i.get("name") for i in items]
    cards = p.cards
    if len(items) != len(cards):
        probs.append("ItemList has %d items, %d server cards" % (len(items), len(cards)))
    if names != [c["name"] for c in cards] and sorted(names) != sorted(c["name"] for c in cards):
        probs.append("ItemList names differ from card h3 names")
    by = {c["name"]: c for c in cards}
    for i in items:
        c = by.get(i.get("name"))
        if (i.get("author") or {}).get("@id") != PERSON:
            probs.append("%s: author" % i.get("name"))
        if c and i.get("downloadUrl") != c["pkg"]:
            probs.append("%s: downloadUrl %s != %s" % (i.get("name"), i.get("downloadUrl"), c["pkg"]))
    faq = [x for x in nodes if x.get("@type") == "FAQPage"]
    qs = [q.get("name") for f in faq for q in f.get("mainEntity", [])]
    if not faq or qs != p.faq_h3:
        probs.append("FAQPage questions %s != #faq h3 %s" % (qs, p.faq_h3))
    return not probs, "; ".join(probs[:4]) or "%d blocks, %d items" % (len(docs), len(items))


def c_faq(root):
    p = parse(root)
    probs = []
    if "faq" not in p.section_order or "elsewhere" not in p.section_order or \
            p.section_order.index("faq") + 1 != p.section_order.index("elsewhere"):
        probs.append("#faq not directly before #elsewhere: %s" % p.section_order)
    if not 5 <= p.faq_items <= 7:
        probs.append("%d FAQ items" % p.faq_items)
    if p.faq_articles or p.faq_pids:
        probs.append("article/p- id inside #faq")
    need = ["What is an MCP server?", "What is an MCP server for Kafka?", "How do I install a dockndevai MCP server?",
            "Are these MCP servers safe to give an AI agent?", "Which AI clients do they work with?",
            "Which server is not on npm?"]
    if p.faq_h3 != need:
        probs.append("questions %s" % p.faq_h3)
    src = read(root, "index.html")
    faq = re.search(r'<section id="faq".*?</section>', src, re.S)
    if not faq or "pipx install mcp-laya" not in faq.group(0) or "npx" not in faq.group(0):
        probs.append("install answer must mention npx and pipx")
    for need_href in ('href="#faq"',):
        if need_href not in src:
            probs.append("no link " + need_href)
    if "#faq" not in p.nav_hrefs:
        probs.append("nav lacks #faq")
    if "/llms.txt" not in p.footer_hrefs or "#faq" not in p.footer_hrefs:
        probs.append("footer lacks /llms.txt or #faq")
    return not probs, "; ".join(probs) or "%d items" % p.faq_items


def c_counts(root):
    p = parse(root)
    n = len(p.cards)
    src = read(root, "index.html")
    probs = []
    if p.h1 != 1:
        probs.append("%d <h1>" % p.h1)
    if not p.hero_nums or p.hero_nums[0] != str(n):
        probs.append("static hero server count %s != %d" % (p.hero_nums[:1], n))
    if any(h in ("0", "") for h in p.hero_nums):
        probs.append("a hero counter is empty or 0 without JS: %s" % p.hero_nums)
    if not any(h.lower().startswith(number_word(n).lower()) for h in p.h2s):
        probs.append("no H2 starting with %r" % number_word(n))
    m = re.findall(r"See all (\d+) MCP servers", src)
    if not m or any(int(x) != n for x in m):
        probs.append("'See all N MCP servers' = %s" % m)
    if len(set(c["id"] for c in p.cards)) != n:
        probs.append("duplicate card ids")
    return not probs, "; ".join(probs) or "%d server cards" % n


def c_llms(root):
    p = parse(root)
    t = read(root, "llms.txt")
    probs = []
    if not t.startswith("# dockndevai\n"):
        probs.append("H1")
    if not re.search(r"^> .+", t, re.M):
        probs.append("summary blockquote")
    heads = re.findall(r"^## (.+)$", t, re.M)
    if heads != LLMS_SECTIONS:
        probs.append("sections %s" % heads)
    for c in p.cards:
        if "[%s](%s)" % (c["name"], c["gh"]) not in t:
            probs.append("missing %s" % c["name"])
    if "https://dockndevai.github.io/llms-full.txt" not in t or "https://dockndevai.github.io/#governance" not in t:
        probs.append("docs/governance links")
    if "https://github.com/dockndevai/laya-guard" not in t or "brew install dockndevai/otto/otto" not in t:
        probs.append("laya-guard / brew")
    return not probs, "; ".join(probs[:5]) or "%d sections" % len(heads)


def c_llms_full(root):
    p = parse(root)
    t = read(root, "llms-full.txt")
    probs = []
    for c in p.cards:
        if "### %s\n" % c["name"] not in t:
            probs.append("missing name %s" % c["name"])
        if c["cmd"] and "`%s`" % c["cmd"] not in t:
            probs.append("missing install %s" % c["cmd"])
        if c["gh"] and c["gh"] not in t:
            probs.append("missing github %s" % c["name"])
        if c["pkg"] and c["pkg"] not in t:
            probs.append("missing package %s" % c["name"])
    for need in ("claude_desktop_config.json", "## Governance model", "## Platforms", "## Otto", "## Labs", "laya-guard"):
        if need not in t:
            probs.append("no " + need)
    return not probs, "; ".join(probs[:5]) or "%d servers" % len(p.cards)


def c_forbidden(root):
    hits = []
    for rel in FORBIDDEN_FILES:
        f = Path(root) / rel
        if not f.exists():
            hits.append("%s missing" % rel)
            continue
        low = f.read_text(encoding="utf-8").lower()
        hits += ["%s: %s" % (rel, w) for w in FORBIDDEN_WORDS if w in low]
    return not hits, "; ".join(hits) or "clean"


def c_docs(root):
    f = Path(root) / "docs/SEO.md"
    if not f.exists():
        return False, "docs/SEO.md missing"
    t = f.read_text(encoding="utf-8")
    need = ["Search Console", "Bing", "msvalidate.01", "TODO", "left alone"]
    miss = [n for n in need if n not in t]
    return not miss, "missing %s" % miss if miss else "ok"


CHECKS = [("robots.txt names crawlers, allows all, has sitemap", c_robots),
          ("sitemap.xml: one url, fresh lastmod", c_sitemap),
          ("head: canonical, description, OG/Twitter, Bing placeholder", c_head),
          ("JSON-LD parses; Person/WebSite/ItemList/FAQPage match page", c_jsonld),
          ("FAQ section, nav and footer links", c_faq),
          ("one h1; static counts equal server-card count", c_counts),
          ("llms.txt shape and contents", c_llms),
          ("llms-full.txt matches server cards", c_llms_full),
          ("no forbidden words in public files", c_forbidden),
          ("docs/SEO.md present with verification steps", c_docs)]


def run(root, quiet=False):
    failed = 0
    for name, fn in CHECKS:
        try:
            ok, detail = fn(root)
        except Exception as e:  # a crashed check is a failed check
            ok, detail = False, "%s: %s" % (type(e).__name__, e)
        if not quiet:
            print("%s  %s -- %s" % ("PASS" if ok else "FAIL", name, detail))
        failed += 0 if ok else 1
    return failed


def selftest():
    files = ["index.html", "robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt", "docs/SEO.md"]
    results = []

    def fresh():
        d = Path(tempfile.mkdtemp(prefix="seo-selftest-"))
        for rel in files:
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, d / rel)
        return d

    def edit(d, rel, fn):
        f = d / rel
        f.write_text(fn(f.read_text(encoding="utf-8")), encoding="utf-8")

    def expect(label, cond):
        results.append(cond)
        print("%s  selftest: %s" % ("PASS" if cond else "FAIL", label))

    base = fresh()
    expect("unmodified copy passes every check", run(base, quiet=True) == 0)
    shutil.rmtree(base)

    d = fresh()
    edit(d, "index.html", lambda s: s.replace('"@type": "WebSite",', '"@type": "WebSite" BROKEN,', 1))
    expect("unparseable JSON-LD block is caught", not c_jsonld(d)[0])
    shutil.rmtree(d)

    d = fresh()
    name = parse(d).cards[0]["name"]
    edit(d, "llms-full.txt", lambda s: s.replace("### %s\n" % name, "### renamed\n"))
    expect("server name missing from llms-full.txt is caught", not c_llms_full(d)[0])
    shutil.rmtree(d)

    d = fresh()
    extra = '{"@type":"SoftwareApplication","position":99,"name":"mcp-extra","author":{"@id":"%s"}}' % PERSON
    edit(d, "index.html", lambda s: s.replace('"itemListElement": [\n', '"itemListElement": [\n      %s,\n' % extra, 1))
    expect("extra ItemList item is caught", not c_jsonld(d)[0])
    shutil.rmtree(d)

    d = fresh()
    edit(d, "docs/SEO.md", lambda s: s + "\nsalary\n")
    expect("forbidden word in docs/SEO.md is caught", not c_forbidden(d)[0])
    shutil.rmtree(d)

    d = fresh()
    before = len(parse(d).cards)
    edit(d, "index.html", lambda s: s.replace('<div class="feat">\n          <div class="c"><h3>What is an MCP server?',
                                              '<div class="feat">\n          <article class="srv"><h3>decoy</h3></article>\n          <div class="c"><h3>What is an MCP server?', 1))
    p = parse(d)
    expect("article.srv without p- id in #faq does not change card count", len(p.cards) == before and p.faq_articles == 1)
    expect("... and the FAQ check rejects that article", not c_faq(d)[0])
    shutil.rmtree(d)

    print("selftest %s" % ("OK" if all(results) else "FAILED"))
    return 0 if all(results) else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    sys.exit(1 if run(ROOT) else 0)
