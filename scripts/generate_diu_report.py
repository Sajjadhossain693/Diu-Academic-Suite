#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_diu_report.py  (diu-academic-suite)

Builds a Daffodil International University (DIU) report as a .docx file from a
structured JSON specification, after running the Zero-Error QA gate.

Modes
  A  FYDP / Thesis report            (6 chapters, Approval page)
  B  Major Lab Project report        (6 chapters, lab cover + lab declaration)
  C  Mini Lab Project report         (5 chapters, CO/PO page, no abstract)
  D  Industry Activity Report        (6 chapters: Introduction, Feature Overview, Technical Deep Dive,
                                      Fundamentals Connection, Trade-offs and Design Decisions, What We Learned
                                      + Conclusion; cover modelled on the DIU industry activity report)

Every mode can embed generated diagrams ("type": "diagram", rendered by diagrams.py): context/DFD,
module graph, component, sequence, activity/workflow, state machine, validation gate (e.g. PoA
validity gate), ERD, class, use case, research foundation and data/analytics charts.

Usage
  python generate_diu_report.py --input report.json --output report.docx
  python generate_diu_report.py --input report.json --check-only
  python generate_diu_report.py --input report.json --output report.docx --autofix
  python generate_diu_report.py --demo demo_out --mode C      # self-test with synthetic data
  python generate_diu_report.py --schema                       # print the JSON contract

Dependencies: python-docx, Pillow, matplotlib (diagrams). Optional: LibreOffice (soffice) + pdftotext
for exact page numbers inside the Table of Contents / List of Figures / Tables.
Repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
from difflib import SequenceMatcher
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageOps

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------
FONT = "Times New Roman"
PAGE_W_IN, PAGE_H_IN = 8.2677, 11.6929  # A4
LEFT_IN, OTHER_IN = 1.5, 1.0
TEXT_W = PAGE_W_IN - LEFT_IN - OTHER_IN
UNI = "Daffodil International University"
DEPT = "Department of Computer Science and Engineering"
HEADER_FILL = "D9E2F3"
GAP_FILL = {"yes": "00B050", "no": "FF0000", "partial": "FFC000"}   # DIU gap-table colours
GAP_TEXT = {"yes": "FFFFFF", "no": "FFFFFF", "partial": "000000"}
GAP_ALLOWED = ("Yes", "No", "Partial")
FOOTER_DEFAULT = "\u00a9 Daffodil International University"
GANTT_FILL = "8EA9DB"
CHECK = "\u2713"
SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_LOGO = SKILL_DIR / "assets" / "diu-logo.png"

REQ_AB = ["1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "2.1", "2.2", "2.2.1", "2.3", "2.4",
          "3.1", "3.1.1", "3.1.2", "3.1.3", "3.1.4", "3.1.5", "3.2", "3.3", "3.4", "3.5",
          "4.1", "4.2", "4.3", "4.4", "5.1", "5.1.1", "5.1.2", "5.1.3", "5.2", "5.2.1",
          "5.2.2", "5.2.3", "5.2.4", "5.3", "5.4", "5.4.1", "5.4.2", "5.5", "6.1", "6.2", "6.3"]
REQ_C = ["1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "2.1", "2.1.1", "2.1.2", "2.1.3", "2.2",
         "3.1", "3.2", "3.3", "4.1", "4.1.1", "4.1.2", "4.1.3", "4.1.4", "4.2", "4.3",
         "4.3.1", "4.3.2", "4.3.3", "5.1", "5.2", "5.3"]
REQ_D = ["3.1", "3.2", "3.3", "3.4", "3.5", "4.1", "4.2", "4.3", "5.1", "5.2", "5.3", "5.4"]
REQUIRED_HEADINGS = {"A": REQ_AB, "B": REQ_AB, "C": REQ_C, "D": REQ_D}
N_CHAPTERS = {"A": 6, "B": 6, "C": 5, "D": 6}
# Mode D (Industry Activity Report): chapter title -> keywords that must appear in it
D_CHAPTERS = [("Introduction", ("introduction",)),
              ("Feature Overview", ("overview", "feature")),
              ("Technical Deep Dive", ("technical", "deep dive", "internal")),
              ("<Course> Fundamentals Connection", ("connection", "fundamental", "concept")),
              ("Trade-offs and Design Decisions", ("trade", "design decision")),
              ("What We Learned", ("learn",))]
D_MIN_WORDS = 2000          # the DIU sample runs to about 2,600 words of body text
D_MIN_SECTION_WORDS = 60
REQUIRED_KINDS = {
    "A": ["literature", "gap", "fr", "nfr", "gantt", "test", "budget", "ep", "kp", "ea"],
    "B": ["literature", "gap", "fr", "nfr", "gantt", "test", "budget", "ep", "kp", "ea"],
    "C": ["team", "budget", "po", "ep", "ea"],
    "D": [],
}
MODE_NAMES = {"A": "Final Year Design Project Report", "B": "Lab Project Report", "C": "Mini Lab Project Report",
              "D": "Industry Activity Report"}
# diagram kinds a strong report normally carries (QA suggests the missing ones)
RECOMMENDED_DIAGRAMS = {
    "A": ["context", "usecase", "activity", "sequence", "erd", "component", "research"],
    "B": ["context", "usecase", "activity", "sequence", "erd", "component"],
    "C": ["activity", "class", "sequence"],
    "D": ["activity", "sequence", "component", "class"],
}
FRONT_HEADINGS = {
    "A": ["APPROVAL", "DECLARATION", "ACKNOWLEDGEMENTS", "ABSTRACT"],
    "B": ["DECLARATION", "ACKNOWLEDGEMENTS", "ABSTRACT"],
    "C": ["DECLARATION", "COURSE & PROGRAM OUTCOME"],
    "D": [],
}


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzLEKwjAQgOFXuRdoUhEEuwlFcBGhOJeYns1J0wuXy1Dw4c3Sxfn/+frbEy7eTRjJw1BIEb7gigaWDrL7fNwUOGdH6+l8rCmoptxZO5OG8jKeox3+LttTaXaz2c03LVhFL5Q02xlXFKc4TlRGwcSiJm11e/CyXVki3HmteETx5BY4mNa0P7MkPXo="
__origin_sha256__ = "463ee35d1d2e480275f3db37877e927a64c5e12fe0cb40935c75e4b6c273045c"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e24727f6075627f5579646f55647162756e65676f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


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


def front_headings(spec):
    """Front-matter headings that appear in the TOC, in order."""
    mode = spec["mode"]
    if mode in ("A", "B"):
        h = list(FRONT_HEADINGS[mode])
        if has_co(spec):  # lab or FYDP course outline given: CO page after the declaration
            h.insert(h.index("DECLARATION") + 1, "COURSE & PROGRAM OUTCOME")
        return h
    if mode != "D":
        return FRONT_HEADINGS[mode]
    fr = spec.get("front", {})
    out = []
    if fr.get("acknowledgements"):
        out.append("ACKNOWLEDGEMENTS")
    if fr.get("abstract"):
        out.append("ABSTRACT")
    return out


def first_front_marker(spec):
    fh = front_headings(spec)
    return fh[0] if fh else "Table of Contents"
EP_LABELS = ["Depth of Knowledge", "Range of Conflicting Requirements", "Depth of Analysis",
             "Familiarity of Issues", "Extent of Applicable Codes",
             "Extent of Stakeholder Involvement", "Interdependence"]
KP_LABELS = ["Natural Sciences", "Mathematics", "Engineering Fundamentals",
             "Specialist Knowledge", "Engineering Design", "Engineering Practice",
             "Comprehension", "Research Literature"]
EA_LABELS = ["Range of Resources", "Level of Interaction", "Innovation",
             "Consequences for Society and Environment", "Familiarity"]
CHECK_SPECS = {
    "ep": [(f"EP{i+1}", l) for i, l in enumerate(EP_LABELS)],
    "kp": [(f"K{i+1}", l) for i, l in enumerate(KP_LABELS)],
    "ea": [(f"EA{i+1}", l) for i, l in enumerate(EA_LABELS)],
}
REF_RE = re.compile(r"\{(fig|tab):([A-Za-z0-9_\-]+)\}")

SCHEMA_TEXT = """
JSON contract (all strings are plain text; **bold**, *italic*, `code` markers allowed in prose)
{
  "mode": "A" | "B" | "C" | "D",
  "meta": {
    "title": "...", "date": "August 15, 2026",
    "team": [{"name": "...", "id": "251-15-000"}],
    "supervisor": {"name": "...", "designation": "Lecturer"},
    "co_supervisor": {"name": "...", "designation": "..."} | null,
    "course_code": "CSE213", "course_title": "Object Oriented Programming Lab",   (modes B, C)
    "presentation_date": "26-01-2026",                                        (mode A)
    "examiners": [{"role": "Board Chairman", "name": "...", "designation": "..."}],   (optional)
    "field": "child-safety software systems",                                   (optional, for acknowledgements)
    "logo": "path/to/logo.png",                                                 (optional)
    "footer_text": "\u00a9 Daffodil International University",                   (optional; italic, left)
    "report_label": "Industry Activity Report",                                 (mode D; this is the default)
    "statement": "This report represents the industry activity of ... ",       (mode D; optional, else automatic)
    "h2_new_page": false                                                        (optional; start every
                                                                                 numbered section on a new page)
  },
  "front": {
    "acknowledgements": ["paragraph", ...],           (optional; a formal default is generated)
    "abstract": "single paragraph, 100-300 words",    (modes A, B)
    "keywords": ["...", "..."],                        (optional)
    "co_statements": [{"co": "CO1", "statement": "..."}],                      (mode C)
    "co_mapping": [{"co": "CO1", "po": "PO1", "blooms": "C1, C2", "kp": "KP3", "cep": "EP1, EP3"}]
  },
  "chapters": [{
    "title": "Introduction",
    "outline": "One or two sentences describing the chapter.",
    "blocks": [
      {"type": "h2", "text": "1.1 Introduction"},   {"type": "h3", "text": "3.1.1 Overview"},
      {"type": "h4", "text": "Unnumbered sub-heading"},
      {"type": "p", "text": "Prose. Use {fig:login} and {tab:test} for cross-references."},
      {"type": "bullets", "items": ["..."]},  {"type": "numbered", "items": ["..."]},
      {"type": "figure", "id": "login", "path": "shots/login.png", "title": "Login Screen"},
      {"type": "table", "id": "test", "kind": "test", "title": "Test Cases",
       "columns": ["Test ID", "Type", "Input/Action", "Expected Output", "Actual Output", "Result"],
       "rows": [["TC-01", "Valid", "...", "...", "...", "Pass"]], "widths": [1, 1, 3, 3, 3, 1]},
      {"type": "check_table", "id": "ep", "kind": "ep", "title": "Mapping with Complex Engineering Problem",
       "checked": ["EP1", "EP2"]},                        (kind: ep | kp | ea)
      {"type": "gantt", "id": "plan", "title": "Task Allocation and Timeline", "total_weeks": 16,
       "group": 2, "tasks": [{"name": "Requirement analysis", "owner": "...", "weeks": [1, 4]}]},
      {"type": "code", "text": "mvn clean package"},   {"type": "page_break"},
      {"type": "diagram", "id": "seq_login", "title": "Sequence Diagram of Login",
       "diagram": {"kind": "sequence", ...}},          (see: python diagrams.py --schema)
      {"type": "gap_analysis", "id": "gap", "title": "Feature-Level Gap Analysis",
       "apps": [{"name": "TechLand BD", "basis": "public website and app review, July 2026",
                 "notes": "Why each rating was given (one or two sentences)."}],
       "features": [{"name": "Like or dislike products", "values": ["No", "Partial", "Yes", "No", "No"],
                     "proposed": "Yes"}],              (values: Yes | No | Partial, one per app)
       "summary": "Formal one-paragraph gap summary that cites {tab:gap}."}
    ]
  }],
  "references": ["IEEE-formatted entry without the [n] prefix", "[Citation Needed: verify real IEEE source on X]"],
  "defense": {"slides": [...], "viva": [...]}           (optional, used by generate_defense_slides.py)
}
Table kinds checked by QA: literature, gap, fr, nfr, test, budget, team, po, ep, kp, ea (gantt is a block type).
check_table accepts "orientation": "vertical" (default: Code | Attribute | Mapped) or "horizontal".
Tables never split across pages unless they are taller than a page (then the header row repeats).
Mode D (Industry Activity Report): exactly 6 chapters -
  1 Introduction (tool, chosen feature, why it was chosen)            no numbered sections needed
  2 Feature Overview (user's view, worked example, step bullets, key idea)
  3 Technical Deep Dive: 3.1-3.5 required (3.6, 3.7 recommended) - mechanism, why it happens, internal
    step-by-step flow, internal representation, data structures and algorithms, system interactions,
    commands and resolution flow
  4 <Course> Fundamentals Connection: 4.1-4.3 required (e.g. OOP: Abstraction, Encapsulation,
    Object Relationships, Strategy/Polymorphism)
  5 Trade-offs and Design Decisions: 5.1 design decision (benefit/cost), 5.2 Limitations,
    5.3 What Happens at Large Scale, 5.4 Ways to Reduce/Mitigate
  6 What We Learned (surprise, concept understood, what next) + an unnumbered "Conclusion" h2
Body text of at least 2,000 words (the sample has about 2,600); every numbered section 60+ words.
"""


# --------------------------------------------------------------------------
# Spec loading, numbering, reference resolution
# --------------------------------------------------------------------------
def load_spec(path, render_diagrams=True):
    path = Path(path).resolve()   # absolute, so image paths never get the base folder joined twice
    if path.suffix.lower() in (".md", ".markdown"):
        from md_report import md_to_spec   # compact Markdown input (fewer tokens than JSON)
        spec = md_to_spec(path.read_text(encoding="utf-8"))
    else:
        with open(path, encoding="utf-8") as fh:
            spec = json.load(fh)
    apply_course_catalog(spec)
    normalize(spec)
    if render_diagrams:
        materialize_diagrams(spec, path.parent)
    materialize_placeholders(spec, path.parent)
    return spec, path.parent


def has_co(spec):
    fr = spec.get("front") or {}
    return bool(fr.get("co_statements") and fr.get("co_mapping"))


def apply_course_catalog(spec):
    """Lab modes: fill the course title and the course outcome page from scripts/course.py when the student
    gave a known course code or title but no course outline (so the CO/PO page is never missing)."""
    if spec.get("mode") not in ("B", "C"):
        return
    try:
        from course import find
    except Exception:
        return
    meta = spec.setdefault("meta", {})
    front = spec.setdefault("front", {})
    title = str(meta.get("course_title") or "")
    bracket = bool(re.search(r"\[[^\]]*\]", title))
    c, how = find(meta.get("course_code"), "" if bracket else title)
    if not c:
        return
    notes = []
    if not title.strip() or bracket:
        meta["course_title"] = c["title"]
        notes.append("course title")
    if has_co(spec):  # template default (e.g. the OOP outcomes) left in place for a different course
        from course import COURSES
        cur = [str(x.get("statement", "")).strip() for x in front["co_statements"]]
        if any(cur == [t.strip() for t in k["cos"]] for k in COURSES if k is not c):
            front.pop("co_statements", None)
            front.pop("co_mapping", None)
            front.pop("po_statements", None)
    if not has_co(spec):
        front["co_statements"] = [{"co": f"CO{i + 1}", "statement": t} for i, t in enumerate(c["cos"])]
        front["co_mapping"] = [dict(m) for m in c["map"]]
        notes.append("course outcomes and CO-PO mapping")
    if notes:
        spec["_course_autofill"] = (f"{' and '.join(notes)} filled from the course catalogue ({c['title']}, "
                                    f"{c['status']}); compare with the student's course outline")


def cep_refs(spec):
    """'Sections 4.3.1, 4.3.2 and 4.3.3' (or the matching numbers in this report) for the CO page note."""
    subs, sec = [], None
    for ch in spec.get("chapters", []):
        inside = False
        for b in ch.get("blocks", []):
            t = str(b.get("text", ""))
            if b.get("type") == "h2":
                inside = "complex engineering" in t.lower()
                if inside:
                    sec = t.split(" ")[0]
            elif b.get("type") == "h3" and inside:
                subs.append(t.split(" ")[0])
    if subs:
        return ("Sections " + ", ".join(subs[:-1]) + " and " + subs[-1]) if len(subs) > 1 else f"Section {subs[0]}"
    return f"Section {sec}" if sec else "Sections 4.3.1, 4.3.2 and 4.3.3"


def _placeholder_png(out, title, hint):
    """A clearly marked empty frame for a photo or screenshot the student still has to supply."""
    from PIL import ImageDraw, ImageFont
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), (248, 249, 252))
    d = ImageDraw.Draw(im)
    for x in range(20, W - 20, 36):               # dashed border
        d.line([(x, 20), (x + 18, 20)], fill=(150, 160, 180), width=5)
        d.line([(x, H - 20), (x + 18, H - 20)], fill=(150, 160, 180), width=5)
    for y in range(20, H - 20, 36):
        d.line([(20, y), (20, y + 18)], fill=(150, 160, 180), width=5)
        d.line([(W - 20, y), (W - 20, y + 18)], fill=(150, 160, 180), width=5)
    def font(sz):
        for f in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "arial.ttf"):
            try:
                return ImageFont.truetype(f, sz)
            except Exception:  # noqa
                pass
        return ImageFont.load_default()
    import textwrap
    lines = [("INSERT PHOTO / SCREENSHOT", font(64), (26, 71, 153))] + \
            [(t, font(44), (40, 48, 64)) for t in textwrap.wrap(title, 40)] + \
            [(t, font(34), (100, 110, 130)) for t in textwrap.wrap(hint, 60)]
    total = sum(f.size + 24 for _, f, _ in lines)
    y = (H - total) / 2
    for t, f, c in lines:
        w = d.textlength(t, font=f)
        d.text(((W - w) / 2, y), t, font=f, fill=c)
        y += f.size + 24
    im.save(out)


def materialize_placeholders(spec, base):
    """Figures marked placeholder (or with path '?') get a marked empty frame; QA lists them."""
    out_dir = Path(base) / "placeholders"
    for ch in spec["chapters"]:
        for b in ch["blocks"]:
            if b.get("type") != "figure" or b.get("_natural"):
                continue
            if b.get("placeholder") or str(b.get("path", "")).strip() in ("", "?", "TODO"):
                out_dir.mkdir(parents=True, exist_ok=True)
                fid = str(b.get("id") or "photo")
                _placeholder_png(out_dir / f"{fid}.png", b.get("title", ""), str(b.get("hint", "")))
                b["path"] = f"placeholders/{fid}.png"
                b["_placeholder"] = True


