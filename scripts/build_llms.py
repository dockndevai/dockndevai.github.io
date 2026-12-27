#!/usr/bin/env python3
"""Regenerate llms.txt and llms-full.txt from index.html (standard library only).

The page is refreshed daily by scripts/build-servers.mjs, so the server list can
change. Run `python3 scripts/build_llms.py` after that to keep the two LLM files
in step, then `python3 scripts/check_seo.py` to confirm.
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://dockndevai.github.io"


def text(fragment):
    t = re.sub(r"<[^>]+>", "", fragment)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def section(src, sid):
    m = re.search(r'<section id="%s"[^>]*>(.*?)</section>' % re.escape(sid), src, re.S)
    return m.group(1) if m else ""


def cards(block):
    out = []
    for m in re.finditer(r"<article class=\"srv[^\"]*\"([^>]*)>(.*?)</article>", block, re.S):
        body = m.group(2)
        h3 = re.search(r"<h3>(.*?)</h3>", body, re.S)
        link = re.search(r'<h3><a href="([^"]+)"', body)
        p = re.search(r"<p>(.*?)</p>", body, re.S)
        cmd = re.search(r'data-cmd="([^"]*)"', body)
        npm = re.search(r'href="(https://www\.npmjs\.com/package/[^"]+)"', body)
        pypi = re.search(r'href="(https://pypi\.org/project/[^"]+)"', body)
        idm = re.search(r'id="(p-[^"]+)"', m.group(1))
        out.append({
            "id": idm.group(1) if idm else None,
            "name": text(h3.group(1)) if h3 else "",
            "url": html.unescape(link.group(1)) if link else "",
            "desc": text(p.group(1)) if p else "",
            "cmd": html.unescape(cmd.group(1)) if cmd else "",
            "pkg": html.unescape((npm or pypi).group(1)) if (npm or pypi) else "",
        })
    return out


def main():
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    servers = [c for c in cards(section(src, "products")) if c["id"]]
    n = len(servers)
    by_name = {}
    for sid in ("identity", "platforms", "ondevice", "labs"):
        for c in cards(section(src, sid)):
            by_name.setdefault(c["name"], c)
    gov = []
    for m in re.finditer(r'<div class="c">(.*?)</div>\s*(?=<div class="c">|</div>)', section(src, "governance"), re.S):
        h3 = re.search(r"<h3>(.*?)</h3>", m.group(1), re.S)
        p = re.search(r"<p>(.*?)</p>", m.group(1), re.S)
        if h3 and p:
            gov.append((text(h3.group(1)), text(p.group(1))))
    install = re.search(r'<pre class="block"><code>(.*?)</code></pre>', section(src, "install"), re.S)
    install_txt = html.unescape(install.group(1)).strip() if install else ""

    def line(name, url, desc):
        return "- [%s](%s): %s" % (name, url, desc)

    def pick(names):
        return [by_name[x] for x in names if x in by_name]

    keycloak = pick(["keycloak-configurable-theme", "keycloak-realm-database-router"])
    platforms = pick(["ossian", "ossian-kafka-connect", "spring-llm-gateway", "laya-models", "pi-meeting-assistant"]) + keycloak
    otto = pick(["otto-assist"])
    labs = pick(["percona-pg-lab", "kafka-lifecycle-lab", "clickhouse-lab", "mac-attack"])
    laya_guard = by_name.get("laya-guard")

    L = ["# dockndevai", "",
         "> Open-source, safe-by-default Model Context Protocol (MCP) servers for AI agents that operate real infrastructure "
         "(Kubernetes, Kafka, ClickHouse, Keycloak, Postgres, Azure, OCI and more), built by Ankit Verma. "
         "%d servers on npm and PyPI. Every server starts read-only, with allowlists, delete gating, human approval and a JSON audit log." % n,
         "", "## MCP servers", ""]
    for s in servers:
        L.append(line(s["name"], s["url"], s["desc"]))
    L += ["", "## Governance", "",
          line("Shared policy model", SITE + "/#governance",
               "read-only by default, allowlists and protected resources, delete gating, human-in-the-loop approval, dry-run, JSON audit log, one shared core (mcp-core)."),
          ]
    if laya_guard:
        L.append(line("laya-guard", laya_guard["url"], laya_guard["desc"]))
    L += ["", "## Platforms", ""]
    for c in platforms:
        L.append(line(c["name"], c["url"], c["desc"]))
    L += ["", "## Otto", ""]
    for c in otto:
        L.append(line(c["name"], c["url"], c["desc"]))
    L.append(line("homebrew-otto", "https://github.com/dockndevai/homebrew-otto",
                  "Homebrew tap for Otto. Install with `brew install dockndevai/otto/otto`."))
    L += ["", "## Labs", ""]
    for c in labs:
        L.append(line(c["name"], c["url"], c["desc"]))
    L += ["", "## Docs", "",
          line("llms-full.txt", SITE + "/llms-full.txt", "Full facts for every server: description, exact install command, GitHub and package links."),
          "- Per-client setup (Claude, Cursor, Codex, VS Code, Windsurf) is in each repository's `docs/CLIENTS.md`.",
          "", "## Optional", ""]
    profiles = []
    for m in re.finditer(r'<a class="chip" href="([^"]+)"[^>]*>.*?<span class="t">(.*?)</span>', section(src, "elsewhere"), re.S):
        profiles.append((text(m.group(2)), html.unescape(m.group(1))))
    for name, url in profiles:
        L.append("- [%s](%s)" % (name, url))
    (ROOT / "llms.txt").write_text("\n".join(L) + "\n", encoding="utf-8")

    F = ["# dockndevai: full reference", "",
         "> Open-source, safe-by-default Model Context Protocol (MCP) servers and platforms by Ankit Verma. Site: %s/ . "
         "This file lists every MCP server on the site with its install command and links. Summary: %s/llms.txt" % (SITE, SITE),
         "", "## MCP servers (%d)" % n, ""]
    for s in servers:
        F += ["### %s" % s["name"], "", s["desc"], "",
              "- Install: `%s`" % s["cmd"],
              "- GitHub: %s" % s["url"],
              "- Package: %s" % s["pkg"], ""]
    F += ["## Governance model", "", "Every server shares one policy engine. Over-privileged tools are never advertised to the model; each call is re-checked at runtime.", ""]
    for h, p in gov:
        F.append("- **%s**: %s" % (h, p))
    F += ["", "## Platforms and on-device projects", ""]
    for c in platforms:
        F.append("- **%s** (%s): %s" % (c["name"], c["url"], c["desc"]))
    F += ["", "## Otto", ""]
    for c in otto:
        F.append("- **%s** (%s): %s" % (c["name"], c["url"], c["desc"]))
        if c["cmd"]:
            F.append("  Install: `%s`" % c["cmd"])
    F += ["", "## Labs", ""]
    for c in labs:
        F.append("- **%s** (%s): %s" % (c["name"], c["url"], c["desc"]))
    F += ["", "## Example: Claude Code and claude_desktop_config.json", "", "```", install_txt, "```", "",
          "Per-client setup (Claude, Cursor, Codex, VS Code, Windsurf) is in each repository's `docs/CLIENTS.md`.", ""]
    (ROOT / "llms-full.txt").write_text("\n".join(F), encoding="utf-8")
    print("wrote llms.txt and llms-full.txt for %d servers" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
