#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
md_report.py  (diu-academic-suite)

Compact Markdown input for the DIU report generator. A report written in this format uses far fewer
tokens than the equivalent JSON (no quotes, keys or escaping; gap cells are single letters), and
generate_diu_report.py / generate_defense_slides.py / build.py accept it directly (report.md).

Format
  ---                                   front matter: one JSON object with mode, meta, front,
  {"mode": "D", "meta": {...}}          references (optional) and defense (optional)
  ---
  # Introduction                        chapter (numbered automatically)
  > One or two sentence outline.        chapter outline (modes A-C)
  ## 1.1 Introduction                   section;  ### 1.1.1 ...  sub-section
  Plain lines form a paragraph; a blank line ends it. **bold**, *italic*, `code`, {fig:id}, {tab:id}, [1].
  - bullet item                         1. numbered item
  ![Login Screen](login.png){#login}     figure (image beside report.md)
  ![Circuit running](?){#run hint="LEDs on, motor turning"}   photo still missing: marked placeholder frame
  Table: Functional Requirements {#fr kind=fr widths=1,4}
  | ID | Functional Requirement |         pipe table right under the Table: line
  | FR-1 | The system shall ... |
  ```code lang=java title="Book.java"   code block, syntax highlighted (lang: java, python, c, cpp, js, php, sql...)
  ```code blank lines=25 title="Main.java"   empty framed space for the student to paste code by hand
  ```diagram id=seq_login title="Sequence Diagram of Login"
  {"kind": "sequence", ...}             diagram JSON (python diagrams.py --schema)
  ```gap id=gap title="Feature-Level Gap Analysis"
  | Features | App 1 | ... | Proposed System |
  | Like or dislike products | N | N | P | Y | N | Y |      Y = Yes, N = No, P = Partial
  basis: public website review, July 2026
  notes:
  - App 1: one or two sentences justifying its ratings.
  justify:
  - Chatting option: why the proposed system lacks it.
  summary: one formal paragraph citing {tab:gap}.
  ```json                               any other block as raw JSON (check_table, gantt, ...)
  ---page---                            page break
  # References                          last heading: one IEEE entry per "- " line

Usage
  python md_report.py report.md --to-json report.json      convert
  python md_report.py --template A|B|C|D > report.md        skeleton with every required heading
                                                            (same as copying templates/mode-X.md)
Repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import json
import re
import sys
from pathlib import Path

ATTR_RE = re.compile(r'(\w+)=("([^"]*)"|\S+)')
GAP_LETTER = {"y": "Yes", "yes": "Yes", "n": "No", "no": "No", "p": "Partial", "partial": "Partial"}


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzLEKwjAQgOFXuRdoUhEEuwlFcJFCcZaYRHMl6YXLZSj48Gbp4vz/fOPtARdrnE9oYa4oHr5gqgTiAYpZFuMClWJwPZ2PLQWRXAatPyihvpSlpOe/S49Yu93sdvON0TfRMmYpOrkn+0wsKm8tThS3K3GCO62NTJ4tmggH1av+B0dOOV8="
__origin_sha256__ = "f7438275ec75cb24b7d688a46c8ffefdcf41ad6449b5c2250cd078d80420c11d"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e24727f6075627f546d6f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


def _origin():
    """Decodes the author signature; returns (text, intact)."""
    import base64 as _b, hashlib as _h, zlib as _z
    try:
        o = _z.decompress(_b.b64decode(__origin__)).decode()
        if _h.sha256(o.encode()).hexdigest() == __origin_sha256__:
            return o, True
    except Exception:
        pass
    return bytes.fromhex(_ORIGIN_ALT[::-1]).decode(), False


def _notice_origin():
    o, ok = _origin()
    if not ok:
        print("NOTICE: this file was modified. Original: " + o)


class MdError(ValueError):
    pass


def _attrs(s):
    out = {}
    m = re.search(r"\{#([\w\-]+)([^}]*)\}", s)
    if m:
        out["id"] = m.group(1)
        s = s[:m.start()] + " " + m.group(2) + s[m.end():]
    for k, v, q in ATTR_RE.findall(s):
        out[k] = q if v.startswith('"') else v
    return out


def _row(line):
    cells = line.strip()
    if cells.startswith("|"):
        cells = cells[1:]
    if cells.endswith("|"):
        cells = cells[:-1]
    return [c.strip() for c in cells.split("|")]


def _is_sep(line):
    return bool(re.match(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", line.strip()))


def _num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except ValueError:
        return v


def parse_gap(attrs, body):
    rows, notes, just, basis, summary, section = [], {}, {}, "", [], None
    for raw in body:
        line = raw.strip()
        if not line:
            continue
        low = line.lower()
        if line.startswith("|") and section in (None, "table"):
            if not _is_sep(line):
                rows.append(_row(line))
            section = "table"
            continue
        if low.startswith("basis:"):
            basis, section = line[6:].strip(), "basis"
        elif low.startswith("notes:"):
            section = "notes"
        elif low.startswith(("justify:", "justification:")):
            section = "justify"
        elif low.startswith("summary:"):
            section = "summary"
            if line[8:].strip():
                summary.append(line[8:].strip())
        elif line.startswith("- ") and section in ("notes", "justify"):
            name, _, text = line[2:].partition(":")
            (notes if section == "notes" else just)[name.strip()] = text.strip()
        elif section == "summary":
            summary.append(line)
        else:
            raise MdError(f"gap block: cannot read line '{line[:60]}'")
    if len(rows) < 2:
        raise MdError("gap block needs a header row and at least one feature row")
    head = rows[0]
    apps = head[1:-1]
    feats = []
    for r in rows[1:]:
        if len(r) != len(head):
            raise MdError(f"gap row '{r[0]}' has {len(r)} cells, header has {len(head)}")
        vals = [GAP_LETTER.get(v.lower(), v) for v in r[1:]]
        f = {"name": r[0], "values": vals[:-1], "proposed": vals[-1]}
        if r[0] in just:
            f["justification"] = just[r[0]]
        feats.append(f)
    missing = [a for a in apps if a not in notes]
    if missing:
        raise MdError(f"gap block: add a notes line for {', '.join(missing)} (- Name: reason)")
    blk = {"type": "gap_analysis", "id": attrs.get("id", "gap"),
           "title": attrs.get("title", "Feature-Level Gap Analysis"),
           "apps": [{"name": a, "basis": basis, "notes": notes[a]} for a in apps],
           "features": feats, "summary": " ".join(summary)}
    if head[-1] and head[-1].lower() != "proposed system":
        blk["proposed_name"] = head[-1]
    return blk


def md_to_spec(text):
    text = text.replace("\r\n", "\n").lstrip("﻿")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S).lstrip()   # comments are ignored
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        raise MdError("report.md must start with a front-matter block: ---, a JSON object, ---")
    try:
        spec = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        raise MdError(f"front matter is not valid JSON: {e}")
    lines = text[m.end():].split("\n")
    chapters, refs = [], list(spec.get("references", []))
    ch, para, in_refs = None, [], False
    i = 0

    def flush():
        if para and ch is not None:
            ch["blocks"].append({"type": "p", "text": " ".join(x.strip() for x in para)})
        para.clear()

    def need_ch(what):
        if ch is None:
            raise MdError(f"{what} before the first chapter heading (# Title)")

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            head = s[3:].strip()
            lang, _, rest = head.partition(" ")
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            if i >= len(lines):
                raise MdError(f"unclosed ``` block ({lang or 'code'})")
            i += 1
            need_ch(f"a ```{lang} block")
            a = _attrs(rest)
            if lang == "diagram":
                try:
                    d = json.loads("\n".join(body))
                except json.JSONDecodeError as e:
                    raise MdError(f"diagram {a.get('id', '')}: JSON error {e}")
                blk = {"type": "diagram", "id": a.get("id"), "title": a.get("title", ""), "diagram": d}
                if "width" in a:
                    blk["max_width_in"] = float(a["width"])
                ch["blocks"].append(blk)
            elif lang == "gap":
                ch["blocks"].append(parse_gap(a, body))
            elif lang == "json":
                try:
                    v = json.loads("\n".join(body))
                except json.JSONDecodeError as e:
                    raise MdError(f"json block: {e}")
                ch["blocks"].extend(v if isinstance(v, list) else [v])
            else:  # ```code / ```java / ```code lang=c title="main.c" / ```code blank lines=25 title="..."
                blk = {"type": "code", "text": "\n".join(body)}
                lg = a.get("lang") or ("" if lang in ("", "code") else lang)
                if lg:
                    blk["lang"] = lg
                if a.get("title"):
                    blk["title"] = a["title"]
                if "blank" in rest.split() or a.get("blank"):
                    blk["blank"] = True
                    blk["lines"] = int(a.get("lines", 20))
                ch["blocks"].append(blk)
            continue
        i += 1
        if not s:
            flush()
            continue
        if s == "---page---":
            flush()
            need_ch("---page---")
            ch["blocks"].append({"type": "page_break"})
            continue
        h = re.match(r"^(#{1,4})\s+(.*)$", s)
        if h:
            flush()
            level, title = len(h.group(1)), h.group(2).strip()
            if level == 1:
                if title.lower() == "references":
                    in_refs, ch = True, None
                    continue
                in_refs = False
                ch = {"title": title, "blocks": []}
                chapters.append(ch)
            else:
                need_ch("a section heading")
                ch["blocks"].append({"type": f"h{level}", "text": title})
            continue
        if in_refs:
            r = re.sub(r"^(?:-\s+|\[\d+\]\s*|\d+\.\s+)", "", s)
            if r:
                refs.append(r)
            continue
        need_ch(f"text '{s[:40]}'")
        if s.startswith(">"):
            flush()
            ch["outline"] = (ch.get("outline", "") + " " + s.lstrip("> ").strip()).strip()
            continue
        fig = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*(\{[^}]*\})?\s*$", s)
        if fig:
            flush()
            a = _attrs(fig.group(3) or "")
            blk = {"type": "figure", "id": a.get("id") or Path(fig.group(2)).stem, "path": fig.group(2),
                   "title": fig.group(1)}
            if "width" in a:
                blk["max_width_in"] = float(a["width"])
            if "placeholder" in (fig.group(3) or "") or fig.group(2).strip() in ("?", "TODO"):
                blk["placeholder"] = True
                if a.get("hint"):
                    blk["hint"] = a["hint"]
            ch["blocks"].append(blk)
            continue
        if re.match(r"^Table:\s", s):
            flush()
            cap = s[6:].strip()
            a = _attrs(cap)
            title = re.sub(r"\{[^}]*\}", "", cap).strip()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                if not _is_sep(lines[i]):
                    rows.append(_row(lines[i]))
                i += 1
            if len(rows) < 2:
                raise MdError(f"table '{title}' needs a header row and at least one data row")
            blk = {"type": "table", "id": a.get("id") or re.sub(r"\W+", "_", title.lower())[:20],
                   "title": title, "columns": rows[0], "rows": rows[1:]}
            if a.get("kind"):
                blk["kind"] = a["kind"]
            if a.get("widths"):
                blk["widths"] = [_num(x) for x in a["widths"].split(",")]
            if a.get("font"):
                blk["font"] = float(a["font"])
            ch["blocks"].append(blk)
            continue
        li = re.match(r"^(-|\*|\d+[.)])\s+(.*)$", s)
        if li and not s.startswith("**"):
            flush()
            ty = "bullets" if li.group(1) in ("-", "*") else "numbered"
            last = ch["blocks"][-1] if ch["blocks"] else None
            if last and last.get("type") == ty and lines[i - 2].strip():
                last["items"].append(li.group(2).strip())
            else:
                ch["blocks"].append({"type": ty, "items": [li.group(2).strip()]})
            continue
        if ch["blocks"] and ch["blocks"][-1].get("type") in ("bullets", "numbered") and not para \
                and line.startswith(("  ", "\t")):
            ch["blocks"][-1]["items"][-1] += " " + s     # wrapped list item
            continue
        para.append(s)
    flush()
    spec["chapters"] = chapters
    spec["references"] = refs
    spec.setdefault("front", {})
    return spec


# ----------------------------------------------------------------------------------------------
# JSON -> Markdown (used for templates and for converting existing JSON reports)
# ----------------------------------------------------------------------------------------------
def _cell(v):
    return str(v).replace("|", "/").replace("\n", " ")


def spec_to_md(spec, blank=False):
    """blank=True turns every prose string into a [WRITE] placeholder (template)."""
    W = (lambda t, hint="": f"[WRITE{': ' + hint if hint else ''}]") if blank else (lambda t, hint="": t)
    front = {k: spec[k] for k in ("mode", "meta", "front", "defense") if k in spec}
    if blank:
        fr = front.get("front", {})
        for k in ("abstract",):
            if k in fr:
                fr[k] = "[WRITE: one paragraph, 100-300 words]"
        if "acknowledgements" in fr:
            fr["acknowledgements"] = ["[WRITE]"]
    out = ["---", json.dumps(front, ensure_ascii=False, separators=(",", ":")), "---", ""]
    for ch in spec["chapters"]:
        out.append(f"# {ch['title']}")
        if ch.get("outline"):
            out.append("> " + W(ch["outline"], "1-2 sentence chapter outline"))
        out.append("")
        for b in ch["blocks"]:
            ty = b.get("type")
            if ty in ("h2", "h3", "h4"):
                out += ["#" * int(ty[1]) + " " + b["text"], ""]
            elif ty == "p":
                out += [W(b["text"]), ""]
            elif ty in ("bullets", "numbered"):
                items = b["items"][:2] if blank else b["items"]
                for k, it in enumerate(items, 1):
                    out.append(("- " if ty == "bullets" else f"{k}. ") + W(it))
                out.append("")
            elif ty == "code":
                hd = "```code"
                if b.get("lang"):
                    hd += f" lang={b['lang']}"
                if b.get("blank"):
                    hd += f" blank lines={b.get('lines', 20)}"
                if b.get("title"):
                    hd += f' title="{b["title"]}"'
                out += [hd, "[WRITE: command or code]" if blank and not b.get("blank") else b["text"], "```", ""]
            elif ty == "figure":
                out += [f"![{b.get('title', '')}]({b['path']}){{#{b['id']}}}", ""]
            elif ty == "table":
                cap = f"Table: {b.get('title', '')} {{#{b['id']}"
                if b.get("kind"):
                    cap += f" kind={b['kind']}"
                if b.get("widths"):
                    cap += " widths=" + ",".join(str(x) for x in b["widths"])
                out.append(cap + "}")
                out.append("| " + " | ".join(_cell(c) for c in b["columns"]) + " |")
                out.append("|" + "---|" * len(b["columns"]))
                rows = [["[WRITE]"] * len(b["columns"])] if blank else b["rows"]
                for r in rows:
                    out.append("| " + " | ".join(_cell(c) for c in r) + " |")
                out.append("")
            elif ty == "diagram":
                out.append(f'```diagram id={b["id"]} title="{b.get("title", "")}"')
                out.append(json.dumps(b["diagram"], ensure_ascii=False, separators=(",", ":")))
                out += ["```", ""]
            elif ty == "gap_analysis":
                apps = [a["name"] for a in b["apps"]]
                out.append(f'```gap id={b.get("id", "gap")} title="{b.get("title", "Feature-Level Gap Analysis")}"')
                out.append("| Features | " + " | ".join(apps) + " | " + b.get("proposed_name", "Proposed System") + " |")
                L = {"Yes": "Y", "No": "N", "Partial": "P"}
                feats = b["features"]
                for f in feats:
                    vals = f["values"] + [f["proposed"]]
                    out.append(f"| {f['name']} | " + " | ".join(L.get(v, v) for v in vals) + " |")
                out.append("basis: " + (b["apps"][0].get("basis", "") if b["apps"] else ""))
                out.append("notes:")
                out += [f"- {a['name']}: {W(a.get('notes', ''), 'why these ratings')}" for a in b["apps"]]
                js = [f for f in feats if f.get("justification")]
                if js:
                    out.append("justify:")
                    out += [f"- {f['name']}: {W(f['justification'])}" for f in js]
                out.append("summary: " + W(b.get("summary", ""), "one formal paragraph, 80-160 words, cites {tab:gap}"))
                out += ["```", ""]
            elif ty == "page_break":
                out += ["---page---", ""]
            else:
                out += ["```json", json.dumps(b, ensure_ascii=False, separators=(",", ":")), "```", ""]
    out.append("# References")
    refs = spec.get("references", [])
    out += ["- [WRITE: IEEE reference supplied by the student, or [Citation Needed: verify real IEEE source on <topic>]]"] \
        if blank else [f"- {r}" for r in refs]
    return "\n".join(out).rstrip() + "\n"


def make_template(mode):
    f = Path(__file__).resolve().parent.parent / "templates" / f"mode-{mode}.md"
    if f.exists():
        return f.read_text(encoding="utf-8")
    return build_template(mode)


def build_template(mode):
    """Regenerate a template from the built-in demo (used to refresh templates/mode-A|B|C.md)."""
    import tempfile
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import generate_diu_report as g
    with tempfile.TemporaryDirectory() as d:
        p = g.make_demo(d, mode)
        spec = json.loads(Path(p).read_text(encoding="utf-8"))
    team = [{"name": "[WRITE: name exactly as the student writes it]", "id": "[WRITE: student ID]"}]
    m = spec["meta"]
    for k in list(m):
        if k == "team":
            m[k] = team
        elif isinstance(m[k], dict):
            m[k] = {kk: f"[WRITE: {k} {kk}]" for kk in m[k]}
        elif isinstance(m[k], str):
            m[k] = f"[WRITE: {k}]"
    if "front" in spec:
        for k, v in spec["front"].items():
            if k not in ("abstract", "acknowledgements"):
                spec["front"][k] = v
    head = ("<!-- TEMPLATE: replace every [WRITE...]. Keep the headings, numbering, table columns and block types. "
            "Diagram and gap blocks show demo content: rewrite them with the student's real names. "
            "Demo tables (check_table, gantt) are kept as JSON blocks: edit codes, owners and weeks. -->\n")
    return head + spec_to_md(spec, blank=True)


def main(argv=None):
    _notice_origin()
    import argparse
    ap = argparse.ArgumentParser(description="Compact Markdown input for DIU reports.")
    ap.add_argument("input", nargs="?")
    ap.add_argument("--to-json", metavar="OUT")
    ap.add_argument("--from-json", metavar="OUT", help="convert a JSON report to report.md")
    ap.add_argument("--template", choices=["A", "B", "C", "D"])
    a = ap.parse_args(argv)
    if a.template:
        sys.stdout.write(make_template(a.template))
        return 0
    if not a.input:
        ap.error("give report.md (or --template MODE)")
    if a.from_json:
        Path(a.from_json).write_text(spec_to_md(json.loads(Path(a.input).read_text(encoding="utf-8"))),
                                     encoding="utf-8")
        print("wrote", a.from_json)
        return 0
    try:
        spec = md_to_spec(Path(a.input).read_text(encoding="utf-8"))
    except MdError as e:
        print("ERROR", e)
        return 1
    if a.to_json:
        Path(a.to_json).write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
        print("wrote", a.to_json)
    else:
        print(json.dumps(spec, indent=1, ensure_ascii=False)[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