def materialize_diagrams(spec, base):
    """Render every {"type": "diagram"} block to PNG (base/diagrams/<id>.png) and turn it into a figure."""
    try:
        import diagrams as dg
    except Exception as e:  # noqa
        dg, why = None, str(e)
    out_dir = Path(base) / "diagrams"
    for ci, ch in enumerate(spec["chapters"], 1):
        for bi, b in enumerate(ch["blocks"]):
            if b.get("type") != "diagram":
                continue
            d = b.get("diagram") or {}
            did = str(b.get("id") or f"diagram_{ci}_{bi + 1}")
            kind = dg.norm_kind(d.get("kind")) if dg else str(d.get("kind"))
            new = {"type": "figure", "id": did, "title": b.get("title", ""), "path": f"diagrams/{did}.png",
                   "_diagram_kind": kind, "_natural": True, "_diagram": d}
            if "max_width_in" in b:
                new["max_width_in"] = b["max_width_in"]
            if dg is None:
                new["_diagram_error"] = f"diagram rendering needs matplotlib ({why}); pip install matplotlib"
            else:
                out_dir.mkdir(parents=True, exist_ok=True)
                try:
                    dg.render(d, out_dir / f"{did}.png")
                except dg.DiagramError as e:
                    new["_diagram_error"] = str(e)
                except Exception as e:  # noqa
                    new["_diagram_error"] = f"renderer failed: {e}"
            ch["blocks"][bi] = new


def normalize(spec):
    spec["mode"] = str(spec.get("mode", "")).upper()
    spec.setdefault("meta", {})
    spec.setdefault("front", {})
    spec.setdefault("chapters", [])
    spec.setdefault("references", [])
    for ch in spec["chapters"]:
        ch.setdefault("blocks", [])
        for b in ch["blocks"]:
            if b.get("type") == "table":
                b["columns"] = [str(c) for c in b.get("columns", [])]
                b["rows"] = [[str(c) for c in row] for row in b.get("rows", [])]
            if b.get("type") in ("bullets", "numbered"):
                b["items"] = [str(i) for i in b.get("items", [])]
            if b.get("type") == "gap_analysis":
                b.setdefault("apps", [])
                b.setdefault("features", [])
                b["kind"] = "gap"
                for f in b["features"]:
                    f["values"] = [gap_norm(v) for v in f.get("values", [])]
                    f["proposed"] = gap_norm(f.get("proposed", "Yes"))
    for key in ("co_statements", "co_mapping"):
        spec["front"].setdefault(key, [])


def gap_norm(v):
    t = str(v).strip()
    for a in GAP_ALLOWED:
        if t.lower() == a.lower():
            return a
    return t


def gap_rows(b):
    """columns, rows for a gap_analysis block (or a plain gap table)."""
    if b.get("type") == "gap_analysis":
        cols = ["Features"] + [a.get("name", f"App {i + 1}") for i, a in enumerate(b["apps"])] + \
               [b.get("proposed_name", "Proposed System")]
        rows = [[f.get("name", "")] + list(f.get("values", [])) + [f.get("proposed", "Yes")] for f in b["features"]]
        return cols, rows
    return b.get("columns", []), b.get("rows", [])


def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def number_items(spec):
    """Assign Figure/Table numbers per chapter. Returns {ref_key: 'Figure 4.1'}."""
    refs = {}
    mode = spec["mode"]
    if mode == "C":
        refs["tab:co"] = "Table 1"
        refs["tab:co_map"] = "Table 2"
    auto = 0
    for ci, ch in enumerate(spec["chapters"], 1):
        f = t = 0
        for b in ch["blocks"]:
            ty = b.get("type")
            if ty == "figure":
                f += 1
                b["_num"] = f"{ci}.{f}"
                b.setdefault("id", f"fig{ci}_{f}")
                refs[f"fig:{b['id']}"] = f"Figure {ci}.{f}"
            elif ty in ("table", "check_table", "gantt", "gap_analysis"):
                t += 1
                auto += 1
                b["_num"] = f"{ci}.{t}"
                b.setdefault("id", f"tab{auto}")
                refs[f"tab:{b['id']}"] = f"Table {ci}.{t}"
    return refs


def resolve(text, refs):
    return REF_RE.sub(lambda m: refs.get(f"{m.group(1)}:{m.group(2)}", m.group(0)), text)


def prose_slots(spec):
    """(location, container, key) for every prose string a human will read."""
    slots = []
    fr = spec.get("front", {})
    if isinstance(fr.get("abstract"), str):
        slots.append(("abstract", fr, "abstract"))
    for i in range(len(fr.get("acknowledgements", []))):
        slots.append((f"acknowledgements[{i}]", fr["acknowledgements"], i))
    for ci, ch in enumerate(spec.get("chapters", []), 1):
        if "outline" in ch:
            slots.append((f"chapter {ci} outline", ch, "outline"))
        for bi, b in enumerate(ch["blocks"]):
            ty = b.get("type")
            loc = f"chapter {ci}, block {bi + 1}"
            if ty in ("p", "h2", "h3", "h4"):
                slots.append((loc, b, "text"))
            elif ty in ("bullets", "numbered"):
                for k in range(len(b["items"])):
                    slots.append((f"{loc} item {k + 1}", b["items"], k))
            elif ty == "table" and b.get("kind") != "literature":
                for r, row in enumerate(b["rows"]):
                    for c in range(len(row)):
                        slots.append((f"{loc} table r{r + 1}c{c + 1}", row, c))
            elif ty == "gap_analysis":
                if isinstance(b.get("summary"), str):
                    slots.append((f"{loc} gap summary", b, "summary"))
                for k, a in enumerate(b["apps"]):
                    if isinstance(a.get("notes"), str):
                        slots.append((f"{loc} gap notes {k + 1}", a, "notes"))
            if ty in ("figure", "table", "check_table", "gantt", "gap_analysis") and "title" in b:
                slots.append((f"{loc} caption", b, "title"))
    return slots


def all_strings(spec):
    out = [s[1][s[2]] for s in prose_slots(spec)]
    for ch in spec.get("chapters", []):
        for b in ch["blocks"]:
            if b.get("type") == "table" and b.get("kind") == "literature":
                for row in b["rows"]:
                    out.extend(row)
            if b.get("type") == "gap_analysis":
                for a in b["apps"]:
                    out.append(str(a.get("name", "")))
                    out.append(str(a.get("basis", "")))
                for f in b["features"]:
                    out.append(str(f.get("name", "")))
            if b.get("type") == "gantt":
                for t in b.get("tasks", []):
                    out.append(str(t.get("name", "")))
                    out.append(str(t.get("owner", "")))
    out.extend(str(r) for r in spec.get("references", []))
    out.extend(str(k) for k in spec.get("front", {}).get("keywords", []))
    return out


# --------------------------------------------------------------------------
# QA gate
# --------------------------------------------------------------------------
BANNED_ERR = ["delve", "delves", "delved", "delving", "tapestry", "pivotal", "crucial", "meticulous",
              "meticulously", "seamless", "seamlessly", "cutting-edge", "revolutionize", "revolutionizes",
              "revolutionise", "revolutionised", "revolutionized", "testament", "beacon", "intricate",
              "intricacies", "vibrant", "comprehensive solution", "paradigm shift", "ever-evolving",
              "game-changer", "game-changing", "showcase", "showcases", "showcasing", "underscore",
              "underscores", "underscoring", "unleash", "embark", "realm"]
BANNED_WARN = ["robust", "landscape", "landscapes"]
BANNED_ERR_RE = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in BANNED_ERR) + r")\b", re.I)
BANNED_WARN_RE = re.compile(r"\b(?:" + "|".join(BANNED_WARN) + r")\b", re.I)
CONTRACTION_RE = re.compile(
    r"\b(?:[A-Za-z]+n['\u2019]t|[A-Za-z]+['\u2019](?:re|ve|ll|d|m)|"
    r"(?:it|that|there|here|what|who|he|she|let)['\u2019]s)\b", re.I)
SECOND_PERSON_RE = re.compile(r"\b(?:you|your|yours|yourself|yourselves)\b", re.I)
FIRST_SINGULAR_RE = re.compile(r"\bI\b(?!\.\s?[A-Z]\.)")
TELLS = [
    (r"\bnot (?:just|only|merely|simply|solely)\b", "error", "artificial 'not just X' staging; state the function directly"),
    (r"\b(?:it is|this is|that is|these are) not [^.;]{2,80}[,;] (?:but|it is|rather)\b", "warn",
     "'not X, but Y' contrast"),
    (r",\s*(?:thereby |thus |hence )?(?:highlighting|showcasing|underscoring|emphasi[sz]ing|reflecting|illustrating)\b",
     "error", "empty trailing -ing clause"),
    (r",\s*(?:thereby |thus )?(?:ensuring|enhancing|demonstrating|promoting|fostering)\b", "warn",
     "trailing -ing clause; keep only if it states a measured result"),
    (r"\b(?:serves|stands|functions) as\b|\bboasts\b", "warn", "inflated verb; use 'is', 'has', 'includes'"),
    (r"\bin today['\u2019]s [a-z\- ]{0,25}(?:era|world|age|landscape)\b", "error", "stock opener"),
    (r"\b(?:i hope this helps|let me know|feel free to|as an ai|great question|here is the|here['\u2019]s the)\b",
     "error", "chatbot residue"),
    (r"\bit is (?:worth|important to) not(?:e|ing)\b", "warn", "filler phrase"),
    (r"(?<!\d)\u2013|\u2013(?!\d)|\u2014|--(?![A-Za-z])", "error", "em/en dash in prose (en dash is only for number ranges)"),
]
AUTHORITY_RE = re.compile(
    r"\b(?:experts|researchers|scholars|industry leaders|numerous studies|many studies|many authors|"
    r"it is widely (?:known|believed|accepted))\b[^.]{0,40}\b(?:agree|argue|suggest|show|have shown|claim|say|believe|known|accepted)\b",
    re.I)
LEFTOVER_RES = [re.compile(p, re.I) for p in [
    r"\[(?:write|your|replace|student|add|enter|name)\b[^\]]*\]", r"placeholder",
    r"replace (?:this|the|each) (?:screenshot|image|figure)", r"write your", r"title of your",
    r"error! bookmark", r"lorem ipsum", r"\bTODO\b", r"\bTBD\b", r"\bXXX+\b", r"student-\d",
    r"supervisor['\u2019]?s? name", r"should be replaced", r"before final submission",
    r"write the field name", r"co-?supervisor name", r"\[must be present"]]
FLAG_RE = re.compile(r"\[Citation Needed[^\]]*\]|\[Insert Measured Value[^\]]*\]")
ID_RE = re.compile(r"\b\d{3}-\d{2}-\d{3,5}\b")
TITLES = ("md.", "mst.", "dr.", "prof.", "mr.", "ms.", "mrs.")


def split_sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def _tokens(text):
    toks = []
    for t in text.split():
        t = t.strip(",;:()\"\u201c\u201d")
        if t.endswith(".") and t.lower() not in TITLES:
            t = t[:-1]
        toks.append(t)
    return toks


def near_misses(text, canon_names, case_sensitive_mask=True):
    """Find strings that are close to, but not exactly, a canonical name."""
    masked = text
    for c in sorted(canon_names, key=len, reverse=True):
        masked = masked.replace(c, " \u25ca ")
    toks = _tokens(masked)
    found = []
    for canon in canon_names:
        k = len(canon.split())
        cl = canon.lower()
        for size in sorted({max(2, k - 1), k, k + 1}):
            for i in range(0, len(toks) - size + 1):
                win = toks[i:i + size]
                if "\u25ca" in win:
                    continue
                raw = " ".join(win)
                if any(raw == o or raw in o for o in canon_names if o != canon):
                    continue
                w = raw.lower()
                sm = SequenceMatcher(None, w, cl)
                if sm.real_quick_ratio() < 0.8 or sm.quick_ratio() < 0.8:
                    continue
                if sm.ratio() >= 0.82:
                    found.append((" ".join(win), canon))
    return sorted(set(found))


