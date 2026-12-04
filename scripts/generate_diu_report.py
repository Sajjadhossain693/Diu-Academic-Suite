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

Usage
  python generate_diu_report.py --input report.json --output report.docx
  python generate_diu_report.py --input report.json --check-only
  python generate_diu_report.py --input report.json --output report.docx --autofix
  python generate_diu_report.py --demo demo_out --mode C      # self-test with synthetic data
  python generate_diu_report.py --schema                       # print the JSON contract

Dependencies: python-docx, Pillow. Optional: LibreOffice (soffice) + pdftotext
for exact page numbers inside the Table of Contents / List of Figures / Tables.
Copyright (c) 2026 sajjadhossain693. MIT License.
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
from docx.enum.table import WD_TABLE_ALIGNMENT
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
REQUIRED_HEADINGS = {"A": REQ_AB, "B": REQ_AB, "C": REQ_C}
N_CHAPTERS = {"A": 6, "B": 6, "C": 5}
REQUIRED_KINDS = {
    "A": ["literature", "gap", "fr", "nfr", "gantt", "test", "budget", "ep", "kp", "ea"],
    "B": ["literature", "gap", "fr", "nfr", "gantt", "test", "budget", "ep", "kp", "ea"],
    "C": ["team", "budget", "po", "ep", "ea"],
}
FRONT_HEADINGS = {
    "A": ["APPROVAL", "DECLARATION", "ACKNOWLEDGEMENTS", "ABSTRACT"],
    "B": ["DECLARATION", "ACKNOWLEDGEMENTS", "ABSTRACT"],
    "C": ["DECLARATION", "COURSE & PROGRAM OUTCOME"],
}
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
  "mode": "A" | "B" | "C",
  "meta": {
    "title": "...", "date": "August 15, 2026",
    "team": [{"name": "...", "id": "251-15-000"}],
    "supervisor": {"name": "...", "designation": "Lecturer"},
    "co_supervisor": {"name": "...", "designation": "..."} | null,
    "course_code": "CSE213", "course_title": "Object Oriented Programming Lab",   (modes B, C)
    "presentation_date": "26-01-2026",                                        (mode A)
    "examiners": [{"role": "Board Chairman", "name": "...", "designation": "..."}],   (optional)
    "field": "child-safety software systems",                                   (optional, for acknowledgements)
    "logo": "path/to/logo.png"                                                  (optional)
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
      {"type": "code", "text": "mvn clean package"},   {"type": "page_break"}
    ]
  }],
  "references": ["IEEE-formatted entry without the [n] prefix", "[Citation Needed: verify real IEEE source on X]"],
  "defense": {"slides": [...], "viva": [...]}           (optional, used by generate_defense_slides.py)
}
Table kinds checked by QA: literature, gap, fr, nfr, test, budget, team, po, ep, kp, ea (gantt is a block type).
"""


# --------------------------------------------------------------------------
# Spec loading, numbering, reference resolution
# --------------------------------------------------------------------------
def load_spec(path):
    path = Path(path)
    with open(path, encoding="utf-8") as fh:
        spec = json.load(fh)
    normalize(spec)
    return spec, path.parent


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
    for key in ("co_statements", "co_mapping"):
        spec["front"].setdefault(key, [])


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
            elif ty in ("table", "check_table", "gantt"):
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
            if ty in ("figure", "table", "check_table", "gantt") and "title" in b:
                slots.append((f"{loc} caption", b, "title"))
    return slots


def all_strings(spec):
    out = [s[1][s[2]] for s in prose_slots(spec)]
    for ch in spec.get("chapters", []):
        for b in ch["blocks"]:
            if b.get("type") == "table" and b.get("kind") == "literature":
                for row in b["rows"]:
                    out.extend(row)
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
    (r"(?<!\d)\u2013|\u2013(?!\d)|\u2014|--", "error", "em/en dash in prose (en dash is only for number ranges)"),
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
    if mode not in ("A", "B", "C"):
        err("mode must be 'A' (FYDP/Thesis), 'B' (Major Lab) or 'C' (Mini Lab)")
        return issues
    refs = number_items(spec)

    # ---- intake / metadata -------------------------------------------------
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

    # ---- structure ---------------------------------------------------------
    if len(chapters) != N_CHAPTERS[mode]:
        err(f"Mode {mode} needs exactly {N_CHAPTERS[mode]} chapters, found {len(chapters)}")
    heading_texts = []
    for ci, ch in enumerate(chapters, 1):
        outline = str(ch.get("outline", "")).strip()
        n = len(split_sentences(outline))
        if not outline:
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
    else:
        if not front.get("co_statements"):
            err("front.co_statements is required for Mode C")
        if not front.get("co_mapping"):
            err("front.co_mapping is required for Mode C")

    # ---- table logic -------------------------------------------------------
    for b in kinds.get("literature", []):
        if len(b["rows"]) < 10 and mode in ("A", "B"):
            warn(f"literature table has {len(b['rows'])} rows; DIU expects 10 or more verified studies")
        if len(b["columns"]) != 5:
            warn("literature table should have 5 columns: Author(s) | Year | Title | Methodology | Key Findings")
    for b in kinds.get("gap", []):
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
            flat.append((ci, b, txt))
    for ci, b, txt in flat:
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
                      f"{b.get('type')}".startswith(("figure", "table", "check", "gantt")) and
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
    if mode in ("B", "C"):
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
    return issues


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


def col_widths(columns, rows, given=None):
    n = len(columns)
    if given and len(given) == n:
        w = [float(x) for x in given]
    else:
        w = []
        for i in range(n):
            lens = [len(columns[i])] + [len(r[i]) for r in rows if i < len(r)]
            avg = sum(lens) / len(lens)
            longest_word = max([len(x) for x in columns[i].split()] +
                               [len(x) for r in rows if i < len(r) for x in r[i].split()] + [4])
            w.append(max(5, min(42, avg * 0.8 + longest_word * 0.5)))
    tot = sum(w)
    inches = [TEXT_W * x / tot for x in w]
    floor = 0.55
    for _ in range(3):
        small = [i for i, x in enumerate(inches) if x < floor]
        if not small:
            break
        deficit = sum(floor - inches[i] for i in small)
        big = [i for i, x in enumerate(inches) if x >= floor + 0.3]
        for i in small:
            inches[i] = floor
        if big:
            share = deficit / len(big)
            for i in big:
                inches[i] -= share
    return inches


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

    # ---------------- planning (also used for pagination) ----------------
    def make_plan(self):
        spec, mode = self.spec, self.mode
        toc = []
        for h in FRONT_HEADINGS[mode]:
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
                elif b.get("type") in ("table", "check_table", "gantt"):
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
        if first:
            p.paragraph_format.page_break_before = False
        return p

    def plain_heading(self, text, first=False):
        p = self.doc.add_paragraph(style="TOC Heading")
        p.add_run(text)
        if first:
            p.paragraph_format.page_break_before = False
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
        r = p.add_run(UNI)
        run_font(r, size=10)
        p.add_run("\t")
        add_field(p, "PAGE")
        for r in p.runs:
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
              fill_fn=None, row_height=None, side=90):
        n = len(columns)
        t = self.doc.add_table(rows=1, cols=n)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        cell_margins(t, left=side, right=side)
        w = col_widths(columns, rows, widths)
        if center_cols is None:
            center_cols = [i for i in range(n) if max([len(columns[i])] + [len(r[i]) for r in rows if i < len(r)]) <= 10]
        hdr = t.rows[0]
        row_flags(hdr, header=True)
        for i, c in enumerate(columns):
            cell = hdr.cells[i]
            cell.width = Inches(w[i])
            shade(cell, header_fill)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            add_rich(p, self.res(c), size=font, bold=True)
        for r in rows:
            row = t.add_row()
            row_flags(row)
            if row_height:
                row.height = Inches(row_height)
            for i in range(n):
                cell = row.cells[i]
                cell.width = Inches(w[i])
                txt = r[i] if i < len(r) else ""
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (i in center_cols) else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                add_rich(p, self.res(txt), size=font)
                if fill_fn:
                    f = fill_fn(len(t.rows) - 2, i, txt)
                    if f:
                        shade(cell, f)
        for i, col in enumerate(t.columns):
            col.width = Inches(w[i])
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

    def block_check_table(self, b):
        spec = CHECK_SPECS[b["kind"]]
        checked = set(b.get("checked", []))
        cols = [f"{c}\n{l}" for c, l in spec]
        row = [[CHECK if c in checked else "" for c, _ in spec]]
        self.caption_table(b["_num"], b["title"])
        self.table(cols, row, center_cols=list(range(len(cols))), font=8, row_height=0.45,
                   widths=[1] * len(cols), side=35)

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
        widths = [4.5] + ([2.2] if has_owner else []) + [1.0] * len(groups)
        self.caption_table(b["_num"], b["title"])
        self.table(cols, rows, widths=widths, font=9, fill_fn=fill, center_cols=[], side=50)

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
                      f"{sup['name']}, {sup['designation']}, {DEPT}, {UNI}. We also declare that neither this project "
                      "nor any part of this project has been submitted elsewhere for the award of any degree or diploma.")
            self.sig_block("Supervised by:", sup)
            if cos:
                self.sig_block("Co-Supervised by:", cos)
            self.para("Submitted by:", WD_ALIGN_PARAGRAPH.LEFT, 12, True, before=8, after=2, ls=1.0, keep=True)
        else:
            self.para(f"We hereby declare that this lab project has been done by us under the supervision of "
                      f"{sup['name']}, {sup['designation']}, {DEPT}, {UNI}. We also declare that neither this project "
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
        if mode == "A":
            self.approval_page(first)
            first = False
        self.declaration_page(first)
        first = False
        if mode in ("A", "B"):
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
            self.front_heading("COURSE & PROGRAM OUTCOME")
            self.para(f"The course {self.meta['course_code']} has the following course outcomes.")
            self.caption_table("1", "Course Outcome Statements")
            self.table(["CO's", "Statements"], [[c["co"], c["statement"]] for c in self.front["co_statements"]],
                       widths=[1, 8], center_cols=[0])
            self.caption_table("2", "Mapping of CO, PO, Blooms, KP and CEP")
            self.table(["CO", "PO", "Blooms", "KP", "CEP"],
                       [[c["co"], c["po"], c["blooms"], c["kp"], c["cep"]] for c in self.front["co_mapping"]],
                       center_cols=[0, 1, 2, 3, 4])
            self.para("The justification of this mapping is provided in Sections 4.3.1, 4.3.2 and 4.3.3.")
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
        img, w, h = prep_image(p, self.tmp)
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
        elif ty == "table":
            self.caption_table(b["_num"], b["title"])
            self.table(b["columns"], b["rows"], widths=b.get("widths"), font=float(b.get("font", 10.5)))
        elif ty == "check_table":
            self.block_check_table(b)
        elif ty == "gantt":
            self.block_gantt(b)
        elif ty == "code":
            p = self.doc.add_paragraph(style="Code Block")
            lines = str(b["text"]).split("\n")
            for i, ln in enumerate(lines):
                r = p.add_run(ln)
                run_font(r, name="Consolas", size=10)
                if i < len(lines) - 1:
                    r.add_break()
            pPr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "F2F2F2")
            pPr.append(shd)
        elif ty == "page_break":
            self.doc.add_page_break()

    def chapters(self):
        for ci, ch in enumerate(self.spec["chapters"], 1):
            p = self.doc.add_paragraph(style="Heading 1")
            if ci == 1:
                p.paragraph_format.page_break_before = False
            p.add_run(f"Chapter {ci}")
            p.add_run().add_break()
            p.add_run(ch["title"])
            self.para(ch["outline"])
            for b in ch["blocks"]:
                self.block(b)
        refs = self.spec.get("references", [])
        if refs:
            self.doc.add_paragraph(style="Heading 1").add_run("References")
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
        cp.subject = {"A": "Final Year Design Project Report", "B": "Lab Project Report",
                      "C": "Mini Lab Project Report"}[self.mode]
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
            first = FRONT_HEADINGS[spec["mode"]][0]
            pm = find_pages(pages, Builder(spec, base, logo).plan, first)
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


def make_demo(outdir, mode="C"):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    _demo_image(out / "architecture.png", "Layered architecture (synthetic demo image)")
    _demo_image(out / "login.png", "Login screen (synthetic demo image)", accent=(82, 181, 72))
    P = lambda t: {"type": "p", "text": t}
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
            {"type": "figure", "id": "arch", "path": "architecture.png", "title": "Layered Architecture"}]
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
                        H3("2.1.3 UI Design"), *shot,
                        H2("2.2 Overall Project Plan"),
                        P("{tab:team} lists the modules owned by each member."),
                        {"type": "table", "id": "team", "kind": "team", "title": "Division of Implementation Work",
                         "columns": ["Team Member", "Module Owned", "Key Files"],
                         "rows": [[team[0]["name"], "Data layer", "storage/"], [team[1]["name"], "Interface", "view/"]]}]},
            {"title": "Implementation and Results", "outline": "This chapter describes the implementation and the results.",
             "blocks": [H2("3.1 Implementation"), P("The application uses Java 17 and Swing."),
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
                         "rows": [["PO1", "The project applies object-oriented design and file handling."]]},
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
        gap = {"type": "table", "id": "gap", "kind": "gap", "title": "Feature-Level Gap Analysis",
               "columns": ["Features", "App 1", "App 2", "App 3", "App 4", "App 5", "Proposed System"],
               "rows": [["Per-session attendance", "Yes", "No", "Yes", "No", "Yes", "Yes"],
                        ["Percentage report", "No", "No", "Yes", "No", "No", "Yes"]]}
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
                        H2("2.3 Gap Analysis"), P("{tab:gap} compares the applications with the proposed system."), gap,
                        H2("2.4 Summary"), P("Existing tools leave a gap in per-session reporting.")]},
            {"title": "Research Methodology",
             "outline": "This chapter presents the requirements, the design and the work plan.",
             "blocks": [H2("3.1 Requirement Analysis & Design Specification"), H3("3.1.1 Overview"),
                        P("Two actors, teacher and student, were identified."), *arch,
                        H3("3.1.3 Functional and Nonfunctional Requirements"),
                        P("{tab:fr} lists functional requirements and {tab:nfr} lists non-functional requirements."), fr, nfr,
                        H3("3.1.4 Data Flow Diagram"), P("The teacher sends attendance marks to the record store."),
                        H3("3.1.5 UI Design"), P("The interface has one window with a side menu."),
                        H2("3.2 Detailed Methodology and Design"), P("A flat file store was compared with a database."),
                        H2("3.3 Project Plan"), P("The project ran in four phases over one semester."),
                        H2("3.4 Task Allocation"), P("{tab:plan} shows who worked on each task and when."), gantt,
                        H2("3.5 Summary"), P("The design uses two layers.")]},
            {"title": "Implementation and Results", "outline": "This chapter describes the implementation and the results.",
             "blocks": [H2("4.1 Environment Setup"), P("The application uses Java 17 and Swing."),
                        H2("4.2 Testing and Evaluation"), P("{tab:test} lists the test cases."), test,
                        H2("4.3 Results and Discussion"), *shot,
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


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv=None):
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
    ap.add_argument("--mode", default="C", choices=["A", "B", "C"], help="demo mode (default C)")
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
