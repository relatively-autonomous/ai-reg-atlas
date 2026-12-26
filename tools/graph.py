#!/usr/bin/env python3
"""Build the Hyvmind five-node graph release ZIP for the CTL AI Regulation Atlas.

Run from the repository root:  python3 tools/graph.py
It validates the atlas plates and writes:
  data/graph.json           the graph in Hyvmind's public read shape
  build/graph/              the folder tree
  ai-regulation-atlas.zip   the same tree zipped for import into Hyvmind

Hierarchy:
  curation  AI Regulation Atlas (by CTL-SLSNG) (v1)
    swarm   <Jurisdiction> (v1)                  (one per coded plate)
              _attributes.md                     plate identity + members
              <Synthesis field> (v1).md          interp files (plate synthesis)
    location  <Instrument> (v1)                  (one per instrument)
              _attributes.md                     all coded instrument fields
              _sources.md                        source link
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BUILD_DIR = ROOT / "build" / "graph"
ZIP_PATH = ROOT / "ai-regulation-atlas.zip"

CURATION = "AI Regulation Atlas (by CTL-SLSNG) (v1)"
ZIP_NAME = "ai-regulation-atlas.zip"
CREATOR = "ctl-slsng"
CREATED_AT = 0
VERSION = "(v1)"
FORBIDDEN = re.compile(r'[\\/:*?"<>|@\x00-\x1f]')
MULTI_KEYS = {"members"}

PUBLISHER = "Centre for Technology and Law (CTL), Symbiosis Law School, Nagpur"
RELEASE = "v1.0 (2026 cohort)"


def safe_name(name):
    if not name or name != name.strip():
        raise ValueError(f"bad node name: {name!r}")
    if name.startswith("_"):
        raise ValueError(f"name starts with _: {name!r}")
    if FORBIDDEN.search(name):
        raise ValueError(f"name has forbidden character: {name!r}")
    if name in (".", ".."):
        raise ValueError(f"bad node name: {name!r}")
    return name


def sanitize_name(name):
    """Turn an atlas instrument title into a safe Hyvmind node name."""
    s = str(name).strip()
    s = s.replace("/", "-").replace(":", " -")
    s = FORBIDDEN.sub("-", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = s.rstrip(". ")
    return s


def versioned(name):
    s = sanitize_name(name)
    if not s:
        raise ValueError(f"empty name after sanitizing: {name!r}")
    return safe_name(f"{s} {VERSION}")


def attr(key, values):
    if isinstance(values, (str, int, float)):
        values = [values]
    values = [str(v) for v in values]
    if not values:
        raise ValueError(f"empty attribute: {key}")
    return {"key": key, "weightedValues": [{"value": v, "weight": 1} for v in values]}


def _node(kind, node_id, name, parent_id=None, *, attributes=(), sources=(), content=None):
    node = {
        "id": node_id,
        "name": name,
        "type": kind,
    }
    if parent_id is not None:
        node["parentId"] = parent_id
    if kind == "curation":
        pass
    node["attributes"] = list(attributes)
    if kind == "swarm":
        node["tags"] = []
    if content is not None:
        node["content"] = content
    node["sources"] = list(sources)
    node["creator"] = CREATOR
    node["createdAt"] = CREATED_AT
    return node


def _synthesis_interps(plate):
    """(filename stem without version, attributes [(key, value)], body) x5."""
    members = sorted(plate["members"], key=lambda m: m["n"].casefold())
    model = plate["governance_model"]
    why = plate["governance_justification"].strip()
    conv = [c.strip() for c in plate["conv"]]
    gaps = [g.strip() for g in plate["gaps"]]
    assume = plate["assume"].strip()

    numbered = lambda items: "\n".join(f"{i}. {text}" for i, text in enumerate(items, 1))
    return [
        (
            "Governance Model",
            [
                ("kind", "governance_model"),
                ("governance_model", model),
                ("governance_justification", why),
            ],
            f"**Governance model:** {model}\n\n{why}",
        ),
        (
            "Institutional Map",
            [
                ("kind", "institutional_map"),
                ("institutional_map", plate["institutional_map"].strip()),
            ],
            plate["institutional_map"].strip(),
        ),
        (
            "Convergences",
            [
                ("kind", "convergences"),
                ("convergence_1", conv[0]),
                ("convergence_2", conv[1]),
            ],
            numbered(conv),
        ),
        (
            "Gaps",
            [
                ("kind", "gaps"),
                ("gap_1", gaps[0]),
                ("gap_2", gaps[1]),
            ],
            numbered(gaps),
        ),
        (
            "Assumptions and Limitations",
            [
                ("kind", "assumptions"),
                ("assume", assume),
            ],
            assume,
        ),
    ]


def build():
    jurisdictions = json.loads((DATA_DIR / "jurisdictions.json").read_text(encoding="utf-8"))
    jmap = {j["id"]: j for j in jurisdictions}

    graph = {
        "revision": 1,
        "curations": [],
        "swarms": [],
        "locations": [],
        "lawTokens": [],
        "interpretationTokens": [],
        "edges": [],
    }

    graph["curations"].append(
        _node(
            "curation",
            CURATION,
            CURATION,
            attributes=[
                attr("publisher", PUBLISHER),
                attr("release", RELEASE),
            ],
        )
    )

    plates = []
    for path in sorted((DATA_DIR / "plates").glob("*.json")):
        plate = json.loads(path.read_text(encoding="utf-8"))
        jid = plate["plate"]
        if jid not in jmap:
            raise ValueError(f"plate {jid}: not in data/jurisdictions.json")
        plates.append((jmap[jid]["name"].casefold(), path, plate, jmap[jid]))
    plates.sort(key=lambda x: x[0])

    for _, path, plate, jur in plates:
        jid = plate["plate"]
        swarm_name = versioned(jur["name"])
        swarm_id = f"{CURATION}@{swarm_name}"
        members = sorted(plate["members"], key=lambda m: m["n"].casefold())
        swarm_attrs = [
            attr("plateId", jid),
            attr("code", jur["code"]),
            attr("jurisdiction", jur["name"]),
            attr("as_of", plate["as_of"]),
            attr("members", [f"{m['n']} ({m.get('r') or 'Coder'})" for m in members]),
        ]
        graph["swarms"].append(
            _node("swarm", swarm_id, swarm_name, CURATION, attributes=swarm_attrs)
        )

        seen_interps = set()
        for stem, attrs, body in _synthesis_interps(plate):
            iname = versioned(stem)
            if iname in seen_interps:
                raise ValueError(f"duplicate swarm interp name {iname!r}")
            seen_interps.add(iname)
            graph["interpretationTokens"].append(
                _node(
                    "interpEntity",
                    f"{swarm_id}@{iname}",
                    iname,
                    swarm_id,
                    attributes=[attr(k, v) for k, v in attrs],
                    content=body,
                )
            )

        seen_locs = set()
        for inst in plate["instruments"]:
            raw_name = inst["name"]
            loc_name = versioned(raw_name)
            if loc_name in seen_locs:
                raise ValueError(f"{jid}: duplicate location name {loc_name!r}")
            seen_locs.add(loc_name)
            loc_id = f"{swarm_id}@{loc_name}"
            fields = [
                ("instrument", raw_name),
                ("original_title", inst.get("original_title", "")),
                ("year", inst.get("year", "")),
                ("status", inst.get("status", "")),
                ("type", inst.get("type", "")),
                ("actor", inst.get("actor", "")),
                ("systems", inst.get("systems", "")),
                ("ai_defined", inst.get("ai_defined", "")),
                ("trigger", inst.get("trigger", "")),
                ("duties", inst.get("duties", "")),
                ("duty_note", inst.get("duty_note", "")),
                ("risk", inst.get("risk", "")),
                ("tiers", inst.get("tiers", "")),
                ("rights", inst.get("rights", "")),
                ("enf", inst.get("enf", "")),
                ("remedy", inst.get("remedy", "")),
                ("gap", inst.get("gap", "")),
                ("citation", inst.get("citation", "")),
                ("src", inst.get("src", "")),
            ]
            source_name = (inst.get("citation") or raw_name).strip()
            sources = [{"name": source_name, "url": inst["src"]}]
            graph["locations"].append(
                _node(
                    "location",
                    loc_id,
                    loc_name,
                    swarm_id,
                    attributes=[attr(k, v) for k, v in fields],
                    sources=sources,
                )
            )

    return graph


# ---------------------------------------------------------------------------
# Checks, graph.json, tree, zip
# ---------------------------------------------------------------------------

def check_graph(graph):
    ids = set()
    by_type = defaultdict(dict)
    for t in ("curations", "swarms", "locations", "lawTokens", "interpretationTokens"):
        for n in graph[t]:
            if n["id"] in ids:
                raise ValueError(f"duplicate id {n['id']}")
            ids.add(n["id"])
            by_type[t][n["id"]] = n

    for c in graph["curations"]:
        assert c["type"] == "curation" and "parentId" not in c
        safe_name(c["name"])
        assert c["name"].endswith(f" {VERSION}")
    for s in graph["swarms"]:
        assert s["type"] == "swarm" and s["parentId"] in by_type["curations"]
        assert s["id"] == f'{CURATION}@{s["name"]}'
        safe_name(s["name"])
        assert s["name"].endswith(f" {VERSION}")
    for l in graph["locations"]:
        sw = by_type["swarms"][l["parentId"]]
        assert l["type"] == "location" and l["id"] == f'{sw["id"]}@{l["name"]}'
        safe_name(l["name"])
        assert l["name"].endswith(f" {VERSION}")
    for t in graph["lawTokens"]:
        raise AssertionError("v1 has no law tokens")
    for i in graph["interpretationTokens"]:
        parent = by_type["swarms"].get(i["parentId"]) or by_type["locations"].get(i["parentId"])
        assert parent is not None, i["id"]
        assert i["type"] == "interpEntity" and i["id"] == f'{parent["id"]}@{i["name"]}'
        assert i["attributes"], i["id"]
        safe_name(i["name"])
        assert i["name"].endswith(f" {VERSION}")
        assert i["content"].strip(), i["id"]

    for t in ("swarms", "locations", "lawTokens", "interpretationTokens"):
        for n in graph[t]:
            for a in n["attributes"]:
                assert a["key"] and a["weightedValues"]
                for w in a["weightedValues"]:
                    assert set(w) == {"value", "weight"} and isinstance(w["value"], str)

    # Unique names per parent
    for t in ("swarms", "locations", "lawTokens", "interpretationTokens"):
        seen = defaultdict(set)
        for n in graph[t]:
            parent = n.get("parentId")
            assert n["name"] not in seen[parent], (t, parent, n["name"])
            seen[parent].add(n["name"])

    # Each swarm gets exactly the five synthesis interps.
    kinds = defaultdict(list)
    for i in graph["interpretationTokens"]:
        if i["parentId"] in by_type["swarms"]:
            kind = next(a for a in i["attributes"] if a["key"] == "kind")["weightedValues"][0]["value"]
            kinds[i["parentId"]].append(kind)
    for sid in by_type["swarms"]:
        assert sorted(kinds[sid]) == sorted(
            ["governance_model", "institutional_map", "convergences", "gaps", "assumptions"]
        ), (sid, kinds[sid])
    assert not graph["edges"]
    return True


def write_graph(graph):
    (DATA_DIR / "graph.json").write_text(
        json.dumps(graph, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n"
    )


def frontmatter(attrs):
    lines = ["---"]
    for a in attrs:
        vals = [w["value"] for w in a["weightedValues"]]
        if len(vals) == 1 and a["key"] not in MULTI_KEYS:
            lines.append(f"{a['key']}: {json.dumps(vals[0], ensure_ascii=False)}")
        else:
            lines.append(f"{a['key']}: {json.dumps(vals, ensure_ascii=False)}")
    lines.append("---")
    return "\n".join(lines) + "\n"


def write_tree_and_zip(graph):
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    root = BUILD_DIR / CURATION
    root.mkdir(parents=True)

    curation = graph["curations"][0]
    if curation["attributes"]:
        (root / "_attributes.md").write_text(frontmatter(curation["attributes"]), "utf8", newline="\n")

    swarms = {s["id"]: s for s in graph["swarms"]}
    for s in graph["swarms"]:
        (root / s["name"]).mkdir(parents=True)

    interps = defaultdict(list)
    for i in graph["interpretationTokens"]:
        interps[i["parentId"]].append(i)

    for s in graph["swarms"]:
        sw_dir = root / s["name"]
        if s["attributes"]:
            (sw_dir / "_attributes.md").write_text(frontmatter(s["attributes"]), "utf8", newline="\n")
        for i in interps.get(s["id"], []):
            md = frontmatter(i["attributes"]) + "\n" + i["content"].rstrip("\n") + "\n"
            (sw_dir / f'{i["name"]}.md').write_text(md, "utf8", newline="\n")

    locs = {l["id"]: l for l in graph["locations"]}
    for l in graph["locations"]:
        sw = swarms[l["parentId"]]
        d = root / sw["name"] / l["name"]
        d.mkdir(parents=True)
        if l["attributes"]:
            (d / "_attributes.md").write_text(frontmatter(l["attributes"]), "utf8", newline="\n")
        if l["sources"]:
            lines = [f"[{src['name']}]({src['url']})" for src in l["sources"]]
            (d / "_sources.md").write_text("\n".join(lines) + "\n", "utf8", newline="\n")
        for i in interps.get(l["id"], []):
            md = frontmatter(i["attributes"]) + "\n" + i["content"].rstrip("\n") + "\n"
            (d / f'{i["name"]}.md').write_text(md, "utf8", newline="\n")

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for base, dirs, files in os.walk(BUILD_DIR):
            dirs.sort()
            files.sort()
            rel = os.path.relpath(base, BUILD_DIR)
            parts = [] if rel == "." else rel.split(os.sep)
            arc = "/".join(parts) + "/" if parts else ""
            if arc:
                zi = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
                zi.external_attr = 0o40775 << 16
                zf.writestr(zi, b"")
            for f in files:
                zi = zipfile.ZipInfo(arc + f, date_time=(2026, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o100644 << 16
                zf.writestr(zi, open(os.path.join(base, f), "rb").read())
    return root, ZIP_PATH


def sha256(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Local server: /graph.json and /ai-regulation-atlas.zip
# ---------------------------------------------------------------------------

def serve(port=8765):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/graph.json"):
                data = (DATA_DIR / "graph.json").read_bytes()
                ctype = "application/json; charset=utf-8"
            elif path == f"/{ZIP_NAME}":
                data = ZIP_PATH.read_bytes()
                ctype = "application/zip"
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    print(f"Serving /graph.json and /{ZIP_NAME} on http://localhost:{port}/")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serve", action="store_true", help="serve data/graph.json and the zip on localhost")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--check", action="store_true", help="build and validate only; do not write files")
    args = ap.parse_args()

    graph = build()
    check_graph(graph)
    counts = {
        "curations": len(graph["curations"]),
        "swarms": len(graph["swarms"]),
        "locations": len(graph["locations"]),
        "lawTokens": len(graph["lawTokens"]),
        "interpretationTokens": len(graph["interpretationTokens"]),
        "edges": len(graph["edges"]),
    }
    if args.check:
        print("OK", counts)
        return
    write_graph(graph)
    root, zp = write_tree_and_zip(graph)
    print("Built graph:", counts)
    print(f"Tree: {root}")
    print(f"ZIP:  {zp} ({zp.stat().st_size} bytes) sha256 {sha256(zp)}")
    if args.serve:
        serve(args.port)


if __name__ == "__main__":
    main()