def qa(spec, base, strict=False):
    """Run the Zero-Error QA gate. Returns list of (level, message)."""
    issues = []

    def err(m):
        issues.append(("error", m))

    def warn(m):
        issues.append(("warn", m))

    mode = spec.get("mode")
    meta = spec.get("meta", {})
    front = spec.get("front", {})
    chapters = spec.get("chapters", [])
    if mode not in ("A", "B", "C", "D"):
        err("mode must be 'A' (FYDP/Thesis), 'B' (Major Lab), 'C' (Mini Lab) or 'D' (Industry Activity Report)")
        return issues
    refs = number_items(spec)

    # ---- intake / metadata -------------------------------------------------
    if spec.get("_course_autofill"):
        warn(spec["_course_autofill"])
    if mode == "B" and not has_co(spec):
        warn("no course outline: add front.co_statements and front.co_mapping, or give a course code or title "
             "that scripts/course.py knows, so the COURSE & PROGRAM OUTCOME page is included")
    cover = [("title", meta.get("title")), ("course_code", meta.get("course_code")),
             ("course_title", meta.get("course_title")), ("date", meta.get("date"))]
    for who in ("supervisor", "co_supervisor"):
        if isinstance(meta.get(who), dict):
            cover += [(f"{who}.name", meta[who].get("name")), (f"{who}.designation", meta[who].get("designation"))]
    for i, m in enumerate(meta.get("team") or []):
        if isinstance(m, dict):
            cover += [(f"team[{i}].name", m.get("name")), (f"team[{i}].id", m.get("id"))]
    for k, v in cover:
        mm = re.search(r"\[[^\]]*\]", str(v or ""))
        if mm:
            err(f"meta.{k} still holds '{mm.group(0)[:60]}': cover and declaration text must be final. "
                "Use scripts/course.py for the course title or ask the student; never print a bracket note")
    for k in ("title", "date"):
        if not str(meta.get(k, "")).strip():
            err(f"meta.{k} is required")
    team = meta.get("team", [])
    if not team:
        err("meta.team needs at least one member (name + id)")
    names, ids = [], []
    for m in team:
        n, i = str(m.get("name", "")).strip(), str(m.get("id", "")).strip()
        if not n or not i:
            err(f"team member incomplete: {m}")
            continue
        if not re.fullmatch(r"\d{3}-\d{2}-\d{3,5}", i):
            warn(f"student ID '{i}' does not look like a DIU ID (e.g. 251-15-693); confirm with the student")
        names.append(n)
        ids.append(i)
    if len(set(names)) != len(names) or len(set(ids)) != len(ids):
        err("duplicate student name or ID in meta.team")
    sup = meta.get("supervisor", {})
    if not sup.get("name") or not sup.get("designation"):
        err("meta.supervisor needs name and designation")
    cosup = meta.get("co_supervisor") or {}
    if cosup and (not cosup.get("name") or not cosup.get("designation")):
        err("meta.co_supervisor needs name and designation (or set it to null)")
    if mode == "A" and not str(meta.get("presentation_date", "")).strip():
        err("meta.presentation_date is required for the Approval page (Mode A)")
    if mode in ("B", "C"):
        if not meta.get("course_code") or not meta.get("course_title"):
            err("meta.course_code and meta.course_title are required for lab projects")
    if mode == "D" and not meta.get("statement") and not meta.get("course_title"):
        err("Mode D needs meta.course_title (or a full meta.statement) for the cover line")

    # ---- structure ---------------------------------------------------------
    if N_CHAPTERS[mode] and len(chapters) != N_CHAPTERS[mode]:
        err(f"Mode {mode} needs exactly {N_CHAPTERS[mode]} chapters, found {len(chapters)}")
    if mode == "D":
        qa_industry_structure(chapters, spec.get("references", []), err, warn)
    heading_texts = []
    for ci, ch in enumerate(chapters, 1):
        outline = str(ch.get("outline", "")).strip()
        n = len(split_sentences(outline))
        if not outline and mode != "D":
            err(f"chapter {ci}: missing 1-2 sentence opening outline")
        elif n > 2:
            err(f"chapter {ci}: opening outline has {n} sentences (maximum 2)")
        for b in ch["blocks"]:
            if b.get("type") in ("h2", "h3"):
                heading_texts.append(b["text"].strip())
    for num in REQUIRED_HEADINGS[mode]:
        if not any(h == num or h.startswith(num + " ") for h in heading_texts):
            err(f"required heading {num} is missing")
    kinds = {}
    for ch in chapters:
        for b in ch["blocks"]:
            k = b.get("kind") or ("gantt" if b.get("type") == "gantt" else None)
            if k:
                kinds.setdefault(k, []).append(b)
    for k in REQUIRED_KINDS[mode]:
        if k not in kinds:
            err(f"required table kind '{k}' is missing")

    # ---- front matter ------------------------------------------------------
    if mode in ("A", "B"):
        ab = front.get("abstract", "")
        wc = len(re.findall(r"\b[\w'\u2019\-]+\b", ab))
        if not ab:
            err("front.abstract is missing")
        else:
            if "\n" in ab.strip():
                err("abstract must be a single paragraph")
            if not 100 <= wc <= 300:
                err(f"abstract has {wc} words (required 100-300)")
            if re.search(r"\[\d+\]|\{fig|\{tab|Figure \d", ab):
                err("abstract must not contain citations or figure/table references")
    elif mode == "D":
        ab = front.get("abstract", "")
        if ab:
            wc = len(re.findall(r"\b[\w'\u2019\-]+\b", ab))
            if not 100 <= wc <= 300:
                err(f"abstract has {wc} words (required 100-300)")
    else:
        if not front.get("co_statements"):
            err("front.co_statements is required for Mode C")
        if not front.get("co_mapping"):
            err("front.co_mapping is required for Mode C")
        else:  # every PO in Table 2 needs a justification row in the 4.3.1 'po' table
            mapped = {po for m in front["co_mapping"] for po in re.findall(r"PO\d+", str(m.get("po", "")))}
            justified = {po for b in kinds.get("po", []) for r in b.get("rows", []) for po in re.findall(r"PO\d+", str(r[0]))}
            if kinds.get("po") and mapped - justified:
                err("4.3.1 program outcome table: add a justification row for " + ", ".join(sorted(mapped - justified))
                    + " (mapped in Table 2)")

    # ---- table logic -------------------------------------------------------
    for b in kinds.get("literature", []):
        if len(b["rows"]) < 10 and mode in ("A", "B"):
            warn(f"literature table has {len(b['rows'])} rows; DIU expects 10 or more verified studies")
        if len(b["columns"]) != 5:
            warn("literature table should have 5 columns: Author(s) | Year | Title | Methodology | Key Findings")
    for b in kinds.get("gap", []):
        if b.get("type") == "gap_analysis":
            qa_gap_analysis(b, mode, err, warn)
            continue
        bad = sorted({c for r in b["rows"] for c in r[1:] if gap_norm(c) not in GAP_ALLOWED})
        if bad:
            err(f"gap table: only Yes, No or Partial are allowed in rating cells (found {', '.join(repr(x) for x in bad)})")
        if not b["columns"] or "proposed" not in b["columns"][-1].lower():
            err("gap table: last column must be the proposed system (header contains 'Proposed')")
        else:
            allow = set(b.get("allow_no", []))
            for ri, row in enumerate(b["rows"]):
                if row and row[-1].strip().lower() != "yes" and ri not in allow:
                    err(f"gap table row {ri + 1} ('{row[0]}'): proposed system is '{row[-1]}'; every row must be "
                        "a feature the project implements (marked Yes). Remove the row or list it in allow_no")
        if len(b["columns"]) < 7 and mode in ("A", "B"):
            warn("gap table compares fewer than 5 existing applications")
    for b in kinds.get("test", []):
        types = {r[1].strip().lower() for r in b["rows"] if len(r) > 1}
        for need in ("valid", "invalid", "boundary"):
            if need not in types:
                err(f"test table has no '{need.capitalize()}' case")
        for ri, r in enumerate(b["rows"]):
            if len(r) != len(b["columns"]):
                err(f"test table row {ri + 1} has {len(r)} cells, expected {len(b['columns'])}")
            elif r[-1].strip().lower() not in ("pass", "fail"):
                warn(f"test table row {ri + 1}: Result should be Pass or Fail (record the real outcome)")
    prose_blob = "\n".join(s for s in all_strings(spec))
    for kind in ("ep", "kp", "ea"):
        for b in kinds.get(kind, []):
            if b.get("type") != "check_table":
                err(f"table kind '{kind}' must use type 'check_table' so checkmarks render")
                continue
            valid = {c for c, _ in CHECK_SPECS[kind]}
            chk = b.get("checked", [])
            if not chk:
                err(f"{kind.upper()} table has no checked cells")
            for c in chk:
                if c not in valid:
                    err(f"{kind.upper()} table: unknown code '{c}'")
                elif not re.search(rf"\b{c}\b[^\n]{{0,80}}", prose_blob.replace(f"{{tab:{b['id']}}}", "")):
                    err(f"{c} is checked but no rationale text mentions {c}")
            if kind == "kp" and mode in ("A", "B"):
                if any(c not in {"K3", "K4", "K5", "K6", "K8"} for c in chk):
                    warn("KP mapping normally uses K3, K4, K5, K6, K8; confirm K1/K2/K7 are justified")
    if mode in ("A", "B"):
        ep = kinds.get("ep", [])
        if ep and "EP1" in ep[0].get("checked", []) and "kp" not in kinds:
            err("EP1 is checked, so a Knowledge Profile (K1-K8) mapping is required")

    # ---- figures, captions, references ------------------------------------
    flat = []
    for ci, ch in enumerate(chapters, 1):
        flat.append((ci, "outline", ch.get("outline", "")))
        for b in ch["blocks"]:
            txt = ""
            if b.get("type") in ("p",):
                txt = b.get("text", "")
            elif b.get("type") in ("bullets", "numbered"):
                txt = " ".join(b["items"])
            elif b.get("type") == "table":
                txt = " ".join(" ".join(r) for r in b["rows"])
            elif b.get("type") == "gap_analysis":
                txt = str(b.get("summary", ""))
            flat.append((ci, b, txt))
    for ci, b, txt in flat:
        if isinstance(b, dict) and b.get("type") == "figure" and b.get("_diagram_error"):
            err(f"diagram '{b.get('id')}' ({b.get('_diagram_kind')}): {b['_diagram_error']}")
            continue
        if isinstance(b, dict) and b.get("_placeholder"):
            (err if strict else warn)(f"figure '{b.get('id')}' ({b.get('title')}) is a placeholder: "
                                      "insert the real photo or screenshot")
        if isinstance(b, dict) and b.get("type") == "figure":
            p = Path(b.get("path", ""))
            if not p.is_absolute():
                p = base / p
            if not p.exists():
                err(f"figure '{b.get('id')}': image not found at {p}")
            else:
                try:
                    Image.open(p).verify()
                except Exception as e:  # noqa
                    err(f"figure '{b.get('id')}': unreadable image ({e})")
            if not b.get("title"):
                err(f"figure '{b.get('id')}' has no title")
    for key in [k for k in refs if k.startswith(("fig:", "tab:"))]:
        if key in ("tab:co", "tab:co_map"):
            continue
        tag = "{" + key + "}"
        positions = [i for i, (_, b, t) in enumerate(flat) if tag in t]
        owner = next((i for i, (_, b, _t) in enumerate(flat) if isinstance(b, dict) and
                      f"{b.get('type')}".startswith(("figure", "table", "check", "gantt", "gap")) and
                      f"{'fig' if b.get('type') == 'figure' else 'tab'}:{b.get('id')}" == key), None)
        if not positions:
            err(f"{refs[key]} ('{key}') is never cross-referenced in prose; add {tag} to the preceding text")
        elif owner is not None and key.startswith("fig:") and min(positions) > owner:
            warn(f"{refs[key]} is referenced only after it appears; introduce it before the figure")
    all_text = "\n".join(all_strings(spec))
    for m in REF_RE.finditer(all_text):
        if f"{m.group(1)}:{m.group(2)}" not in refs:
            err(f"unresolved cross-reference {m.group(0)}")
    resolved_nums = {v for v in refs.values()}
    for m in re.finditer(r"\b(Figure|Table) (\d+\.\d+)\b", all_text):
        if m.group(0) not in resolved_nums:
            err(f"literal '{m.group(0)}' matches no figure/table in this report; use {{fig:id}} / {{tab:id}}")
    n_refs = len(spec.get("references", []))
    prose_nocite = "\n".join(s[1][s[2]] for s in prose_slots(spec))
    cited = set()
    for m in re.finditer(r"\[(\d+)\]\s*[\u2013\-]\s*\[(\d+)\]", prose_nocite):
        cited.update(range(int(m.group(1)), int(m.group(2)) + 1))
    for m in re.finditer(r"\[(\d+(?:\s*,\s*\d+)*)\]", prose_nocite):
        cited.update(int(x) for x in re.split(r"\s*,\s*", m.group(1)))
    for n in sorted(cited):
        if n > n_refs:
            err(f"in-text citation [{n}] has no matching entry in references")
    for n in range(1, n_refs + 1):
        if n not in cited:
            warn(f"reference [{n}] is never cited in the text")
    for r in spec.get("references", []):
        if re.search(r"^(?:research paper|conference paper)\.?$", str(r).strip(), re.I):
            err(f"vague reference entry '{r}'; supply author/venue or use [Citation Needed: ...]")

    # ---- identity consistency ---------------------------------------------
    blob = "\n".join(all_strings(spec))
    for found in sorted(set(ID_RE.findall(blob))):
        if found not in ids:
            err(f"student ID '{found}' appears in the text but is not in meta.team (typo or invented ID)")
    canon = list(names) + ([sup["name"]] if sup.get("name") else []) + \
        ([cosup["name"]] if cosup.get("name") else [])
    for w, c in near_misses(blob, canon):
        err(f"name variant '{w}' is close to '{c}'; use the exact spelling '{c}' everywhere")
    for m in sorted(set(re.findall(r"Daf\w*\s+Int\w*\s+Univ\w*", blob, flags=re.I))):
        if m != UNI and m.lower() != UNI.lower():
            err(f"misspelling '{m}'; the exact name is '{UNI}'")
    if re.search(r"Department of Computer Science (?:&|and) Eng\w*", blob):
        for m in re.finditer(r"Department of Computer Science (?:&|and) Eng\w*", blob):
            if m.group(0) != DEPT:
                err(f"department name '{m.group(0)}' must read '{DEPT}'")

    # ---- report-type leakage ----------------------------------------------
    scan = blob + "\n" + json.dumps(meta, ensure_ascii=False)
    if mode in ("B", "C", "D"):
        for pat, label in ((r"final year design project|\bFYDP\b", "FYDP wording"),
                           (r"board of examiners", "Board of Examiners")):
            if re.search(pat, scan, re.I):
                err(f"report-type leakage: {label} found in a lab project")
    if mode == "A" and re.search(r"\blab project|mini project|mini lab", scan, re.I):
        err("report-type leakage: lab/mini project wording found in an FYDP/Thesis")

    # ---- template leftovers and flags -------------------------------------
    for pat in LEFTOVER_RES:
        for m in pat.finditer(scan):
            err(f"template leftover or instruction text: '{m.group(0)}'")
    flags = FLAG_RE.findall(blob)
    if flags:
        (err if strict else warn)(f"{len(flags)} unresolved flag(s) such as {flags[0]}; resolve before submission")

    # ---- humanizer lint (prose only) --------------------------------------
    bold_label_bullets = 0
    for loc, cont, key in prose_slots(spec):
        s = cont[key]
        if not isinstance(s, str):
            continue
        skip_you = loc.startswith("acknowledgements")
        for m in BANNED_ERR_RE.finditer(s):
            err(f"{loc}: banned stock word '{m.group(0)}'")
        for m in BANNED_WARN_RE.finditer(s):
            warn(f"{loc}: '{m.group(0)}' is an AI stock word unless used literally; reword if figurative")
        for m in CONTRACTION_RE.finditer(s):
            err(f"{loc}: contraction '{m.group(0)}'")
        if not skip_you:
            for m in SECOND_PERSON_RE.finditer(s):
                err(f"{loc}: second-person '{m.group(0)}'")
        if FIRST_SINGULAR_RE.search(s):
            err(f"{loc}: first-person singular 'I'; use 'we' or passive voice")
        for pat, level, msg in TELLS:
            for m in re.finditer(pat, s, re.I):
                (err if level == "error" else warn)(f"{loc}: {msg}: '{m.group(0).strip()}'")
        for sent in split_sentences(s):
            if AUTHORITY_RE.search(sent) and "[" not in sent:
                warn(f"{loc}: unsupported authority claim; add a citation or [Citation Needed: ...]")
        if re.search(r"\bFig\.?\s*\d", s):
            err(f"{loc}: 'Fig' used; the only allowed caption word is 'Figure'")
        if re.match(r"^\*\*[^*]+:\*\*", s) and "item" in loc:
            bold_label_bullets += 1
        if loc.startswith("chapter") and "block" in loc and isinstance(cont, dict) and cont.get("type") == "p":
            sents = split_sentences(s)
            if len(sents) >= 4:
                lens = [len(x.split()) for x in sents]
                if statistics.pstdev(lens) < 3.0:
                    warn(f"{loc}: monotone sentence rhythm; vary sentence length")
        if " - " in s:
            warn(f"{loc}: spaced hyphen used as a dash; use a comma, colon or parentheses")
    if bold_label_bullets >= 3:
        warn("repetitive bold-label bullet lists; convert explanatory bullets into prose paragraphs")

    # ---- similar applications ---------------------------------------------
    if mode in ("A", "B"):
        for ch in chapters:
            blocks = ch["blocks"]
            for i, b in enumerate(blocks):
                if b.get("type") == "h3" and b["text"].startswith("2.2.1"):
                    count = 0
                    for nb in blocks[i + 1:]:
                        if nb.get("type") in ("h2", "h3"):
                            break
                        if nb.get("type") in ("bullets", "numbered"):
                            count += len(nb["items"])
                    if count < 5:
                        warn(f"2.2.1 Similar Applications lists {count} applications (DIU expects 5 or more)")
    if not any(b.get("type") == "figure" for ch in chapters for b in ch["blocks"]):
        warn("no figures supplied; the report needs architecture/UML/DFD and result screenshots")
    if mode != "D":
        qa_evidence(spec, err, warn)

    # ---- diagram coverage and chart honesty --------------------------------
    have = {b.get("_diagram_kind") for ch in chapters for b in ch["blocks"] if b.get("_diagram_kind")}
    titles = " ".join(str(b.get("title", "")).lower() for ch in chapters for b in ch["blocks"] if b.get("type") == "figure")
    alias = {"context": ("context", "dfd"), "usecase": ("use case", "use-case"), "activity": ("activity", "workflow", "flowchart"),
             "sequence": ("sequence",), "erd": ("entity", "er diagram", "erd", "schema"), "component": ("component", "architecture"),
             "class": ("class",), "research": ("research foundation", "conceptual framework")}
    rec = list(RECOMMENDED_DIAGRAMS.get(mode, []))
    lang = str(meta.get("language", "")).strip().lower()
    if mode != "D" and (lang in ("c", "assembly", "asm") or str(meta.get("project_type", "")).lower() == "hardware"):
        # procedural C / firmware: no classes or ER data model; flowchart + DFD + block diagram instead
        rec = ["activity", "context"] + (["component"] if str(meta.get("project_type", "")).lower() == "hardware" else [])
    missing = [k for k in rec
               if k not in have and not any(t in titles for t in alias.get(k, (k,)))]
    if missing:
        import diagrams as _dg  # noqa
        warn("diagram coverage: consider adding " + ", ".join(_dg.KIND_LABELS.get(k, k) for k in missing)
             + " (use a 'diagram' block; see python diagrams.py --schema)")
    for ch in chapters:
        for b in ch["blocks"]:
            if b.get("_diagram_kind") == "chart":
                d = b.get("_diagram", {})
                if not str(d.get("source", "")).strip():
                    warn(f"chart '{b.get('id')}': add \"source\" (how and when the data was measured); "
                         "charts must show the team's real measurements")
                if re.search(r"illustrative|dummy|sample data|example data", json.dumps(d), re.I):
                    (err if strict else warn)(f"chart '{b.get('id')}' is marked as illustrative data; replace with real measurements")
    return issues



def _words(t):
    return len(re.findall(r"\b[\w'\u2019\-]+\b", str(t)))


def program_outcomes(mapping):
    """PO statements (BAETE graduate attributes) for every PO named in the CO mapping, in order."""
    from course import PO_STATEMENTS
    seen = []
    for m in mapping or []:
        for po in re.findall(r"PO\d+", str(m.get("po", ""))):
            if po not in seen and po in PO_STATEMENTS:
                seen.append(po)
    seen.sort(key=lambda x: int(x[2:]))
    return [{"po": x, "statement": PO_STATEMENTS[x]} for x in seen]


def _block_words(b):
    ty = b.get("type")
    if ty == "p":
        return _words(b.get("text", ""))
    if ty == "bullets":
        return sum(_words(x) for x in b.get("items", []))
    if ty == "code":
        return 0
    return 0



EVIDENCE_HELP = {
    "software": "source code snippets, screenshots of the running application, UML/architecture diagrams, "
                "work distribution table, cost analysis",
    "hardware": "photos of the circuit in each state, circuit diagram, components table, code (if software "
                "controlled), control-app screenshots, cost analysis",
}


def qa_evidence(spec, err, warn):
    """Lab and FYDP evidence checklist (software or hardware project, meta.project_type)."""
    meta = spec.get("meta", {})
    ptype = str(meta.get("project_type", "software")).lower()
    blocks = [b for ch in spec["chapters"] for b in ch["blocks"]]
    figs = [b for b in blocks if b.get("type") == "figure"]
    photos = [b for b in figs if not b.get("_natural")]
    kinds = {b.get("kind") for b in blocks if b.get("kind")} | ({"gantt"} if any(b.get("type") == "gantt" for b in blocks) else set())
    has_code = any(b.get("type") == "code" for b in blocks) or bool(meta.get("repo_url"))
    T = lambda b: str(b.get("title", "")).lower()
    if ptype == "hardware":
        if "components" not in kinds:
            err("hardware project: add a components table (Table: ... {#components kind=components}: "
                "Component | Model/Specification | Qty | Purpose | Unit Price (BDT) | Total (BDT))")
        if not any(re.search(r"circuit|schematic|wiring", T(b)) for b in figs):
            err("hardware project: add the circuit diagram as a figure (Fritzing, Tinkercad or Proteus image; "
                "a 'wiring' block diagram can supplement it)")
        states = [b for b in photos if not re.search(r"circuit|schematic|wiring|screenshot|app", T(b))]
        if len(states) < 2:
            warn("hardware project: add at least two photos of the hardware in different states "
                 "(for example powered off and working, or each sensor condition)")
        if meta.get("software_controlled", True) and not has_code:
            warn("hardware project: add the controlling code (```code block with the key sketch or firmware)")
        if meta.get("control_app") and not any(re.search(r"app|screen", T(b)) for b in photos):
            warn("hardware project: add screenshots of the app that controls the hardware")
    else:
        if not any(re.search(r"screen|interface|page|ui\b|view|window|dashboard|output|console", T(b)) for b in photos):
            warn("software project: add screenshots of the running application (![Title](file.png){#id})")
        if not has_code:
            warn("software project: add key source code snippets (```code) or meta.repo_url")
    if not ({"team", "gantt"} & kinds):
        warn("add the work distribution across the team (team table or gantt block with owners)")
    if not ({"budget", "components"} & kinds):
        warn("add the cost analysis (budget table in BDT)")

def qa_industry_structure(chapters, references, err, warn):
    """Mode D: the DIU Industry Activity Report structure and a minimum depth of content."""
    for i, (name, keys) in enumerate(D_CHAPTERS):
        if i < len(chapters):
            t = str(chapters[i].get("title", "")).lower()
            if not any(k in t for k in keys):
                warn(f"Industry Activity Report: chapter {i + 1} should be '{name}' (found '{chapters[i].get('title')}')")
    if len(chapters) == 6:
        last = chapters[-1]
        heads = [b.get("text", "") for b in last["blocks"] if b.get("type") in ("h2", "h3")]
        if not any(h.strip().lower() == "conclusion" for h in heads):
            err("Industry Activity Report: chapter 6 must end with an unnumbered 'Conclusion' heading (h2)")
    total = 0
    for ci, ch in enumerate(chapters, 1):
        cur, cur_words, ch_words = None, 0, 0
        for b in ch["blocks"] + [{"type": "h2", "text": "__end__"}]:
            if b.get("type") in ("h2", "h3"):
                if cur and re.match(r"^\d+\.\d+", cur) and cur_words < D_MIN_SECTION_WORDS:
                    warn(f"section '{cur}' has {cur_words} words; write at least {D_MIN_SECTION_WORDS} "
                         "(explain, give the example, say why it matters)")
                cur, cur_words = b.get("text", "").strip(), 0
            else:
                w = _block_words(b)
                cur_words += w
                ch_words += w
        total += ch_words
        if ch_words < 120:
            warn(f"chapter {ci} ({ch.get('title')}) has only {ch_words} words of text")
    if total < D_MIN_WORDS:
        warn(f"Industry Activity Report body has {total} words; the DIU sample has about 2,600 "
             f"(aim for at least {D_MIN_WORDS})")
    if len(references) < 3:
        warn(f"Industry Activity Report lists {len(references)} reference(s); cite at least 3 official sources "
             "(documentation, books) in IEEE format")

def qa_gap_analysis(b, mode, err, warn):
    """Feature-level gap analysis rules (DIU format, academically defensible)."""
    apps, feats = b.get("apps", []), b.get("features", [])
    n = len(apps)
    if n < 2:
        err("gap_analysis: compare at least two existing applications")
    if mode in ("A", "B") and n < 5:
        warn(f"gap_analysis compares {n} applications; DIU expects 5")
    need = 10 if mode in ("A", "B") else 8
    if len(feats) < 5:
        err(f"gap_analysis evaluates only {len(feats)} features; a DIU gap table needs {need}-15 features "
            "(the DIU sample compares 14)")
    elif len(feats) < need:
        warn(f"gap_analysis evaluates {len(feats)} features; {need}-15 features give a credible comparison "
             "(the DIU sample compares 14)")
    for k, a in enumerate(apps):
        if not str(a.get("name", "")).strip():
            err(f"gap_analysis: app {k + 1} has no name")
        if len(str(a.get("notes", "")).split()) < 8:
            err(f"gap_analysis: app '{a.get('name', k + 1)}' needs verification notes (8+ words) justifying its ratings")
    banned = re.compile(r"^(?:n/?a|unknown|not verified|unverified|tbd|-|\?|)$", re.I)
    for fi, f in enumerate(feats):
        vals = f.get("values", [])
        if len(vals) != n:
            err(f"gap_analysis feature '{f.get('name')}': {len(vals)} ratings for {n} applications")
        for v in vals + [f.get("proposed", "")]:
            if banned.match(str(v).strip()):
                err(f"gap_analysis feature '{f.get('name')}': '{v}' is not allowed; every cell must be Yes, No or Partial")
            elif v not in GAP_ALLOWED:
                err(f"gap_analysis feature '{f.get('name')}': '{v}' is not a rating; use Yes, No or Partial")
        if f.get("proposed") != "Yes":
            if not str(f.get("justification", "")).strip():
                err(f"gap_analysis feature '{f.get('name')}': the proposed system is '{f.get('proposed')}'; "
                    "add a short 'justification' (out of scope, planned) or mark it Yes only if implemented")
    for k, a in enumerate(apps):
        col = [f["values"][k] for f in feats if len(f.get("values", [])) == n]
        if col and all(v == "No" for v in col):
            err(f"gap_analysis: every feature of '{a.get('name')}' is No; that is not a credible comparison. "
                "Re-check the app or replace it with a closer competitor")
    gaps = [f for f in feats if f.get("proposed") == "Yes" and
            sum(1 for v in f.get("values", []) if v != "Yes") >= max(1, (n + 1) // 2)]
    if feats and not gaps:
        err("gap_analysis shows no gap: no implemented feature is missing or partial in at least half of the apps")
    parity = [f for f in feats if all(v == "Yes" for v in f.get("values", []))]
    if feats and len(parity) == len(feats):
        err("gap_analysis: all apps support every feature; there is no gap to report")
    summ = str(b.get("summary", "")).strip()
    if not summ:
        err("gap_analysis needs a 'summary': one formal paragraph naming the gaps and how the proposed system closes them")
    elif "\n" in summ:
        err("gap_analysis summary must be one paragraph")
    elif len(summ.split()) < 60:
        warn(f"gap_analysis summary has {len(summ.split())} words; 80-160 words read as a full academic paragraph")


def autofix(spec):
    """Mechanical, meaning-preserving fixes. Returns number of strings changed."""
    changed = 0
    for loc, cont, key in prose_slots(spec):
        s = cont[key]
        if not isinstance(s, str):
            continue
        n = s
        n = re.sub(r"\s*\u2014\s*", ", ", n)
        n = re.sub(r"\s--\s", ", ", n)
        n = re.sub(r"(?<=[A-Za-z])\s\u2013\s(?=[A-Za-z])", ", ", n)
        n = re.sub(r"(?<=[A-Za-z])\u2013(?=[A-Za-z])", "-", n)
        n = re.sub(r"\bFig\.?\s*(?=\d)", "Figure ", n)
        n = re.sub(r",\s*,", ",", n)
        n = re.sub(r"[ \t]{2,}", " ", n).strip()
        if n != s:
            cont[key] = n
            changed += 1
    return changed


# --------------------------------------------------------------------------
# docx helpers
# --------------------------------------------------------------------------
TOKEN_RE = re.compile(r"(\*\*.+?\*\*|`.+?`|(?<!\*)\*(?!\*)[^*]+?(?<!\*)\*(?!\*))")


def fix_fonts(rPr_owner, name=FONT):
    rPr = rPr_owner.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    for a in list(rf.attrib):
        del rf.attrib[a]
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), name)


def style_font(style, size, bold=False, italic=False, color=(0, 0, 0), name=FONT):
    f = style.font
    f.name = name
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = RGBColor(*color)
    fix_fonts(style.element, name)


def run_font(run, name=FONT, size=None, bold=None, italic=None):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_rich(p, text, size=None, bold=False, italic=False):
    for part in TOKEN_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = p.add_run(part[2:-2])
            run_font(r, size=size, bold=True, italic=italic or None)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            r = p.add_run(part[1:-1])
            run_font(r, name="Consolas", size=(size or 12) - 1, bold=bold or None)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1])
            run_font(r, size=size, bold=bold or None, italic=True)
        else:
            sub = part.split("\n")
            for i, seg in enumerate(sub):
                if i:
                    p.add_run().add_break()
                if seg == CHECK:
                    r = p.add_run(seg)
                    run_font(r, name="Segoe UI Symbol", size=(size or 12) + 1, bold=True)
                elif seg:
                    r = p.add_run(seg)
                    run_font(r, size=size, bold=bold or None, italic=italic or None)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def no_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "nil")
        borders.append(e)
    insert_before(tblPr, borders, ["w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook"])


def cell_margins(table, top=40, bottom=40, left=90, right=90):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for edge, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    look = tblPr.find(qn("w:tblLook"))
    (look.addprevious(mar) if look is not None else tblPr.append(mar))


def row_flags(row, header=False):
    trPr = row._tr.get_or_add_trPr()
    cs = OxmlElement("w:cantSplit")
    trPr.append(cs)
    if header:
        h = OxmlElement("w:tblHeader")
        trPr.append(h)


def _longest_word(text):
    return max([len(w) for w in re.split(r"[\s/]+", str(text).replace("**", "")) if w] + [1])


def col_widths(columns, rows, given=None, font=10.5, side_in=0.125, total=None):
    """Column widths (in) that never break a word inside a cell, plus the font size that makes that possible.

    Returns (widths, font). Long words set a floor for their column; if the floors do not fit the text
    width the font is reduced in 0.5 pt steps (down to 7.5 pt) before falling back to proportional widths.
    """
    total = total or TEXT_W
    n = len(columns)
    if given and len(given) == n:
        w = [float(x) for x in given]
    else:
        w = []
        for i in range(n):
            lens = [len(columns[i])] + [len(r[i]) for r in rows if i < len(r)]
            avg = sum(lens) / len(lens)
            longest_word = max([_longest_word(columns[i])] + [_longest_word(r[i]) for r in rows if i < len(r)] + [4])
            w.append(max(5, min(42, avg * 0.8 + longest_word * 0.5)))
    tot = sum(w)
    prop = [total * x / tot for x in w]
    f = float(font)
    while True:
        # Times New Roman: about 0.5 em per character; bold headers about 0.56 em
        floor = []
        for i in range(n):
            body = max([_longest_word(r[i]) for r in rows if i < len(r)] + [1]) * f * 0.52 / 72
            head = _longest_word(columns[i]) * f * 0.58 / 72
            floor.append(max(body, head) + 2 * side_in + 0.04)
        if sum(floor) <= total or f <= 7.5:
            break
        f -= 0.5
    inches = [max(p, fl) for p, fl in zip(prop, floor)]
    excess = sum(inches) - total
    if excess > 1e-6:
        slack = [i for i in range(n) if inches[i] > floor[i] + 1e-6]
        for _ in range(6):
            room = sum(inches[i] - floor[i] for i in slack)
            if room <= 1e-6 or excess <= 1e-6:
                break
            take = min(excess, room)
            for i in slack:
                inches[i] -= take * (inches[i] - floor[i]) / room
            excess = sum(inches) - total
    if sum(inches) > total + 1e-6:  # floors cannot fit even at 7.5 pt: scale proportionally
        k = total / sum(inches)
        inches = [x * k for x in inches]
    return inches, f


def keep_table_together(table, max_rows=26):
    """Stop Word/LibreOffice from splitting a table: rows never split, and every row is kept with the next.

    Tables longer than max_rows cannot fit on one page; they may break between rows, and the header
    row repeats on the next page.
    """
    rows = table.rows
    if len(rows) > max_rows:
        return False
    for row in rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.keep_together = True
    for cell in rows[-1].cells:
        for p in cell.paragraphs:
            p.paragraph_format.keep_together = True
    return True


def add_field(par, instr, placeholder="1"):
    def fc(kind):
        r = par.add_run()
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), kind)
        r._r.append(e)
        return r
    fc("begin")
    r = par.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r._r.append(it)
    fc("separate")
    par.add_run(placeholder)
    fc("end")


def prep_image(path, tmpdir, max_px=1800):
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    if im.width > max_px:
        im = im.resize((max_px, int(im.height * max_px / im.width)), Image.LANCZOS)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        im = bg
    elif im.mode != "RGB":
        im = im.convert("RGB")
    out = Path(tmpdir) / f"{abs(hash(str(path)))}_{Path(path).stem}.png"
    im.save(out, optimize=True)
    return out, im.width, im.height


def insert_before(parent, new, tags):
    for child in parent:
        if child.tag in [qn(t) for t in tags]:
            child.addprevious(new)
            return
    parent.append(new)


def set_page_numbering(section, fmt, start=1):
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    el = OxmlElement("w:pgNumType")
    el.set(qn("w:fmt"), fmt)
    el.set(qn("w:start"), str(start))
    pgMar = sectPr.find(qn("w:pgMar"))
    (pgMar.addnext(el) if pgMar is not None else sectPr.append(el))


def setup_page(section):
    section.page_width = Inches(PAGE_W_IN)
    section.page_height = Inches(PAGE_H_IN)
    section.left_margin = Inches(LEFT_IN)
    section.right_margin = Inches(OTHER_IN)
    section.top_margin = Inches(OTHER_IN)
    section.bottom_margin = Inches(OTHER_IN)
    section.footer_distance = Inches(0.5)
    section.header_distance = Inches(0.5)


def join_names(names):
    if len(names) <= 1:
        return "".join(names)
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


# --------------------------------------------------------------------------
# Builder
# --------------------------------------------------------------------------
class Builder:
    def __init__(self, spec, base, logo=None, page_map=None, probe=False):
        self.spec, self.base = spec, Path(base)
        self.mode = spec["mode"]
        self.meta = spec["meta"]
        self.front = spec["front"]
        self.refs = number_items(spec)
        self.logo = Path(logo or self.meta.get("logo") or DEFAULT_LOGO)
        self.pm = page_map or {}
        self.probe = probe
        self.tmp = tempfile.mkdtemp(prefix="diu_img_")
        self.doc = Document()
        self.plan = self.make_plan()
        self._first_h2 = True

    # ---------------- planning (also used for pagination) ----------------
    def make_plan(self):
        spec, mode = self.spec, self.mode
        toc = []
        for h in front_headings(spec):
            toc.append(dict(key="H:" + h, level=1, text=h, kind="front"))
        for ci, ch in enumerate(spec["chapters"], 1):
            toc.append(dict(key=f"C:{ci}", level=1, text=f"Chapter {ci}: {ch['title']}", kind="chapter", n=ci))
            for b in ch["blocks"]:
                if b.get("type") in ("h2", "h3"):
                    toc.append(dict(key="H:" + b["text"], level=2 if b["type"] == "h2" else 3,
                                    text=b["text"], kind="heading"))
        if spec.get("references"):
            toc.append(dict(key="H:References", level=1, text="References", kind="heading"))
        lof, lot = [], []
        for ch in spec["chapters"]:
            for b in ch["blocks"]:
                if b.get("type") == "figure":
                    lof.append(dict(key="F:" + b["_num"], text=f"Figure {b['_num']}: {b['title']}",
                                    prefix=f"Figure {b['_num']}:"))
                elif b.get("type") in ("table", "check_table", "gantt", "gap_analysis"):
                    lot.append(dict(key="T:" + b["_num"], text=f"Table {b['_num']}: {b['title']}",
                                    prefix=f"Table {b['_num']}:"))
        return dict(toc=toc, lof=lof, lot=lot)

    def res(self, text):
        return resolve(str(text), self.refs)

    def page_of(self, key):
        return "0" if self.probe else self.pm.get(key, "")

    # ---------------- styles ----------------
    def setup_styles(self):
        d = self.doc
        st = d.styles
        n = st["Normal"]
        style_font(n, 12)
        n.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        n.paragraph_format.line_spacing = 1.5
        n.paragraph_format.space_after = Pt(6)
        n.paragraph_format.space_before = Pt(0)
        h1, h2, h3 = st["Heading 1"], st["Heading 2"], st["Heading 3"]
        for s, size, before, after in ((h1, 16, 0, 12), (h2, 14, 14, 6), (h3, 12, 10, 4)):
            style_font(s, size, bold=True)
            pf = s.paragraph_format
            pf.space_before, pf.space_after = Pt(before), Pt(after)
            pf.keep_with_next = True
            pf.line_spacing = 1.15
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h1.paragraph_format.page_break_before = True
        for nm in ("List Bullet", "List Number"):
            style_font(st[nm], 12)
        lb = st["List Bullet"].paragraph_format
        lb.space_after = Pt(3)
        lb.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        def mk(name, size, bold=False, italic=False, align=None, base="Normal", after=6, before=0, ls=1.0):
            try:
                s = st[name]
            except KeyError:
                s = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            s.base_style = st[base]
            style_font(s, size, bold=bold, italic=italic)
            pf = s.paragraph_format
            pf.space_after, pf.space_before, pf.line_spacing = Pt(after), Pt(before), ls
            if align is not None:
                pf.alignment = align
            return s
        C = WD_ALIGN_PARAGRAPH.CENTER
        fc = mk("Figure Caption", 11, bold=True, align=C, after=12, before=2)
        tc = mk("Table Caption", 11, bold=True, align=C, after=4, before=8)
        tc.paragraph_format.keep_with_next = True
        mk("DIU Footer", 10, align=WD_ALIGN_PARAGRAPH.LEFT, after=0)
        th = mk("TOC Heading", 16, bold=True, align=C, after=12)
        th.paragraph_format.page_break_before = True
        mk("Code Block", 10, align=WD_ALIGN_PARAGRAPH.LEFT, after=6, ls=1.0)
        for lvl, ind in ((1, 0.0), (2, 0.3), (3, 0.6)):
            s = mk(f"toc {lvl}", 12 if lvl == 1 else 11, bold=(lvl == 1), align=WD_ALIGN_PARAGRAPH.LEFT,
                   after=2, ls=1.0)
            s.paragraph_format.left_indent = Inches(ind)
            s.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_W), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        s = mk("table of figures", 11, align=WD_ALIGN_PARAGRAPH.LEFT, after=3, ls=1.0)
        s.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_W), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    # ---------------- small writers ----------------
    def para(self, text="", align=None, size=None, bold=False, italic=False, before=0, after=6,
             ls=None, keep=False, style=None):
        p = self.doc.add_paragraph(style=style)
        if text:
            add_rich(p, self.res(text), size=size, bold=bold, italic=italic)
        pf = p.paragraph_format
        if align is not None:
            pf.alignment = align
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        if ls:
            pf.line_spacing = ls
        if keep:
            pf.keep_with_next = True
        return p

    def center(self, text, size=12, bold=False, before=0, after=4, italic=False):
        return self.para(text, WD_ALIGN_PARAGRAPH.CENTER, size, bold, italic, before, after, ls=1.0)

    def front_heading(self, text, first=False):
        p = self.doc.add_paragraph(style="Heading 1")
        p.add_run(text)
        # direct formatting as well as the style, so every major heading opens a new page in any editor
        p.paragraph_format.page_break_before = not first
        return p

    def plain_heading(self, text, first=False):
        p = self.doc.add_paragraph(style="TOC Heading")
        p.add_run(text)
        p.paragraph_format.page_break_before = not first
        return p

    def make_footer(self, section):
        section.footer.is_linked_to_previous = False
        p = section.footer.paragraphs[0]
        p.style = self.doc.styles["DIU Footer"]
        pPr = p._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        top = OxmlElement("w:top")
        for k, v in (("val", "single"), ("sz", "4"), ("space", "4"), ("color", "808080")):
            top.set(qn(f"w:{k}"), v)
        bdr.append(top)
        pPr.append(bdr)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
        r = p.add_run(self.meta.get("footer_text") or FOOTER_DEFAULT)
        run_font(r, size=10, italic=True)
        r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
        p.add_run("\t")
        add_field(p, "PAGE")
        for r in p.runs[1:]:
            run_font(r, size=10)

    def picture(self, path, width_in, alt=None):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run()
        pic = r.add_picture(str(path), width=Inches(width_in))
        if alt:
            pic._inline.docPr.set("descr", alt)
        return p

    # ---------------- tables ----------------
    def table(self, columns, rows, widths=None, font=10.5, center_cols=None, header_fill=HEADER_FILL,
              fill_fn=None, row_height=None, side=90, text_color_fn=None, bold_fn=None, header_text=None,
              fixed=False):
        n = len(columns)
        t = self.doc.add_table(rows=1, cols=n)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        cell_margins(t, left=side, right=side)
        if fixed and widths:
            tot = float(sum(widths))
            w, font = [TEXT_W * x / tot for x in widths], font
        else:
            w, font = col_widths(columns, rows, widths, font=font, side_in=side / 1440)
        if center_cols is None:
            center_cols = [i for i in range(n) if max([len(columns[i])] + [len(r[i]) for r in rows if i < len(r)]) <= 10]
        hdr = t.rows[0]
        row_flags(hdr, header=True)
        for i, c in enumerate(columns):
            cell = hdr.cells[i]
            cell.width = Inches(w[i])
            shade(cell, header_fill)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i else (WD_ALIGN_PARAGRAPH.LEFT if header_text else WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            add_rich(p, self.res(c), size=font, bold=True)
        for r in rows:
            row = t.add_row()
            row_flags(row)
            if row_height:
                row.height = Inches(row_height)
            ri = len(t.rows) - 2
            for i in range(n):
                cell = row.cells[i]
                cell.width = Inches(w[i])
                txt = r[i] if i < len(r) else ""
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (i in center_cols) else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                bold = bold_fn(ri, i, txt) if bold_fn else False
                add_rich(p, self.res(txt), size=font, bold=bold)
                if text_color_fn:
                    col = text_color_fn(ri, i, txt)
                    if col:
                        for run in p.runs:
                            run.font.color.rgb = RGBColor.from_string(col)
                if fill_fn:
                    f = fill_fn(ri, i, txt)
                    if f:
                        shade(cell, f)
        for i, col in enumerate(t.columns):
            col.width = Inches(w[i])
        keep_table_together(t)
        spacer = self.para("", after=0, ls=1.0)
        spacer.paragraph_format.space_before = Pt(0)
        for r in spacer.runs:
            r.font.size = Pt(4)
        return t

    def caption_table(self, num, title):
        p = self.doc.add_paragraph(style="Table Caption")
        add_rich(p, self.res(f"Table {num}: {title}"), size=11, bold=True)
        return p

    def caption_figure(self, num, title):
        p = self.doc.add_paragraph(style="Figure Caption")
        add_rich(p, self.res(f"Figure {num}: {title}"), size=11, bold=True)
        return p

    # ---- code listings: syntax highlighted (Pygments when installed) or a blank frame to fill by hand
    CODE_COLORS = {"Keyword": "0000C0", "Name.Builtin": "0000C0", "Keyword.Type": "0000C0",
                   "Literal.String": "A31515", "Literal.Number": "098658", "Comment": "008000",
                   "Name.Function": "795E26", "Name.Class": "267F99", "Name.Decorator": "AF00DB",
                   "Comment.Preproc": "AF00DB", "Operator.Word": "0000C0"}

    def _code_par(self, fill="F5F5F5", border="BFBFBF"):
        p = self.doc.add_paragraph(style="Code Block")
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        pPr.append(shd)
        bdr = OxmlElement("w:pBdr")
        for side in ("top", "left", "bottom", "right"):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), "4")
            e.set(qn("w:space"), "4")
            e.set(qn("w:color"), border)
            bdr.append(e)
        pPr.append(bdr)
        return p

    def _code_color(self, ttype):
        while ttype is not None and len(ttype):
            c = self.CODE_COLORS.get(".".join(ttype))
            if c:
                return c
            ttype = ttype.parent
        return None

    def block_code(self, b):
        title = b.get("title")
        if title:
            lab = self.para("", WD_ALIGN_PARAGRAPH.LEFT, 10, after=2, keep=True, ls=1.0)
            add_rich(lab, f"**Code:** `{title}`" if not b.get("lang") else f"**Code ({b['lang']}):** `{title}`", size=10)
        if b.get("blank"):
            p = self._code_par(fill="FFFFFF", border="808080")
            n = int(b.get("lines", 20))
            hint = b.get("text", "").strip() or f"Paste the source code{(' of ' + title) if title else ''} here."
            r = p.add_run(hint)
            run_font(r, name="Consolas", size=9.5)
            r.italic = True
            r.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
            for _ in range(max(1, n - 1)):
                r.add_break()
            return
        text = str(b.get("text", "")).expandtabs(4)
        p = self._code_par()
        lexer = None
        try:
            from pygments.lexers import get_lexer_by_name, guess_lexer
            lg = (b.get("lang") or "").lower()
            lg = {"arduino": "cpp", "ino": "cpp", "js": "javascript", "ts": "typescript", "c++": "cpp",
                  "sh": "bash", "shell": "bash", "kt": "kotlin"}.get(lg, lg)
            lexer = get_lexer_by_name(lg) if lg else None
        except Exception:
            lexer = None
        if lexer is None:
            parts = [(None, text)]
        else:
            parts = list(lexer.get_tokens(text))
            if parts and parts[-1][1].endswith("\n") and not text.endswith("\n"):
                parts[-1] = (parts[-1][0], parts[-1][1][:-1])
        for ttype, val in parts:
            segs = val.split("\n")
            for k, seg in enumerate(segs):
                if seg:
                    r = p.add_run(seg)
                    run_font(r, name="Consolas", size=9.5)
                    c = self._code_color(ttype) if ttype is not None else None
                    if c:
                        r.font.color.rgb = RGBColor.from_string(c)
                    if ttype is not None and str(ttype).startswith("Token.Comment"):
                        r.italic = True
                if k < len(segs) - 1:
                    p.add_run().add_break()

    def co_page(self):
        self.front_heading("COURSE & PROGRAM OUTCOME")
        self.para(f"The course {self.meta['course_code']} has the following course outcomes.")
        self.caption_table("1", "Course Outcome Statements")
        self.table(["CO's", "Statements"], [[c["co"], c["statement"]] for c in self.front["co_statements"]],
                   widths=[1, 8], center_cols=[0])
        self.caption_table("2", "Mapping of CO, PO, Blooms, KP and CEP")
        self.table(["CO", "PO", "Blooms", "KP", "CEP"],
                   [[c["co"], c["po"], c["blooms"], c["kp"], c["cep"]] for c in self.front["co_mapping"]],
                   center_cols=[0, 1, 2, 3, 4])
        pos = self.front.get("po_statements") or program_outcomes(self.front["co_mapping"])
        if pos:
            self.caption_table("3", "Program Outcome Statements")
            self.table(["PO's", "Statements"], [[x["po"], x["statement"]] for x in pos],
                       widths=[1, 8], center_cols=[0], fixed=True)
        self.para(f"The justification of this mapping is provided in {cep_refs(self.spec)}.")

    def block_check_table(self, b):
        spec = CHECK_SPECS[b["kind"]]
        checked = set(b.get("checked", []))
        self.caption_table(b["_num"], b["title"])
        if b.get("orientation", "horizontal") == "horizontal":  # DIU sample: attributes across, ticks below
            n = len(spec)
            t = self.doc.add_table(rows=2, cols=n)
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            cell_margins(t, left=40, right=40)
            w = TEXT_W / n
            size = 10.5 if n <= 5 else 8
            row_flags(t.rows[0], header=True)
            row_flags(t.rows[1])
            t.rows[1].height = Inches(0.45)
            for i, (code, label) in enumerate(spec):
                for rr in (0, 1):
                    t.rows[rr].cells[i].width = Inches(w)
                    t.rows[rr].cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                p = t.rows[0].cells[i].paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.15
                r = p.add_run(code)
                run_font(r, size=size)
                r.bold = True
                r.add_break()
                r2 = p.add_run(label)
                run_font(r2, size=size)
                q = t.rows[1].cells[i].paragraphs[0]
                q.alignment = WD_ALIGN_PARAGRAPH.CENTER
                q.paragraph_format.space_after = Pt(0)
                if code in checked:
                    rc = q.add_run(CHECK)
                    run_font(rc, size=14)
            for col in t.columns:
                col.width = Inches(w)
            keep_table_together(t)
            self.para("", after=4, ls=1.0)
            return
        head = {"ep": "Attribute of Complex Engineering Problem", "kp": "Knowledge Profile",
                "ea": "Attribute of Complex Engineering Activity"}[b["kind"]]
        rows = [[c, l, CHECK if c in checked else ""] for c, l in spec]
        self.table(["Code", head, "Mapped"], rows, widths=[0.9, 3.9, 1.0], font=10.5, center_cols=[0, 2],
                   fixed=True, fill_fn=lambda ri, ci, txt: "E2EFDA" if rows[ri][2] else None)

    def gap_table(self, cols, rows):
        """DIU gap table: Yes = green, No = red, Partial = amber; white header, bold feature names."""
        def fill(ri, ci, txt):
            return GAP_FILL.get(gap_norm(txt).lower()) if ci else None

        def color(ri, ci, txt):
            return GAP_TEXT.get(gap_norm(txt).lower()) if ci else None
        n_apps = len(cols) - 2
        widths = [2.3] + [1.0] * (len(cols) - 1)
        self.table(cols, rows, widths=widths, font=10 if n_apps <= 5 else 9, header_fill="FFFFFF",
                   fill_fn=fill, text_color_fn=color, center_cols=[], side=60, header_text=True)
        self.para("Yes: fully supported. Partial: limited, restricted to paid or admin tiers, or narrow in scope. "
                  "No: absent or out of scope.", WD_ALIGN_PARAGRAPH.LEFT, 9.5, italic=True, after=8, ls=1.0)

    def block_gap_analysis(self, b):
        self.para("Verification and Justification Notes", WD_ALIGN_PARAGRAPH.LEFT, 12, True, before=6, after=3,
                  keep=True, ls=1.15)
        for a in b["apps"]:
            p = self.doc.add_paragraph(style="List Bullet")
            basis = f" ({a['basis']})" if a.get("basis") else ""
            add_rich(p, f"**{a.get('name', '')}**{basis}: " + self.res(a.get("notes", "")), size=12)
        cols, rows = gap_rows(b)
        self.caption_table(b["_num"], b["title"])
        self.gap_table(cols, rows)
        notes = [f for f in b["features"] if f.get("proposed") != "Yes" and f.get("justification")]
        for f in notes:
            self.para(f"*{f['name']}* in the proposed system: {f['justification']}", after=4)
        if b.get("summary"):
            self.para("Gap Analysis Summary", WD_ALIGN_PARAGRAPH.LEFT, 12, True, before=6, after=3, keep=True, ls=1.15)
            self.para(b["summary"])

    def block_gantt(self, b):
        total = int(b.get("total_weeks", 16))
        g = int(b.get("group", 2))
        groups = [(s, min(s + g - 1, total)) for s in range(1, total + 1, g)]
        has_owner = any(t.get("owner") for t in b.get("tasks", []))
        cols = ["Task"] + (["Owner"] if has_owner else []) + [f"Wk\n{s}\u2013{e}" for s, e in groups]
        rows = []
        for t in b.get("tasks", []):
            row = [str(t.get("name", ""))] + ([str(t.get("owner", ""))] if has_owner else []) + [""] * len(groups)
            rows.append(row)
        lead = 2 if has_owner else 1
        tasks = b.get("tasks", [])

        def fill(ri, ci, _txt):
            if ci < lead:
                return None
            s, e = groups[ci - lead]
            a, z = tasks[ri].get("weeks", [0, 0])
            return GANTT_FILL if (a <= e and z >= s) else None
        task_w = 1.55 if has_owner else 2.4
        owner_w = 1.05
        wk = (TEXT_W - task_w - (owner_w if has_owner else 0)) / len(groups)
        widths = [task_w] + ([owner_w] if has_owner else []) + [wk] * len(groups)
        cols = ["Task"] + (["Owner"] if has_owner else []) + [f"W{s}\u2060\u2013\u2060{e}" if s != e else f"W{s}" for s, e in groups]
        self.caption_table(b["_num"], b["title"])
        self.table(cols, rows, widths=widths, font=8.5 if len(groups) <= 8 else 7.5, fill_fn=fill,
                   center_cols=list(range(lead, len(cols))), side=40, fixed=True)

    # ---------------- table of contents ----------------
    def toc_block(self, instr, entries, level_style):
        if not entries:
            return
        last = len(entries) - 1
        for i, e in enumerate(entries):
            style = level_style(e)
            p = self.doc.add_paragraph(style=style)
            if i == 0:
                self._fld(p, "begin")
                r = p.add_run()
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = f" {instr} "
                r._r.append(it)
                self._fld(p, "separate")
            r = p.add_run(e["text"])
            run_font(r, size=12 if style == "toc 1" else 11, bold=(style == "toc 1") or None)
            pg = self.page_of(e["key"])
            if pg != "":
                p.add_run("\t" + pg)
            if i == last:
                self._fld(p, "end")

    @staticmethod
    def _fld(p, kind):
        r = p.add_run()
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), kind)
        r._r.append(e)

    # ---------------- cover ----------------
    def cover(self):
        m, mode = self.meta, self.mode
        team = m["team"]
        sup, cos = m["supervisor"], m.get("co_supervisor")
        if mode == "A":
            self.center(m["title"], 20, True, before=36, after=14)
            self.center("By", 13, True, after=6)
            for t in team:
                self.center(f"{t['name']} (ID: {t['id']})", 13, False, after=3)
            self.center("FINAL YEAR DESIGN PROJECT REPORT", 16, True, before=16, after=6)
            self.center("This Report Presented in Partial Fulfillment of the Requirements for the Degree of "
                        "Bachelor of Science in Computer Science and Engineering", 12, after=10)
            for label, s in (("Supervised by", sup), ("Co-Supervised by", cos)):
                if s:
                    self.center(label, 12, True, before=4, after=2)
                    self.center(s["name"], 12, True, after=0)
                    self.center(s["designation"], 12, after=0)
                    self.center(f"{DEPT}, {UNI}", 11, after=4)
        elif mode == "D":
            self.center(m["title"], 20, True, before=40, after=22)
            self.center(m.get("report_label") or "Industry Activity Report", 15, True, after=18)
            line = self.para("", WD_ALIGN_PARAGRAPH.CENTER, ls=1.15, after=18)
            if m.get("statement"):
                add_rich(line, self.res(m["statement"]), size=12)
            else:
                activity = m.get("activity", "industry activity")
                add_rich(line, f"This report represents the {activity} of {m['course_title']} Course instructed by "
                               f"**{sup['name']}**, {sup['designation']}, {DEPT}", size=12)
            self.table([m.get("team_heading", "Collaborators Name"), "Student ID"],
                       [[x["name"], x["id"]] for x in team], widths=[3, 2], font=11.5, center_cols=[0, 1],
                       fixed=True, side=90)
        else:
            self.center(m["title"], 20, True, before=48, after=18)
            self.center("Submitted By", 14, True, after=6)
            t = self.table(["Student Name", "Student ID"], [[x["name"], x["id"]] for x in team],
                           widths=[3, 2], font=11, center_cols=[0, 1])
            label = "MINI LAB PROJECT REPORT" if mode == "C" else "LAB PROJECT REPORT"
            self.center(label, 16, True, before=14, after=6)
            line = self.para("", WD_ALIGN_PARAGRAPH.CENTER, ls=1.0, after=10)
            line.add_run("This Report is Presented in Partial Fulfillment of the course ")
            r = line.add_run(f"{m['course_code']}: {m['course_title']}")
            r.bold = True
            line.add_run(f" in the {DEPT}")
            for r in line.runs:
                run_font(r, size=12, bold=r.bold)
        self.para("", after=0, ls=1.0)
        if self.logo.exists():
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.add_run().add_picture(str(self.logo), width=Inches(1.25))
        self.center("DAFFODIL INTERNATIONAL UNIVERSITY", 16, True, before=8, after=2)
        self.center("Dhaka, Bangladesh", 13, True, after=2)
        if mode == "D":
            self.center(f"Submitted on: {m['date']}", 12, True, before=14, after=0)
        else:
            self.center(m["date"], 12, True, after=0)

    # ---------------- front matter pages ----------------
    def sig_block(self, label, who):
        self.para(label, WD_ALIGN_PARAGRAPH.LEFT, 12, True, before=8, after=2, ls=1.0, keep=True)
        self.para("_" * 28, WD_ALIGN_PARAGRAPH.LEFT, 12, before=14, after=0, ls=1.0, keep=True)
        self.para(who["name"], WD_ALIGN_PARAGRAPH.LEFT, 12, True, after=0, ls=1.0, keep=True)
        self.para(who["designation"], WD_ALIGN_PARAGRAPH.LEFT, 12, after=0, ls=1.0, keep=True)
        self.para(DEPT, WD_ALIGN_PARAGRAPH.LEFT, 12, after=0, ls=1.0, keep=True)
        self.para(UNI, WD_ALIGN_PARAGRAPH.LEFT, 12, after=4, ls=1.0)

    def submitted_grid(self):
        team = self.meta["team"]
        rows = (len(team) + 1) // 2
        t = self.doc.add_table(rows=rows, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        no_borders(t)
        for idx, m in enumerate(team):
            cell = t.rows[idx // 2].cells[idx % 2]
            cell.width = Inches(TEXT_W / 2)
            lines = [("", False, 20), ("_" * 26, False, 0), (m["name"], True, 0),
                     (f"ID: {m['id']}", False, 0), ("Dept. of CSE, DIU", False, 0)]
            first = True
            for txt, bold, before in lines:
                p = cell.paragraphs[0] if first else cell.add_paragraph()
                first = False
                p.paragraph_format.space_before = Pt(before)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                if txt:
                    add_rich(p, txt, size=12, bold=bold)
                else:
                    p.add_run("")
        for i in range(2):
            t.columns[i].width = Inches(TEXT_W / 2)

    def approval_page(self, first):
        m = self.meta
        self.front_heading("APPROVAL", first)
        names = join_names([x["name"] for x in m["team"]])
        self.para(f"This Project titled \u201c{m['title']},\u201d submitted by {names} to the {DEPT}, {UNI}, "
                  "has been accepted as satisfactory for the partial fulfillment of the requirements for the degree of "
                  "B.Sc. in Computer Science and Engineering and approved as to its style and contents. "
                  f"The presentation was held on {m['presentation_date']}.", after=12)
        self.para("BOARD OF EXAMINERS", WD_ALIGN_PARAGRAPH.CENTER, 13, True, before=6, after=6, ls=1.0, keep=True)
        roles = ["Board Chairman", "Internal Examiner 1", "Internal Examiner 2", "External Examiner"]
        given = {e.get("role"): e for e in m.get("examiners", [])}
        t = self.doc.add_table(rows=4, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        no_borders(t)
        for i, role in enumerate(roles):
            cell = t.rows[i].cells[0]
            cell.width = Inches(TEXT_W)
            e = given.get(role)
            lines = [("", False, 22), ("_" * 34, False, 0)]
            if e and e.get("name"):
                lines.append((e["name"], True, 0))
            lines.append((role, not (e and e.get("name")), 0))
            if e and e.get("designation"):
                lines.append((e["designation"], False, 0))
            else:
                lines.append((f"Department of CSE, FSIT, {UNI}", False, 0))
            first = True
            for txt, bold, before in lines:
                p = cell.paragraphs[0] if first else cell.add_paragraph()
                first = False
                p.paragraph_format.space_before = Pt(before)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                if txt:
                    add_rich(p, txt, size=12, bold=bold)
        t.columns[0].width = Inches(TEXT_W)

    def declaration_page(self, first):
        m, mode = self.meta, self.mode
        sup, cos = m["supervisor"], m.get("co_supervisor")
        self.front_heading("DECLARATION", first)
        if mode == "A":
            self.para(f"We hereby declare that this project has been done by us under the supervision of "
                      f"**{sup['name']}**, **{sup['designation']}**, {DEPT}, {UNI}. We also declare that neither this project "
                      "nor any part of this project has been submitted elsewhere for the award of any degree or diploma.")
            self.sig_block("Supervised by:", sup)
            if cos:
                self.sig_block("Co-Supervised by:", cos)
            self.para("Submitted by:", WD_ALIGN_PARAGRAPH.LEFT, 12, True, before=8, after=2, ls=1.0, keep=True)
        else:
            self.para(f"We hereby declare that this lab project has been done by us under the supervision of "
                      f"**{sup['name']}**, **{sup['designation']}**, {DEPT}, {UNI}. We also declare that neither this project "
                      "nor any part of this project has been submitted elsewhere as lab projects.")
            self.sig_block("Submitted To:", sup)
            self.para("Submitted by", WD_ALIGN_PARAGRAPH.LEFT, 12, True, before=8, after=2, ls=1.0, keep=True)
        self.submitted_grid()

    def default_acknowledgements(self):
        m, mode = self.meta, self.mode
        sup = m["supervisor"]
        label = "Final Year Design Project (FYDP)" if mode == "A" else "lab project"
        field = f" in the field of {m['field']}" if m.get("field") else ""
        return [
            "This work would not have been possible without the support and contributions of many individuals. "
            "We are deeply grateful to everyone who assisted us in one way or another.",
            f"First, we express our gratitude to the Almighty for His blessings, which made it possible for us to "
            f"complete this {label}, {m['title']}, successfully.",
            f"We are grateful to {sup['name']}, {sup['designation']}, {DEPT}, {UNI}, Dhaka, Bangladesh, for the "
            f"guidance and supervision that carried this work through every stage. The knowledge and interest of our "
            f"supervisor{field} shaped the direction of this project, and the patient feedback on our drafts "
            "improved its quality.",
            f"We also thank the Head of the {DEPT}, and the faculty members and staff of the department, "
            f"{UNI}, for their help in completing this project.",
            f"We thank our course-mates at {UNI} for the discussions that supported our coursework.",
            "Finally, we acknowledge with respect the constant support and patience of our parents.",
        ]

    def front_matter(self):
        mode = self.mode
        first = True
        if mode == "D":
            if self.front.get("acknowledgements"):
                self.front_heading("ACKNOWLEDGEMENTS", first)
                first = False
                for ptxt in self.front["acknowledgements"]:
                    self.para(ptxt)
            if self.front.get("abstract"):
                self.front_heading("ABSTRACT", first)
                first = False
                self.para(self.front["abstract"])
                kw = self.front.get("keywords")
                if kw:
                    p = self.para("", after=6)
                    add_rich(p, "**Keywords:** " + ", ".join(kw))
            self.plain_heading("Table of Contents", first)
            self.toc_block('TOC \\o "1-3" \\h \\z \\u', self.plan["toc"], lambda e: f"toc {e['level']}")
            if self.plan["lof"]:
                self.plain_heading("List of Figures")
                self.toc_block('TOC \\h \\z \\t "Figure Caption,1"', self.plan["lof"], lambda e: "table of figures")
            if self.plan["lot"]:
                self.plain_heading("List of Tables")
                self.toc_block('TOC \\h \\z \\t "Table Caption,1"', self.plan["lot"], lambda e: "table of figures")
            return
        if mode == "A":
            self.approval_page(first)
            first = False
        self.declaration_page(first)
        first = False
        if mode in ("A", "B"):
            if has_co(self.spec):
                self.co_page()
            self.front_heading("ACKNOWLEDGEMENTS")
            for ptxt in self.front.get("acknowledgements") or self.default_acknowledgements():
                self.para(ptxt)
            self.front_heading("ABSTRACT")
            self.para(self.front["abstract"])
            kw = self.front.get("keywords")
            if kw:
                p = self.para("", after=6)
                add_rich(p, "**Keywords:** " + ", ".join(kw))
        else:
            self.co_page()
        self.plain_heading("Table of Contents")
        self.toc_block('TOC \\o "1-3" \\h \\z \\u', self.plan["toc"],
                       lambda e: f"toc {e['level']}")
        if mode in ("A", "B"):
            if self.plan["lof"]:
                self.plain_heading("List of Figures")
                self.toc_block('TOC \\h \\z \\t "Figure Caption,1"', self.plan["lof"], lambda e: "table of figures")
            if self.plan["lot"]:
                self.plain_heading("List of Tables")
                self.toc_block('TOC \\h \\z \\t "Table Caption,1"', self.plan["lot"], lambda e: "table of figures")

    # ---------------- body ----------------
    def figure_block(self, b):
        p = Path(b["path"])
        if not p.is_absolute():
            p = self.base / p
        img, w, h = prep_image(p, self.tmp, max_px=2400 if b.get("_natural") else 1800)
        if b.get("_natural"):
            # generated diagrams print at their designed size so every label keeps the same font size
            with Image.open(p) as im0:
                nat_w, nat_h = im0.width / 220.0, im0.height / 220.0
            width = min(float(b.get("max_width_in", TEXT_W - 0.05)), TEXT_W - 0.05, nat_w)
            if width * nat_h / nat_w > 7.4:
                width = 7.4 * nat_w / nat_h
        else:
            width = min(float(b.get("max_width_in", 5.5)), 5.5)
            width = min(width, max(3.0, w / 110.0))
            if width * h / w > 6.2:
                width = 6.2 / (h / w)
        pic = self.picture(img, width, alt=b["title"])
        pic.paragraph_format.keep_with_next = True
        pic.paragraph_format.space_before = Pt(6)
        pic.paragraph_format.space_after = Pt(2)
        self.caption_figure(b["_num"], b["title"])

    def block(self, b):
        ty = b.get("type")
        if ty == "p":
            self.para(b["text"])
        elif ty in ("h2", "h3"):
            p = self.doc.add_paragraph(style="Heading 2" if ty == "h2" else "Heading 3")
            p.add_run(self.res(b["text"]))
            if ty == "h2" and (b.get("new_page") or (self.meta.get("h2_new_page") and not self._first_h2)):
                p.paragraph_format.page_break_before = True
            if ty == "h2":
                self._first_h2 = False
        elif ty == "h4":
            self.para(b["text"], WD_ALIGN_PARAGRAPH.LEFT, 12, True, before=6, after=3, keep=True, ls=1.15)
        elif ty == "bullets":
            for it in b["items"]:
                p = self.doc.add_paragraph(style="List Bullet")
                add_rich(p, self.res(it), size=12)
        elif ty == "numbered":
            for i, it in enumerate(b["items"], 1):
                p = self.para("", WD_ALIGN_PARAGRAPH.JUSTIFY, after=3)
                p.paragraph_format.left_indent = Inches(0.5)
                p.paragraph_format.first_line_indent = Inches(-0.3)
                p.paragraph_format.tab_stops.add_tab_stop(Inches(0.5))
                add_rich(p, f"{i}.\t" + self.res(it), size=12)
        elif ty == "figure":
            self.figure_block(b)
        elif ty == "table" and b.get("kind") == "gap":
            self.caption_table(b["_num"], b["title"])
            self.gap_table(b["columns"], b["rows"])
        elif ty == "table":
            self.caption_table(b["_num"], b["title"])
            self.table(b["columns"], b["rows"], widths=b.get("widths"), font=float(b.get("font", 10.5)))
        elif ty == "check_table":
            self.block_check_table(b)
        elif ty == "gap_analysis":
            self.block_gap_analysis(b)
        elif ty == "gantt":
            self.block_gantt(b)
        elif ty == "code":
            self.block_code(b)
        elif ty == "page_break":
            self.doc.add_page_break()

    def chapters(self):
        for ci, ch in enumerate(self.spec["chapters"], 1):
            p = self.doc.add_paragraph(style="Heading 1")
            p.paragraph_format.page_break_before = ci != 1   # chapter 1 follows a section break
            p.add_run(f"Chapter {ci}")
            p.add_run().add_break()
            p.add_run(ch["title"])
            self._first_h2 = True
            if ch.get("outline"):
                self.para(ch["outline"])
            for b in ch["blocks"]:
                self.block(b)
        refs = self.spec.get("references", [])
        if refs:
            hp = self.doc.add_paragraph(style="Heading 1")
            hp.paragraph_format.page_break_before = True
            hp.add_run("References")
            for i, r in enumerate(refs, 1):
                p = self.para("", WD_ALIGN_PARAGRAPH.JUSTIFY, 12, after=6, ls=1.15)
                p.paragraph_format.left_indent = Inches(0.45)
                p.paragraph_format.first_line_indent = Inches(-0.45)
                p.paragraph_format.tab_stops.add_tab_stop(Inches(0.45))
                add_rich(p, f"[{i}]\t{r}", size=12)

    # ---------------- assemble ----------------
    def build(self, update_prompt=False):
        d = self.doc
        self.setup_styles()
        setup_page(d.sections[0])
        self.cover()
        s2 = d.add_section(WD_SECTION.NEW_PAGE)
        setup_page(s2)
        set_page_numbering(s2, "lowerRoman", 1)
        self.make_footer(s2)
        self.front_matter()
        s3 = d.add_section(WD_SECTION.NEW_PAGE)
        setup_page(s3)
        set_page_numbering(s3, "decimal", 1)
        self.make_footer(s3)
        self.chapters()
        cp = d.core_properties
        cp.title = self.meta["title"]
        cp.author = ", ".join(m["name"] for m in self.meta["team"])
        cp.subject = self.meta.get("report_label") or MODE_NAMES[self.mode]
        z = d.settings.element.find(qn("w:zoom"))
        if z is not None and z.get(qn("w:percent")) is None:
            z.set(qn("w:percent"), "100")
        if update_prompt:
            el = OxmlElement("w:updateFields")
            el.set(qn("w:val"), "true")
            insert_before(d.settings.element, el, ["w:hdrShapeDefaults", "w:footnotePr", "w:endnotePr",
                                                   "w:compat", "w:docVars", "w:rsids", "m:mathPr"])
        return d


# --------------------------------------------------------------------------
# Pagination probe (optional): exact page numbers for TOC / LoF / LoT
# --------------------------------------------------------------------------
def soffice_cmd():
    env = os.environ.get("DIU_SOFFICE_CMD")
    if env:
        return shlex.split(env)
    for name in ("soffice", "libreoffice"):
        p = shutil.which(name)
        if p:
            return [p]
    return None


def docx_to_pages(docx_path, tmp):
    cmd = soffice_cmd()
    if not cmd or not shutil.which("pdftotext"):
        return None
    try:
        subprocess.run(cmd + ["--headless", "--convert-to", "pdf", "--outdir", str(tmp), str(docx_path)],
                       check=True, capture_output=True, timeout=300)
        pdf = Path(tmp) / (Path(docx_path).stem + ".pdf")
        out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True,
                             text=True, timeout=120).stdout
    except Exception:
        return None
    pages = out.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages or None


def find_pages(pages, plan, first_front):
    lines = [[l.strip() for l in p.splitlines() if l.strip()] for p in pages]
    body = next((i for i, l in enumerate(lines) if l and l[0] == "Chapter 1"), None)
    if body is None:
        return None
    front = next((i for i in range(body) if lines[i] and lines[i][0] == first_front), None)
    if front is None:
        return None
    pm = {}

    def label(i):
        return roman(i - front + 1) if i < body else str(i - body + 1)
    for e in plan["toc"]:
        hit = None
        if e["kind"] == "chapter":
            hit = next((i for i in range(body, len(lines)) if lines[i] and lines[i][0] == f"Chapter {e['n']}"), None)
        elif e["kind"] == "front":
            hit = next((i for i in range(front, body) if lines[i] and lines[i][0] == e["text"]), None)
        else:
            t = e["text"]
            key = t[:35]
            hit = next((i for i in range(body, len(lines))
                        if any((l == t) or (len(t) > 35 and l.startswith(key)) for l in lines[i])), None)
        if hit is not None:
            pm[e["key"]] = label(hit)
    for e in plan["lof"] + plan["lot"]:
        hit = next((i for i in range(body, len(lines)) if any(l.startswith(e["prefix"]) for l in lines[i])), None)
        if hit is not None:
            pm[e["key"]] = label(hit)
    return pm


def build_report(spec, base, out, logo=None, paginate=True):
    tmp = tempfile.mkdtemp(prefix="diu_build_")
    pm = None
    if paginate:
        probe_doc = Builder(spec, base, logo, probe=True).build()
        probe_path = Path(tmp) / "probe.docx"
        probe_doc.save(probe_path)
        pages = docx_to_pages(probe_path, tmp)
        if pages:
            pm = find_pages(pages, Builder(spec, base, logo).plan, first_front_marker(spec))
    final = Builder(spec, base, logo, page_map=pm).build(update_prompt=(pm is None))
    final.save(out)
    return pm is not None


# --------------------------------------------------------------------------
# Demo / self-test data (fictional project, synthetic images)
# --------------------------------------------------------------------------
def _demo_image(path, label, size=(1100, 640), accent=(26, 71, 153)):
    from PIL import ImageDraw
    im = Image.new("RGB", size, (245, 247, 250))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, size[0] - 20, size[1] - 20], outline=accent, width=6)
    d.rectangle([20, 20, size[0] - 20, 110], fill=accent)
    d.text((50, 55), label, fill=(255, 255, 255))
    for i in range(3):
        d.rectangle([80 + i * 330, 200, 330 + i * 330, 420], outline=accent, width=4)
        d.text((120 + i * 330, 300), f"Component {i + 1}", fill=(30, 30, 30))
    im.save(path)


def demo_diagram(kind, title, did=None):
    import diagrams as dg
    d = json.loads(json.dumps(dg.EXAMPLES[kind]))
    d.pop("note", None)
    if kind == "chart":
        d["source"] = "synthetic self-test values generated by the demo; replace with measured data"
    return {"type": "diagram", "id": did or kind, "title": title, "diagram": d}


def demo_gap(topic="attendance"):
    """Demo gap tables sized like the DIU sample (5 apps x 14 features)."""
    if topic == "blood":
        apps = [("App 1", "A hospital blood bank portal; it lists stock per group but requests are made by phone."),
                ("App 2", "A donor social group page; posts reach many donors but nothing is matched or tracked."),
                ("App 3", "A national donor app with donor search by group and area and an SMS gateway."),
                ("App 4", "A volunteer organisation website with a donor list kept as a shared spreadsheet."),
                ("App 5", "A paid hospital information system module; inventory is complete but staff-only.")]
        F = [("Donor registration", "Yes Yes Yes Yes Yes", "Yes"),
             ("Search donors by blood group", "Partial Partial Yes Yes Yes", "Yes"),
             ("Search donors by location", "No Partial Yes Partial No", "Yes"),
             ("Blood stock view", "Yes No No No Yes", "Yes"),
             ("Online blood request", "No Partial Yes No Partial", "Yes"),
             ("Automatic donor matching", "No No Partial No No", "Yes"),
             ("Donation eligibility check", "No No Partial No Yes", "Yes"),
             ("SMS or e-mail alerts to donors", "No No Yes No Partial", "Yes"),
             ("Request status tracking", "No No Partial No Yes", "Yes"),
             ("Donation history", "Partial No Yes Partial Yes", "Yes"),
             ("Hospital verification of requests", "Yes No No No Yes", "Yes"),
             ("Admin dashboard and reports", "Partial No Partial No Yes", "Yes"),
             ("Mobile application", "No Yes Yes No No", "No"),
             ("Free to use", "Yes Yes Yes Yes No", "Yes")]
        summary = ("{tab:gap} compares five existing blood donation tools against fourteen features. Donor "
                   "registration and donor search by blood group are common, but the tools leave the matching "
                   "step to people: none of them pairs a request with eligible donors automatically, and only "
                   "one checks the time since a donor last gave blood. Request tracking is also limited to the "
                   "paid hospital module. The proposed system closes these gaps by matching each request to "
                   "eligible donors by group, location and last donation date, by alerting those donors and by "
                   "showing the request status until it is fulfilled. The existing national app remains ahead "
                   "on mobile access, which the proposed web system lists as future work.")
        just = {"Mobile application": "a native mobile application is outside the scope of this project and "
                                      "is listed as future work; the web interface is responsive."}
    else:
        apps = [("App 1", "Records attendance per session but has no student view and no percentage report."),
                ("App 2", "A spreadsheet template; totals are manual and only the owner can edit it."),
                ("App 3", "A paid school suite; reports exist but only on the administrator tier."),
                ("App 4", "A mobile roll-call tool that exports CSV files and offers no reports."),
                ("App 5", "A learning platform module that logs attendance only for online classes.")]
        F = [("Per-session attendance", "Yes Partial Yes Yes Partial", "Yes"),
             ("Class and course setup", "Yes Partial Yes Yes Yes", "Yes"),
             ("Attendance percentage report", "No Partial Partial No No", "Yes"),
             ("Student self-service view", "No No Yes No Yes", "Yes"),
             ("Low-attendance alerts", "No No Partial No No", "Yes"),
             ("Offline use", "Yes Yes No Yes No", "Yes"),
             ("Edit history of changes", "No No Yes No Partial", "Yes"),
             ("Export to CSV or PDF", "Partial Yes Yes Yes Partial", "Yes"),
             ("Search and filter records", "Partial Yes Yes No Yes", "Yes"),
             ("Role-based login", "Partial No Yes No Yes", "Yes"),
             ("Monthly summary chart", "No Partial Yes No No", "Yes"),
             ("Backup and restore", "No Partial Yes Partial Yes", "Yes"),
             ("Multi-teacher access", "No No Yes No Yes", "No"),
             ("Free to use", "Yes Yes No Yes Partial", "Yes")]
        summary = ("{tab:gap} compares five attendance tools against fourteen features. The tools record "
                   "attendance reliably, but they rarely turn the records into information a teacher can act on. "
                   "Only one tool offers a percentage report, and it restricts the report to a paid administrator "
                   "tier, while none of the free tools warns a teacher about low attendance. The proposed system "
                   "closes these gaps by computing the percentage of every student after each session, by "
                   "flagging students below the threshold and by drawing a monthly summary chart. It also keeps "
                   "offline use, which the web-based tools lose. Multi-teacher access remains a gap in the "
                   "prototype and is recorded as future work.")
        just = {"Multi-teacher access": "shared access is planned future work because the prototype stores "
                                        "records on one machine."}
    feats = []
    for name, vals, prop in F:
        f = {"name": name, "values": vals.split(), "proposed": prop}
        if name in just:
            f["justification"] = just[name]
        feats.append(f)
    return {"type": "gap_analysis", "id": "gap", "title": "Feature-Level Gap Analysis",
            "apps": [{"name": n, "basis": "demo", "notes": t} for n, t in apps],
            "features": feats, "summary": summary}


def make_demo(outdir, mode="C"):
    if mode == "D":
        return make_demo_d(outdir)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    _demo_image(out / "architecture.png", "Layered architecture (synthetic demo image)")
    _demo_image(out / "login.png", "Login screen (synthetic demo image)", accent=(82, 181, 72))
    P = lambda t: {"type": "p", "text": t}
    DG = demo_diagram
    H2 = lambda t: {"type": "h2", "text": t}
    H3 = lambda t: {"type": "h3", "text": t}
    team = [{"name": "Demo Student One", "id": "000-00-001"}, {"name": "Demo Student Two", "id": "000-00-002"}]
    meta = {"title": "Demo Attendance Tracker", "date": "August 15, 2026", "team": team,
            "supervisor": {"name": "Demo Supervisor", "designation": "Lecturer"},
            "co_supervisor": {"name": "Demo Co-Supervisor", "designation": "Assistant Professor"} if mode == "A" else None,
            "course_code": "CSE000", "course_title": "Demo Programming Lab", "presentation_date": "26-01-2026",
            "field": "attendance management systems"}
    intro = [H2("1.1 Introduction"), P("The Demo Attendance Tracker records class attendance in a desktop application. "
             "Teachers mark attendance and students view their own records."),
             H2("1.2 Motivation"), P("Paper registers are slow to total and easy to lose, which motivated a digital record."),
             H2("1.3 Objectives"), {"type": "bullets", "items": ["Record attendance per class session.",
                                                                    "Report attendance percentage per student."]},
             H2("1.4 Methodology"), P("Development followed short iterations, and each module was tested before integration."),
             H2("1.5 Project Outcome"), P("The outcome is a working prototype with a login screen and an attendance report."),
             H2("1.6 Organization of the Report"), P("Each later chapter is introduced by a short outline of its contents.")]
    arch = [H3("3.1.2 System Design") if mode != "C" else H3("2.1.2 Proposed Methodology/System Design"),
            P("The layered structure is shown in {fig:arch}, where the interface calls a service layer and the "
              "service layer reads and writes the data files."),
            DG("component", "Component Diagram of the Layered Architecture", "arch")]
    shot = [P("The sign-in view in {fig:login} shows the email field, the password field and the login button."),
            {"type": "figure", "id": "login", "path": "login.png", "title": "Login Screen"}]
    ref_cite = " The first problem statement draws on earlier work [1]."
    refs = ["[Citation Needed: verify real IEEE source on attendance tracking systems]"]
    ep_rows = [P("EP1 (Depth of Knowledge): the system combines object-oriented design with file persistence."),
               P("EP2 (Range of Conflicting Requirements): fast screens and consistent files had to be balanced.")]
    ea_rows = [P("EA1 (Range of Resources): the team used a standard JDK, a code editor and a shared repository.")]
    lim = lambda n: [H2(f"{n}.1 Summary"), P("The prototype records attendance and reports percentages."),
                     H2(f"{n}.2 Limitation"), P("The prototype runs on one machine and has no automated test suite."),
                     H2(f"{n}.3 Future Work"), P("A shared database would allow several teachers to work at once.")]
    if mode == "C":
        chapters = [
            {"title": "Introduction", "outline": "This chapter states the problem and the objectives of the project.",
             "blocks": intro[:6] + [H2("1.4 Feasibility Study"), P("A desktop application with plain files needs no server."),
                                    H2("1.5 Gap Analysis"), P("Existing registers do not give instant totals." + ref_cite),
                                    H2("1.6 Project Outcome"), P("The outcome is a working prototype.")]},
            {"title": "Proposed Methodology/Architecture",
             "outline": "This chapter presents the requirements, the design and the work plan.",
             "blocks": [H2("2.1 Requirement Analysis & Design Specification"), H3("2.1.1 Overview"),
                        P("Two actors, teacher and student, were identified."), *arch,
                        P("The classes are shown in {fig:class} and the main workflow in {fig:activity}."),
                        DG("class", "Class Diagram"), DG("activity", "Activity Diagram"),
                        P("The order of calls when a teacher saves attendance is shown in {fig:sequence}."),
                        DG("sequence", "Sequence Diagram"),
                        H3("2.1.3 UI Design"), *shot,
                        H2("2.2 Overall Project Plan"),
                        P("{tab:team} lists the modules owned by each member."),
                        {"type": "table", "id": "team", "kind": "team", "title": "Division of Implementation Work",
                         "columns": ["Team Member", "Module Owned", "Key Files"],
                         "rows": [[team[0]["name"], "Data layer", "storage/"], [team[1]["name"], "Interface", "view/"]]}]},
            {"title": "Implementation and Results", "outline": "This chapter describes the implementation and the results.",
             "blocks": [H2("3.1 Implementation"), P("The application uses Java 17 and Swing."), P("The percentage of each student is computed by the method below."), {"type": "code", "text": "public double percentage(Student s) {\n    int held = sessions.size();\n    return held == 0 ? 0 : 100.0 * s.attended() / held;\n}"},
                        H2("3.2 Performance Analysis"), P("Marking one class of 60 students takes one pass over a list."),
                        H2("3.3 Results and Discussion"), P("All attendance workflows completed without error.")]},
            {"title": "Engineering Standards and Mapping",
             "outline": "This chapter discusses impact, project management and the mapping to outcomes.",
             "blocks": [H2("4.1 Impact on Society, Environment and Sustainability"),
                        H3("4.1.1 Impact on Life"), P("Teachers save time during roll calls."),
                        H3("4.1.2 Impact on Society & Environment"), P("The application reduces paper use."),
                        H3("4.1.3 Ethical Aspects"), P("Only names and attendance marks are stored."),
                        H3("4.1.4 Sustainability Plan"), P("The layered code allows later changes to storage."),
                        H2("4.2 Project Management and Team Work"),
                        P("{tab:budget} lists the resources used."),
                        {"type": "table", "id": "budget", "kind": "budget", "title": "Resource Cost in BDT",
                         "columns": ["Resource", "Estimated Cost (BDT)", "Description"],
                         "rows": [["Laptops", "130000", "Two laptops used for development"],
                                  ["Internet", "2000", "Data used during development"]]},
                        H2("4.3 Complex Engineering Problem"), H3("4.3.1 Mapping of Program Outcome"),
                        P("{tab:po} justifies the program outcomes."),
                        {"type": "table", "id": "po", "kind": "po", "title": "Justification of Program Outcomes",
                         "columns": ["PO's", "Justification"],
                         "rows": [["PO1", "The project applies object-oriented design and file handling."],
                                  ["PO2", "The attendance problem was analysed and formulated as classes and records."]]},
                        H3("4.3.2 Complex Problem Solving"), P("{tab:ep} marks the attributes addressed."),
                        {"type": "check_table", "id": "ep", "kind": "ep", "title": "Mapping with Complex Problem Solving",
                         "checked": ["EP1", "EP2"]}, *ep_rows,
                        H3("4.3.3 Engineering Activities"), P("{tab:ea} marks the activities addressed."),
                        {"type": "check_table", "id": "ea", "kind": "ea", "title": "Mapping with Complex Engineering Activities",
                         "checked": ["EA1"]}, *ea_rows]},
            {"title": "Conclusion", "outline": "This chapter summarizes the work, its limits and next steps.",
             "blocks": lim(5)}]
        front = {"co_statements": [{"co": "CO1", "statement": "Define classes and objects for a given problem."},
                                   {"co": "CO2", "statement": "Apply object-oriented programming in Java."}],
                 "co_mapping": [{"co": "CO1", "po": "PO1", "blooms": "C1, C2", "kp": "KP3", "cep": "EP1, EP3"},
                                {"co": "CO2", "po": "PO2", "blooms": "C2", "kp": "KP3", "cep": "EP1, EP3"}]}
    else:
        lit = {"type": "table", "id": "lit", "kind": "literature", "title": "Summary of Literature Reviewed",
               "columns": ["Author(s)", "Year", "Title", "Methodology", "Key Findings"],
               "rows": [["[Citation Needed: verify real IEEE source on attendance tracking]", "", "", "", ""]] * 10,
               "widths": [3, 1, 3, 3, 3]}
        gap = demo_gap()
        fr = {"type": "table", "id": "fr", "kind": "fr", "title": "Functional Requirements",
              "columns": ["ID", "Functional Requirement"],
              "rows": [["FR-1", "The system shall let a teacher mark attendance for a class session."]]}
        nfr = {"type": "table", "id": "nfr", "kind": "nfr", "title": "Non-Functional Requirements",
               "columns": ["ID", "Non-Functional Requirement"],
               "rows": [["NFR-1", "A class of 60 students shall be saved in under two seconds."]]}
        gantt = {"type": "gantt", "id": "plan", "title": "Task Allocation and Project Timeline", "total_weeks": 16,
                 "tasks": [{"name": "Requirement analysis", "owner": team[0]["name"], "weeks": [1, 4]},
                           {"name": "Implementation", "owner": team[1]["name"], "weeks": [5, 12]},
                           {"name": "Testing and report", "owner": team[0]["name"], "weeks": [11, 16]}]}
        test = {"type": "table", "id": "test", "kind": "test", "title": "Test Cases",
                "columns": ["Test ID", "Type", "Input/Action", "Expected Output", "Actual Output", "Result"],
                "rows": [["TC-01", "Valid", "Login with correct credentials", "Dashboard opens", "Dashboard opened", "Pass"],
                         ["TC-02", "Invalid", "Login with a wrong password", "Error message shown", "Error message shown", "Pass"],
                         ["TC-03", "Boundary", "Password of minimum length", "Account created", "Account created", "Pass"]],
                "widths": [1, 1.2, 3, 3, 3, 1]}
        budget = {"type": "table", "id": "budget", "kind": "budget", "title": "Alternate Budget Options",
                  "columns": ["Cost Item", "Option A: Local", "Option B: Cloud"],
                  "rows": [["Database hosting", "Local instance", "Managed cloud instance"]]}
        chapters = [
            {"title": "Introduction", "outline": "This chapter states the problem and the objectives of the project.",
             "blocks": intro},
            {"title": "Background", "outline": "This chapter reviews related work and compares existing applications.",
             "blocks": [H2("2.1 Introduction"), P("Attendance tracking appears in many school systems."),
                        H2("2.2 Literature Review"), P("{tab:lit} summarizes the studies reviewed." + ref_cite), lit,
                        H3("2.2.1 Similar Applications"),
                        {"type": "bullets", "items": ["[Citation Needed: name real similar application %d]" % i for i in range(1, 6)]},
                        P("The research foundation of the project is summarized in {fig:research}, from the underlying "
                          "concepts through the observed gaps to the proposed system."),
                        DG("research", "Research Foundation of the Proposed System"),
                        H2("2.3 Gap Analysis"), P("{tab:gap} compares the applications with the proposed system."), gap,
                        H2("2.4 Summary"), P("Existing tools leave a gap in per-session reporting.")]},
            {"title": "Research Methodology",
             "outline": "This chapter presents the requirements, the design and the work plan.",
             "blocks": [H2("3.1 Requirement Analysis & Design Specification"), H3("3.1.1 Overview"),
                        P("Two actors, teacher and student, were identified."), *arch,
                        H3("3.1.3 Functional and Nonfunctional Requirements"),
                        P("{tab:fr} lists functional requirements and {tab:nfr} lists non-functional requirements."), fr, nfr,
                        P("The actors and their goals appear in {fig:usecase}, and the order of calls during one "
                          "attendance submission appears in {fig:sequence}."),
                        DG("usecase", "Use Case Diagram"), DG("sequence", "Sequence Diagram of Attendance Submission"),
                        P("The workflow across roles is shown in {fig:activity}, and the life cycle of one record is "
                          "shown in {fig:state}."),
                        DG("activity", "Activity Diagram with Swimlanes"), DG("state", "State Machine of a Record"),
                        P("The stored entities and their keys are shown in {fig:erd}; the module dependencies are "
                          "shown in {fig:module}."),
                        DG("erd", "Entity-Relationship Diagram"), DG("module", "Module Dependency Graph"),
                        H3("3.1.4 Data Flow Diagram"), P("The context of the system is shown in {fig:context}."),
                        DG("context", "Context Diagram (DFD Level 0)"),
                        H3("3.1.5 UI Design"), P("The interface has one window with a side menu."),
                        H2("3.2 Detailed Methodology and Design"), P("A flat file store was compared with a database."),
                        H2("3.3 Project Plan"), P("The project ran in four phases over one semester."),
                        H2("3.4 Task Allocation"), P("{tab:plan} shows who worked on each task and when."), gantt,
                        H2("3.5 Summary"), P("The design uses two layers.")]},
            {"title": "Implementation and Results", "outline": "This chapter describes the implementation and the results.",
             "blocks": [H2("4.1 Environment Setup"), P("The application uses Java 17 and Swing."), P("The percentage of each student is computed by the method below."), {"type": "code", "text": "public double percentage(Student s) {\n    int held = sessions.size();\n    return held == 0 ? 0 : 100.0 * s.attended() / held;\n}"},
                        H2("4.2 Testing and Evaluation"), P("{tab:test} lists the test cases."), test,
                        H2("4.3 Results and Discussion"), *shot,
                        P("Response times before and after indexing are compared in {fig:chart}."),
                        DG("chart", "Average Response Time Before and After Indexing"),
                        H2("4.4 Summary"), P("All listed test cases passed.")]},
            {"title": "Engineering Standards and Design Challenges",
             "outline": "This chapter covers standards, impact, cost and the mapping to complex engineering attributes.",
             "blocks": [H2("5.1 Compliance with the Standards"),
                        H3("5.1.1 Software Standards"), P("Source code follows standard Java naming conventions."),
                        H3("5.1.2 Hardware Standards"), P("No custom hardware is used."),
                        H3("5.1.3 Communication Standards"), P("The prototype uses local files and no network."),
                        H2("5.2 Impact on Society, Environment and Sustainability"),
                        H3("5.2.1 Impact on Life"), P("Teachers save time during roll calls."),
                        H3("5.2.2 Impact on Society & Environment"), P("The application reduces paper use."),
                        H3("5.2.3 Ethical Aspects"), P("Only names and attendance marks are stored."),
                        H3("5.2.4 Sustainability Plan"), P("The layered code allows later changes to storage."),
                        H2("5.3 Project Management and Financial Analysis"), P("{tab:budget} compares two options."), budget,
                        H2("5.4 Complex Engineering Problem"), H3("5.4.1 Complex Problem Solving"),
                        P("{tab:ep} maps the project to the problem attributes and {tab:kp} maps it to the knowledge profile."),
                        {"type": "check_table", "id": "ep", "kind": "ep", "title": "Mapping with Complex Engineering Problem",
                         "checked": ["EP1", "EP2"]}, *ep_rows,
                        {"type": "check_table", "id": "kp", "kind": "kp", "title": "Mapping with Knowledge Profile",
                         "checked": ["K3", "K4"]},
                        P("K3 (Engineering Fundamentals): lists and maps are used for the records."),
                        P("K4 (Specialist Knowledge): object-oriented design shapes the domain classes."),
                        H3("5.4.2 Engineering Activities"), P("{tab:ea} maps the project to the activity attributes."),
                        {"type": "check_table", "id": "ea", "kind": "ea", "title": "Mapping with Complex Engineering Activities",
                         "checked": ["EA1"]}, *ea_rows,
                        H2("5.5 Summary"), P("The project meets the mapped attributes.")]},
            {"title": "Conclusion", "outline": "This chapter summarizes the work, its limits and next steps.",
             "blocks": lim(6)}]
        abstract = ("Paper attendance registers take time to total and are easy to lose, so teachers often learn about "
                    "low attendance only at the end of a term. This project builds the Demo Attendance Tracker, a desktop "
                    "application that records attendance for every class session and reports the attendance percentage of "
                    "each student. The application was designed with a layered structure that separates the interface from "
                    "the record storage, and it was implemented in Java 17 with a Swing interface and plain file storage. "
                    "Each module was tested before integration, and the final system was checked with valid, invalid and "
                    "boundary inputs for login and attendance entry. All recorded test cases produced the expected result. "
                    "The prototype lets a teacher save the attendance of one class in a single step and lets a student view "
                    "personal records without help from staff. The prototype runs on one machine and has no automated test "
                    "suite, which limits its use to a single teacher at a time. Future work will move the record storage to "
                    "a shared database so that several teachers can use the same records.")
        front = {"abstract": abstract, "keywords": ["attendance", "Java", "Swing", "layered architecture"]}
    spec = {"mode": mode, "meta": meta, "front": front, "chapters": chapters, "references": refs}
    path = out / f"demo_mode_{mode}.json"
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def make_demo_d(outdir):
    """Fictional Industry Activity Report, structured like the DIU sample (6 chapters, ~2,500 words)."""
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    P = lambda t: {"type": "p", "text": t}
    H2 = lambda t: {"type": "h2", "text": t}
    B = lambda *items: {"type": "bullets", "items": list(items)}
    C = lambda t: {"type": "code", "text": t}
    D = lambda did, title, spec: {"type": "diagram", "id": did, "title": title, "diagram": spec}
    team = [{"name": "Demo Student One", "id": "000-00-001"}, {"name": "Demo Student Two", "id": "000-00-002"},
            {"name": "Demo Student Three", "id": "000-00-003"}, {"name": "Demo Student Four", "id": "000-00-004"}]
    meta = {"title": "Docker Build Cache: How Image Layers Are Reused", "date": "01/07/2026", "team": team,
            "report_label": "Industry Activity Report",
            "course_code": "CSE000", "course_title": "Object Oriented Programming",
            "supervisor": {"name": "Demo Instructor", "designation": "Lecturer"}}
    build_flow = {"kind": "activity", "nodes": [
        {"id": "s", "type": "start"},
        {"id": "a1", "label": "Read next Dockerfile instruction"},
        {"id": "a2", "label": "Compute cache key"},
        {"id": "d1", "type": "decision", "label": "Key in cache?"},
        {"id": "a3", "label": "Reuse stored layer"},
        {"id": "a4", "label": "Run instruction, store new layer"},
        {"id": "d2", "type": "decision", "label": "More instructions?"},
        {"id": "a5", "label": "Tag final image"},
        {"id": "e", "type": "end"}],
        "edges": [{"from": "s", "to": "a1"}, {"from": "a1", "to": "a2"}, {"from": "a2", "to": "d1"},
                  {"from": "d1", "to": "a3", "label": "Yes"}, {"from": "d1", "to": "a4", "label": "No"},
                  {"from": "a3", "to": "d2"}, {"from": "a4", "to": "d2"},
                  {"from": "d2", "to": "a1", "label": "Yes"}, {"from": "d2", "to": "a5", "label": "No"},
                  {"from": "a5", "to": "e"}]}
    cache_state = {"kind": "state", "nodes": [
        {"id": "i", "type": "initial"}, {"id": "c", "label": "Created"}, {"id": "r", "label": "Reused"},
        {"id": "v", "label": "Invalidated"}, {"id": "p", "label": "Pruned"}, {"id": "x", "type": "final"}],
        "edges": [{"from": "i", "to": "c", "event": "instruction runs"},
                  {"from": "c", "to": "r", "event": "same key", "guard": "inputs unchanged"},
                  {"from": "c", "to": "v", "event": "input changed"},
                  {"from": "r", "to": "v", "event": "parent rebuilt"},
                  {"from": "v", "to": "p", "event": "docker builder prune"},
                  {"from": "p", "to": "x"}]}
    components = {"kind": "component", "layers": ["Developer Machine", "Docker Engine", "Storage and Remote"],
        "nodes": [{"id": "cli", "label": "Docker CLI", "layer": "Developer Machine", "type": "external"},
                  {"id": "ide", "label": "Editor / IDE", "layer": "Developer Machine", "type": "external"},
                  {"id": "d", "label": "Docker Daemon", "layer": "Docker Engine", "stereotype": "service"},
                  {"id": "bk", "label": "BuildKit Solver", "layer": "Docker Engine", "stereotype": "service"},
                  {"id": "ls", "label": "Layer Store", "layer": "Storage and Remote", "type": "database"},
                  {"id": "reg", "label": "Image Registry", "layer": "Storage and Remote", "type": "external"}],
        "edges": [{"from": "ide", "to": "cli", "label": "Dockerfile"}, {"from": "cli", "to": "d", "label": "REST API"},
                  {"from": "d", "to": "bk", "label": "build request"}, {"from": "bk", "to": "ls", "label": "lookup / store"},
                  {"from": "bk", "to": "reg", "label": "pull / push cache"}]}
    seq = {"kind": "sequence", "participants": [
        {"id": "dev", "label": "Developer", "kind": "actor"}, {"id": "cli", "label": "Docker CLI"},
        {"id": "bk", "label": "BuildKit"}, {"id": "ls", "label": "Layer Store", "kind": "database"}],
        "messages": [{"from": "dev", "to": "cli", "text": "docker build -t app ."},
                     {"from": "cli", "to": "bk", "text": "send build context"},
                     {"from": "bk", "to": "bk", "text": "compute cache key", "type": "self"},
                     {"from": "bk", "to": "ls", "text": "lookup(key)"},
                     {"from": "ls", "to": "bk", "text": "layer found", "type": "return"},
                     {"from": "ls", "to": "bk", "text": "not found", "type": "return"},
                     {"from": "bk", "to": "ls", "text": "store new layer"},
                     {"from": "bk", "to": "cli", "text": "image id", "type": "return"},
                     {"from": "cli", "to": "dev", "text": "build finished", "type": "return"}],
        "fragments": [{"kind": "alt", "label": "[cache hit]", "start": 5, "end": 7,
                       "else": {"at": 6, "label": "[cache miss]"}}]}
    classes = {"kind": "class", "classes": [
        {"name": "Image", "attributes": ["- id: Digest", "- tag: String"], "methods": ["+ layers(): List<Layer>"]},
        {"name": "Layer", "attributes": ["- digest: Digest", "- size: long"], "methods": ["+ parent(): Layer"]},
        {"name": "Instruction", "stereotype": "abstract", "attributes": ["# text: String"],
         "methods": ["+ cacheKey(parent): Key"]},
        {"name": "CopyInstruction", "attributes": ["- fileHash: Digest"], "methods": ["+ cacheKey(parent): Key"]},
        {"name": "RunInstruction", "attributes": ["- command: String"], "methods": ["+ cacheKey(parent): Key"]}],
        "relationships": [{"from": "Image", "to": "Layer", "type": "composition", "from_mult": "1", "to_mult": "1..*"},
                          {"from": "CopyInstruction", "to": "Instruction", "type": "inheritance"},
                          {"from": "RunInstruction", "to": "Instruction", "type": "inheritance"},
                          {"from": "Instruction", "to": "Layer", "type": "association", "from_mult": "1", "to_mult": "1"}]}
    chapters = [
        {"title": "Introduction", "blocks": [
            P("Docker is a container platform that packages an application together with its libraries and settings "
              "into an image, so the application runs the same way on a laptop, a test server and a production "
              "cluster. For this report we did not study all of Docker. We selected one feature that every member of "
              "the team had met while building course projects: the build cache, which lets Docker skip build steps "
              "that have not changed since the previous build [1]."),
            P("We chose this feature because the first build of our own project image took several minutes, while "
              "the second build finished in seconds, and none of us could explain the difference. We expected the "
              "speed-up to come from some general memory of the previous build. The investigation showed something "
              "more precise: Docker treats every instruction in a Dockerfile as a separate step, stores the result "
              "of each step as a layer, and reuses a layer only when it can prove that the inputs of that step are "
              "identical. A single changed file can therefore force every later step to run again, which explained "
              "behaviour we had previously considered random."),
            P("The rest of this report describes the feature from the point of view of a developer, then explains "
              "the internal mechanism, connects the design to the object-oriented concepts taught in the course, and "
              "discusses the trade-offs behind it.")]},
        {"title": "Feature Overview", "blocks": [
            P("From the developer's side the feature is almost invisible. A team writes a Dockerfile that lists the "
              "steps needed to build the image. A typical Dockerfile for a small Java web service in our course "
              "looks like this:"),
            C("FROM eclipse-temurin:21-jdk\nWORKDIR /app\nCOPY pom.xml .\nRUN mvn dependency:go-offline\n"
              "COPY src ./src\nRUN mvn package -DskipTests\nCMD [\"java\", \"-jar\", \"target/app.jar\"]"),
            P("The first time the command docker build runs, Docker executes all seven instructions. Downloading the "
              "Maven dependencies is the slowest step and can take several minutes on a campus network. When a "
              "developer then edits one Java class and builds again, the output shows the word CACHED next to the "
              "first four steps, and only the last steps run. The dependencies are not downloaded a second time "
              "because neither the base image nor the pom.xml file has changed."),
            P("The visible experience follows a fixed pattern:"),
            B("A developer writes or edits the Dockerfile and the source files.",
              "The developer runs docker build, and Docker prints each step in order.",
              "Steps whose inputs are unchanged are marked CACHED and finish almost instantly.",
              "The first step whose inputs changed runs in full, and every step after it runs as well.",
              "Docker tags the finished image, which is ready to run or to push to a registry."),
            P("The key idea is that the cache is not a guess. Docker reuses a step only when it can show that the "
              "step would produce the same result, and it rebuilds as soon as that proof fails. This rule protects "
              "the correctness of the image, and it also explains why the order of instructions in a Dockerfile "
              "affects build time so strongly.")]},
        {"title": "Technical Deep Dive", "blocks": [
            H2("3.1 The Layered Image Model"),
            P("A Docker image is not one large file. It is an ordered stack of read-only layers, and each layer "
              "records only the file-system changes made by one instruction. The FROM instruction supplies the "
              "bottom layers, COPY adds a layer that contains the copied files, and RUN adds a layer that contains "
              "whatever files the command created or modified. When a container starts, Docker places a thin "
              "writable layer on top and presents the whole stack as a single file system through a union mount."),
            P("Each layer is identified by a content digest, a SHA-256 hash of its contents. Two layers with the "
              "same digest are byte-for-byte identical, so Docker can store them once and share them between images. "
              "This content addressing is the foundation of the cache: if the result of a step is already stored "
              "under a known digest, there is no need to produce it again."),
            H2("3.2 Why a Cache Miss Happens"),
            P("Before running an instruction, Docker asks whether an identical step has been executed before on top "
              "of the same parent layer. The answer depends on the kind of instruction."),
            B("For RUN, Docker compares the command text. The command is not executed to check its result, so "
              "RUN apt-get update stays cached even when the package index on the internet has changed.",
              "For COPY and ADD, Docker computes a checksum of the copied files and their metadata. Editing a "
              "single character in a copied file changes the checksum and causes a miss.",
              "For every instruction, the parent layer must also match. A step can only be reused if all the "
              "steps before it were reused."),
            P("The last rule is the reason one change spreads downward. Once a step misses, its new layer has a new "
              "digest, every following step has a new parent, and the remaining steps run again even if their own "
              "text is unchanged."),
            H2("3.3 Step-by-Step: What Happens During a Build"),
            P("The decision Docker makes for every instruction is summarised in {fig:build_flow}. The loop runs "
              "once per instruction, and the decision diamond is where the cache either saves time or is bypassed."),
            D("build_flow", "Activity Diagram of a Cached Docker Build", build_flow),
            P("To compute the cache key, the builder combines the digest of the parent layer with a description of "
              "the instruction: the command text for RUN, or the checksums of the source files for COPY. It then "
              "looks the key up in the local layer store. On a hit, the stored layer becomes the parent of the next "
              "step without any work being done. On a miss, the builder starts a temporary container, runs the "
              "instruction, captures the changed files as a new layer, stores the layer under its digest and "
              "records the key so that the next build can find it."),
            H2("3.4 Cache Keys and Invalidation"),
            P("A cached layer passes through a small life cycle, shown in {fig:cache_state}. It is created when an "
              "instruction runs, reused for as long as the same key appears, and becomes invalid when its inputs or "
              "its parent change. Invalid layers are not deleted immediately; they stay on disk until the developer "
              "or an automatic policy prunes the build cache."),
            D("cache_state", "State Machine of a Build Cache Entry", cache_state),
            P("This behaviour has a practical consequence that surprised the team. Changing a comment in the "
              "pom.xml file invalidates the dependency step, because the checksum of the file changes even though "
              "the dependencies are the same. Docker does not understand the meaning of the file; it only knows "
              "that the bytes are different."),
            H2("3.5 Data Structures and Algorithms Involved"),
            P("Several core computer science ideas make the feature work:"),
            B("Content-addressed storage: layers are stored and found by the hash of their contents, so equal "
              "content is detected with one lookup instead of a file-by-file comparison.",
              "A hash map from cache key to layer digest: this gives constant average lookup time for each step, "
              "which keeps the check cheap even for images with many layers.",
              "A directed acyclic graph of build steps: the modern builder, BuildKit, converts the Dockerfile into a "
              "graph, so independent stages of a multi-stage build can run and be cached in parallel.",
              "Cryptographic hashing (SHA-256): the hash makes accidental collisions practically impossible, which "
              "is what allows Docker to trust a cache hit without re-checking the files."),
            P("Together these structures turn the question of whether a step has been done before into a single "
              "lookup, and only the steps that fail the lookup cost real time."),
            H2("3.6 System Interactions"),
            P("The build cache connects several parts of the Docker platform, as shown in {fig:components}. The "
              "developer works through the Docker CLI, which sends the build request and the build context to the "
              "Docker daemon over its REST API. The daemon hands the work to the BuildKit solver, which reads and "
              "writes the local layer store and can also pull cached layers from a registry or push them there."),
            D("components", "Component Diagram of the Docker Build Cache", components),
            P("The order of the calls during a single build step is shown in {fig:build_seq}. The alternative "
              "fragment separates the cheap path of a cache hit from the expensive path of a miss."),
            D("build_seq", "Sequence Diagram of One Build Step", seq),
            P("Continuous integration services add one more interaction. A CI runner usually starts with an empty "
              "machine, so its local cache is empty on every run. Teams therefore export the cache to a registry "
              "with the --cache-to option and import it on the next run with --cache-from, which lets the runner "
              "reuse layers built by an earlier pipeline [3]."),
            H2("3.7 Commands and Flow"),
            P("The commands below were used by the team to observe the cache, inspect the layers and clear the "
              "cache between experiments:"),
            C("docker build -t app .\ndocker history app\ndocker build --no-cache -t app .\ndocker builder prune"),
            P("The docker history command lists every layer of the image with the instruction that created it and "
              "its size, which made the layered model visible. Building with --no-cache forces every step to run, "
              "and comparing the two build times gave the team a direct measure of the work the cache had saved.")]},
        {"title": "OOP Fundamentals Connection", "blocks": [
            P("Docker is written in Go, which has no classes or inheritance in the Java sense. Its design still "
              "follows the object-oriented ideas taught in this course, and reading the build cache through those "
              "ideas helped the team understand why the feature is organised the way it is."),
            H2("4.1 Abstraction"),
            P("Abstraction hides internal details behind a simple interface. A developer types docker build and "
              "receives an image, without knowing about cache keys, content digests, union file systems or the "
              "build graph. The command exposes what the developer needs, which is an image built from a "
              "Dockerfile, and hides how the result is produced. This lets students use Docker productively in "
              "the first week of a project, long before they understand its internals."),
            H2("4.2 Encapsulation"),
            P("Encapsulation keeps data together with the operations that change it and protects that data from "
              "direct outside access. The layer store and the cache metadata live inside the Docker data directory "
              "and are changed only through daemon operations such as build, pull and prune. A developer who edited "
              "those files by hand could corrupt the store, so the daemon is the only component allowed to modify "
              "them, in the same way that private fields in a Java class are changed only through its methods."),
            H2("4.3 Object Relationships"),
            P("The main objects of the feature and their relationships are modelled in {fig:classes}. An image is "
              "composed of an ordered list of layers, and a layer cannot exist meaningfully outside the chain it "
              "belongs to, which is a composition relationship. Each layer is produced by exactly one instruction, "
              "and each layer refers to its parent, so the layers form a chain that the cache walks from the base "
              "image upward."),
            D("classes", "Class Diagram of the Build Cache Concepts", classes),
            H2("4.4 Polymorphism"),
            P("Every instruction must answer the same question, namely what its cache key is, but each kind of "
              "instruction answers it differently. A RUN instruction uses its command text, while a COPY instruction "
              "uses the checksums of its files. In object-oriented terms, cacheKey is one operation with several "
              "implementations, and the builder calls it without needing to know which kind of instruction it holds. "
              "Adding a new instruction type only requires a new implementation of the same operation."),
            P("Docker is not written in a class-based language, yet its design hides complexity, protects internal "
              "data, connects objects through clear relationships and varies behaviour by type. This showed the "
              "team that object-oriented programming is a way of organising a design rather than a feature that "
              "belongs only to languages with a class keyword.")]},
        {"title": "Trade-offs and Design Decisions", "blocks": [
            H2("5.1 Proof of Equality Instead of Guessing"),
            P("The central design decision is that Docker reuses a layer only when the inputs are provably identical, "
              "and it never tries to decide whether a change is important."),
            B("Benefit: a cached build produces the same image as a full build, so the cache can never silently ship "
              "outdated code.",
              "Cost: harmless changes, such as a new comment in a copied file, still invalidate the cache and cost "
              "build time."),
            H2("5.2 Limitations"),
            P("The cache does not know about the outside world. A RUN instruction that downloads packages stays "
              "cached even after new versions are published, so an image can contain outdated packages until "
              "someone builds with --no-cache. The cache also uses disk space continuously, and on student laptops "
              "with small drives the build cache grew to several gigabytes before the team pruned it."),
            H2("5.3 What Happens at Large Scale"),
            P("If the team were ten times larger, many developers would build images from the same repository many "
              "times a day, and most builds would run on shared CI machines with empty local caches. Without a "
              "shared remote cache, every pipeline would download the same dependencies again, which would raise "
              "build times and network costs. At that scale the cache stops being a local convenience and becomes "
              "shared infrastructure that needs its own storage, access control and clean-up policy."),
            H2("5.4 Ways to Improve Cache Use"),
            B("Order instructions from least to most frequently changed, so the expensive dependency step comes "
              "before the source code is copied [2].",
              "Copy dependency files such as pom.xml or package.json on their own before copying the rest of the code.",
              "Use a .dockerignore file so that logs and build outputs do not change the checksum of the build context.",
              "Use multi-stage builds so that build tools stay in an earlier stage and the final image stays small.",
              "Share the cache between CI runs with --cache-to and --cache-from, and prune old entries on a schedule.")]},
        {"title": "What We Learned", "blocks": [
            P("What surprised us most was that the cache is exact rather than clever. Docker does not understand "
              "which changes matter; it compares hashes and command text, and that simple rule is what makes the "
              "cache safe to trust."),
            P("The concept we understood far better afterwards is the layered image model. Once each instruction "
              "is seen as a layer that depends on the layer below it, the downward spread of a cache miss and the "
              "advice to copy dependency files first both follow naturally."),
            P("Next, we would like to study how BuildKit schedules a multi-stage build as a graph and runs "
              "independent stages in parallel, and how registries store and share cache layers between machines."),
            H2("Conclusion"),
            P("The Docker build cache shows a design that places correctness ahead of speed and then recovers the "
              "speed through structure. By treating every instruction as a separate, content-addressed layer and "
              "reusing a layer only when its inputs are provably unchanged, Docker makes repeated builds fast "
              "without risking an image that silently differs from a full build. For the team, studying this one "
              "feature connected hashing, graphs and object-oriented design to a tool that we use in every project.")]}]
    spec = {"mode": "D", "meta": meta, "front": {}, "chapters": chapters,
            "references": ["[Citation Needed: verify real IEEE source on the Docker build cache documentation]",
                           "[Citation Needed: verify real IEEE source on Dockerfile best practices]",
                           "[Citation Needed: verify real IEEE source on BuildKit and multi-stage builds]"]}
    path = out / "demo_mode_D.json"
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv=None):
    _notice_origin()
    ap = argparse.ArgumentParser(description="Build a DIU report (.docx) from structured JSON.")
    ap.add_argument("--input", "-i", help="report JSON file")
    ap.add_argument("--output", "-o", help="output .docx path")
    ap.add_argument("--logo", help="DIU logo PNG/JPG (default: assets/diu-logo.png)")
    ap.add_argument("--check-only", action="store_true", help="run the QA gate and exit")
    ap.add_argument("--autofix", action="store_true", help="apply mechanical fixes (dashes, 'Fig') before QA")
    ap.add_argument("--strict", action="store_true", help="treat unresolved [Citation Needed] flags as errors")
    ap.add_argument("--force", action="store_true", help="build even if QA reports errors")
    ap.add_argument("--no-paginate", action="store_true", help="skip the LibreOffice page-number pass")
    ap.add_argument("--demo", metavar="DIR", help="write a fictional demo project into DIR and build it")
    ap.add_argument("--mode", default="C", choices=["A", "B", "C", "D"], help="demo mode (default C)")
    ap.add_argument("--schema", action="store_true", help="print the JSON contract and exit")
    a = ap.parse_args(argv)
    if a.schema:
        print(SCHEMA_TEXT)
        return 0
    if a.demo:
        a.input = str(make_demo(a.demo, a.mode))
        a.output = a.output or str(Path(a.demo) / f"demo_mode_{a.mode}.docx")
    if not a.input:
        ap.error("--input is required")
    spec, base = load_spec(a.input)
    if a.autofix:
        n = autofix(spec)
        print(f"autofix: {n} string(s) adjusted")
    issues = qa(spec, base, strict=a.strict)
    errs = [m for l, m in issues if l == "error"]
    warns = [m for l, m in issues if l == "warn"]
    for m in errs:
        print(f"ERROR  {m}")
    for m in warns:
        print(f"WARN   {m}")
    print(f"QA gate: {len(errs)} error(s), {len(warns)} warning(s)")
    if a.check_only:
        return 1 if errs else 0
    if errs and not a.force:
        print("Build stopped. Fix the errors above (or use --force for a draft).")
        return 1
    if not a.output:
        ap.error("--output is required")
    exact = build_report(spec, base, a.output, a.logo, paginate=not a.no_paginate)
    print(f"Built {a.output} ({'exact page numbers' if exact else 'page numbers update when Word opens the file'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
