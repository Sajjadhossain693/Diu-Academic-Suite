#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_defense_slides.py  (diu-academic-suite)

Builds a 12-15 slide DIU defense presentation (.pptx, 16:9) with screenshots,
architecture diagrams and speaker notes, and optionally a Viva Q&A prep sheet
(.docx), directly from the same JSON file used by generate_diu_report.py.

Usage
  python generate_defense_slides.py --input report.json --output defense.pptx
  python generate_defense_slides.py --input report.json --output defense.pptx --viva viva_prep.docx

Optional JSON overrides (inside report.json)
  "defense": {
    "slides": [ {"layout": "bullets", "title": "...", "bullets": ["..."], "notes": "..."},
                {"layout": "image", "title": "...", "image": "shots/a.png", "caption": "...", "bullets": [...]},
                {"layout": "images", "title": "...", "images": [{"path": "...", "caption": "..."}]},
                {"layout": "table", "title": "...", "columns": [...], "rows": [[...]]},
                {"layout": "two_col", "title": "...", "left_title": "...", "left": [...], "right_title": "...", "right": [...]},
                {"layout": "title"}, {"layout": "closing", "bullets": [...]} ],
    "viva": [ {"category": "Architecture and Design", "q": "...", "a": "..."} ]
  }
Copyright (c) 2026 sajjadhossain693. MIT License.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_diu_report import (CHECK_SPECS, DEFAULT_LOGO, DEPT, UNI, FONT, load_spec,  # noqa: E402
                                 number_items, resolve, split_sentences, style_font, run_font, qa)

from docx import Document  # noqa: E402
from docx.shared import Inches as DInches, Pt as DPt  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

BLUE, GREEN = RGBColor(0x1A, 0x47, 0x99), RGBColor(0x52, 0xB5, 0x48)
INK, MUTED = RGBColor(0x1F, 0x29, 0x37), RGBColor(0x6B, 0x72, 0x80)
PALE, WHITE = RGBColor(0xEE, 0xF2, 0xFA), RGBColor(0xFF, 0xFF, 0xFF)
SW, SH = 13.333, 7.5
DESIGN_KEYS = ("uml", "class diagram", "er diagram", "erd", "dfd", "data flow", "flowchart", "activity", "sequence",
               "use case", "use-case", "schema", "state", "diagram", "workflow")
ARCH_KEYS = ("architecture", "block diagram", "layered", "system design", "circuit")


# --------------------------------------------------------------------------
# Content extraction from the report spec
# --------------------------------------------------------------------------
class Report:
    def __init__(self, spec, base):
        self.spec, self.base = spec, Path(base)
        self.mode = spec["mode"]
        self.meta = spec["meta"]
        self.refs = number_items(spec)
        self.blocks = []  # flat list of (chapter_index, block)
        for ci, ch in enumerate(spec["chapters"], 1):
            for b in ch["blocks"]:
                self.blocks.append((ci, b))

    def res(self, t):
        return resolve(str(t), self.refs)

    def section(self, prefix):
        out, level, on = [], None, False
        for _, b in self.blocks:
            ty = b.get("type")
            if ty in ("h2", "h3"):
                lv = 2 if ty == "h2" else 3
                txt = b["text"].strip()
                if on and lv <= level:
                    break
                if txt == prefix or txt.startswith(prefix + " "):
                    on, level = True, lv
                    continue
            elif on:
                out.append(b)
        return out

    def paras(self, prefix):
        return [self.res(b["text"]) for b in self.section(prefix) if b.get("type") == "p"]

    def items(self, prefix):
        out = []
        for b in self.section(prefix):
            if b.get("type") in ("bullets", "numbered"):
                out.extend(self.res(i) for i in b["items"])
        return out

    def points(self, prefix, n=5, width=120):
        its = self.items(prefix)
        if its:
            return [shorten(i, width) for i in its[:n]]
        out = []
        for p in self.paras(prefix):
            s = split_sentences(p)
            if s:
                out.append(shorten(s[0], width))
        return out[:n]

    def notes(self, prefix, n=3):
        ps = self.paras(prefix)
        sents = [s for p in ps for s in split_sentences(p)]
        return " ".join(sents[:n])

    def tables(self, kind):
        return [b for _, b in self.blocks if (b.get("kind") == kind) or (kind == "gantt" and b.get("type") == "gantt")]

    def figures(self):
        figs = []
        for ci, b in self.blocks:
            if b.get("type") == "figure":
                p = Path(b["path"])
                p = p if p.is_absolute() else self.base / p
                figs.append(dict(block=b, path=p, ch=ci, num=b["_num"], title=b["title"],
                                 text=(b["id"] + " " + b["title"]).lower()))
        return figs

    def ref_text(self, fig_id):
        tag = "{fig:" + fig_id + "}"
        for _, b in self.blocks:
            if b.get("type") == "p" and tag in b["text"]:
                return self.res(b["text"])
        return ""

    def sec_map(self, a_b, c):
        return c if self.mode == "C" else a_b


def shorten(text, n=120):
    t = re.sub(r"\s+", " ", str(text)).strip()
    t = re.sub(r"\s*\[\d+(?:\s*[,\u2013\-]\s*\d+)*\](?:\s*[\u2013\-]\s*\[\d+\])?", "", t)
    s = split_sentences(t)
    t = s[0] if s else t
    if len(t) > n:
        cut = t[:n]
        k = max(cut.rfind(", "), cut.rfind("; "), cut.rfind(": "))
        cut = cut[:k] if k > n * 0.55 else cut[:cut.rfind(" ")]
        t = cut
    return t.rstrip(".,;:")


# --------------------------------------------------------------------------
# Slide planning
# --------------------------------------------------------------------------
def plan_slides(rep):
    m, mode = rep.meta, rep.mode
    sm = rep.sec_map
    slides = []
    figs = rep.figures()
    arch = next((f for f in figs if any(k in f["text"] for k in ARCH_KEYS)), None)
    design = [f for f in figs if f is not arch and any(k in f["text"] for k in DESIGN_KEYS)]
    shots = [f for f in figs if f is not arch and f not in design]
    if arch is None and design:
        arch = design.pop(0)

    slides.append(dict(layout="title"))
    agenda = ["Problem and Objectives", "Literature and Gap Summary", "System Architecture and Design",
              "Implementation and Screenshots", "Testing and Results", "Standards, CEP and EA Mapping",
              "Limitations, Future Work and Q&A"]
    slides.append(dict(layout="bullets", title="Outline", bullets=agenda, numbered=True,
                       notes="Walk through the agenda in one sentence per item and state the time plan for the defense."))
    prob = rep.points(sm("1.1", "1.1"), 3, 140) + rep.points(sm("1.2", "1.2"), 2, 140)
    slides.append(dict(layout="bullets", title="Problem Statement and Motivation", bullets=prob[:5],
                       notes=rep.notes("1.1", 4) + " " + rep.notes("1.2", 2)))
    slides.append(dict(layout="bullets", title="Objectives", bullets=rep.points("1.3", 6, 115),
                       notes=rep.notes("1.3", 3) or "State each objective and link it to a later result slide."))
    gap = rep.tables("gap")
    if gap:
        g = gap[0]
        rows = g["rows"][:9]
        slides.append(dict(layout="table", title="Literature and Gap Summary", columns=g["columns"][:7],
                           rows=[r[:7] for r in rows],
                           bullets=[], notes=(rep.notes("2.3", 3) or rep.notes("2.2", 3)) + " "
                           + (f"The slide shows the first {len(rows)} of {len(g['rows'])} features." if len(g['rows']) > 9 else "")))
    else:
        pts = rep.points(sm("2.3", "1.5"), 3, 140) + rep.points(sm("2.2", "1.4"), 2, 140)
        slides.append(dict(layout="bullets", title="Literature and Gap Summary", bullets=pts[:5],
                           notes=rep.notes(sm("2.3", "1.5"), 3)))
    sd = sm("3.1.2", "2.1.2")
    if arch:
        slides.append(dict(layout="image", title="System Architecture", image=arch["path"],
                           caption=f"Figure {arch['num']}: {arch['title']}",
                           bullets=rep.points(sd, 2, 110),
                           notes=rep.ref_text(arch["block"]["id"]) or rep.notes(sd, 3)))
    else:
        slides.append(dict(layout="bullets", title="System Architecture", bullets=rep.points(sd, 5, 120),
                           notes=rep.notes(sd, 3)))
    if design:
        pick = design[:2]
        slides.append(dict(layout="images" if len(pick) > 1 else "image", title="Methodology and Core Design Models",
                           images=[dict(path=f["path"], caption=f"Figure {f['num']}: {f['title']}") for f in pick],
                           image=pick[0]["path"], caption=f"Figure {pick[0]['num']}: {pick[0]['title']}",
                           bullets=[] if len(pick) > 1 else rep.points("1.4", 2, 110),
                           notes=" ".join(rep.ref_text(f["block"]["id"]) for f in pick)))
    else:
        slides.append(dict(layout="bullets", title="Methodology", bullets=rep.points("1.4", 5, 120),
                           notes=rep.notes("1.4", 3)))
    env = sm("4.1", "3.1")
    tech = rep.points(env, 6, 120)
    slides.append(dict(layout="bullets", title="Tech Stack and Implementation Highlights", bullets=tech,
                       notes=rep.notes(env, 4)))
    n = len(shots)
    if n == 0:
        slides.append(dict(layout="bullets", title="Results and Discussion",
                           bullets=rep.points(sm("4.3", "3.3"), 5, 120), notes=rep.notes(sm("4.3", "3.3"), 4)))
    elif n <= 3:
        for f in shots:
            ref = rep.ref_text(f["block"]["id"])
            slides.append(dict(layout="image", title=f["title"], image=f["path"],
                               caption=f"Figure {f['num']}: {f['title']}",
                               bullets=[shorten(s, 110) for s in split_sentences(ref)[:2]] if ref else [],
                               notes=ref or rep.notes(sm("4.3", "3.3"), 3)))
    else:
        use = shots[:6]
        k = 3
        size = -(-len(use) // k)
        for i in range(0, len(use), size):
            grp = use[i:i + size]
            slides.append(dict(layout="images", title="Key Screenshots and Demo Highlights",
                               images=[dict(path=f["path"], caption=f"Figure {f['num']}: {f['title']}") for f in grp],
                               notes=" ".join(rep.ref_text(f["block"]["id"]) for f in grp)))
    tt = rep.tables("test")
    ts = sm("4.2", "3.2")
    if tt:
        t = tt[0]
        types = {}
        for r in t["rows"]:
            ty = r[1].strip() if len(r) > 1 else "Other"
            c = types.setdefault(ty, [0, 0])
            c[0] += 1
            c[1] += 1 if r[-1].strip().lower() == "pass" else 0
        total = len(t["rows"])
        passed = sum(v[1] for v in types.values())
        slides.append(dict(layout="table", title="Testing and Results", columns=["Type", "Cases", "Passed"],
                           rows=[[k, str(v[0]), str(v[1])] for k, v in types.items()] + [["Total", str(total), str(passed)]],
                           bullets=[f"{total} test cases across valid, invalid and boundary inputs",
                                    f"{passed} of {total} passed in the recorded run"] + rep.points(ts, 1, 110),
                           notes=rep.notes(ts, 3) + f" Full details are in the test case table of the report ({rep.refs.get('tab:' + t.get('id', ''), '')})."))
    else:
        slides.append(dict(layout="bullets", title="Performance and Results",
                           bullets=rep.points(ts, 3, 120) + rep.points(sm("4.3", "3.3"), 2, 120),
                           notes=rep.notes(ts, 3)))
    std = []
    for kind, label in (("ep", "Complex problem attributes"), ("kp", "Knowledge profile"), ("ea", "Engineering activities")):
        for b in rep.tables(kind):
            labels = dict(CHECK_SPECS[kind])
            std.append(f"{label}: " + ", ".join(f"{c} ({labels[c]})" for c in b.get("checked", []) if c in labels))
    for b in rep.tables("po"):
        std.append("Program outcomes: " + ", ".join(r[0] for r in b["rows"]))
    ethics = rep.points(sm("5.2.3", "4.1.3"), 1, 120)
    standards = rep.points("5.1.1", 1, 110) if mode != "C" else []
    slides.append(dict(layout="bullets", title="Engineering Standards, Ethics and CEP/EA Mapping",
                       bullets=(standards + ethics + std)[:6], small=True,
                       notes=rep.notes(sm("5.4.1", "4.3.2"), 3) + " " + rep.notes(sm("5.4.2", "4.3.3"), 2)))
    lim = rep.points(sm("6.2", "5.2"), 4, 105)
    fut = rep.points(sm("6.3", "5.3"), 4, 105)
    slides.append(dict(layout="two_col", title="Limitations and Future Work", left_title="Limitations", left=lim,
                       right_title="Future Work", right=fut,
                       notes=rep.notes(sm("6.2", "5.2"), 3) + " " + rep.notes(sm("6.3", "5.3"), 3)))
    slides.append(dict(layout="closing", bullets=rep.points(sm("6.1", "5.1"), 3, 115),
                       notes="Summarize the contribution in two sentences, then invite questions. "
                             "Every member should be ready to answer for the module listed in the task allocation."))
    return slides


# --------------------------------------------------------------------------
# PPTX drawing
# --------------------------------------------------------------------------
class Deck:
    def __init__(self, rep, logo):
        self.rep = rep
        self.logo = Path(logo)
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(SW), Inches(SH)
        self.blank = self.prs.slide_layouts[6]
        self.n = 0

    # -- primitives
    def text(self, slide, x, y, w, h, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, italic=False):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = Inches(0.05)
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = text
        f = r.font
        f.name, f.size, f.bold, f.italic = FONT, Pt(size), bold, italic
        f.color.rgb = color
        return tb

    def rect(self, slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
        s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        s.line.fill.background()
        s.shadow.inherit = False
        return s

    def bullets(self, slide, x, y, w, h, items, size=22, color=INK, numbered=False, gap=10):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        for i, it in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(gap)
            r = p.add_run()
            r.text = f"{i + 1}.  {it}" if numbered else f"\u2022  {it}"
            r.font.name, r.font.size = FONT, Pt(size)
            r.font.color.rgb = color
        return tb

    def fit_size(self, items, base=24, box_chars=520):
        total = sum(len(i) for i in items) + 25 * len(items)
        size = base
        while total > box_chars * (24 / size) ** 1.6 and size > 14:
            size -= 1
        return size

    def picture(self, slide, path, x, y, w, h):
        try:
            with Image.open(path) as im:
                iw, ih = im.size
        except Exception:
            return None
        sc = min(w / iw, h / ih)
        pw, ph = iw * sc, ih * sc
        pic = slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                       Inches(pw), Inches(ph))
        return pic

    def new(self, notes=""):
        s = self.prs.slides.add_slide(self.blank)
        self.n += 1
        if notes and notes.strip():
            s.notes_slide.notes_text_frame.text = re.sub(r"\s+", " ", notes).strip()
        return s

    def chrome(self, s, title):
        self.text(s, 0.6, 0.32, 11.0, 0.8, title, 30, True, BLUE, anchor=MSO_ANCHOR.MIDDLE)
        self.rect(s, 0.65, 1.12, 1.3, 0.07, GREEN)
        if self.logo.exists():
            s.shapes.add_picture(str(self.logo), Inches(12.05), Inches(0.28), height=Inches(0.8))
        self.rect(s, 0, 7.05, SW, 0.012, RGBColor(0xD1, 0xD5, 0xDB))
        self.text(s, 0.6, 7.08, 6, 0.3, UNI, 11, False, MUTED)
        self.text(s, 11.7, 7.08, 1.0, 0.3, str(self.n), 11, False, MUTED, align=PP_ALIGN.RIGHT)

    # -- layouts
    def title_slide(self, d):
        m, rep = self.rep.meta, self.rep
        s = self.new(d.get("notes") or "Introduce the team, the supervisor and the project title.")
        self.rect(s, 0, 0, 4.6, SH, BLUE)
        if self.logo.exists():
            s.shapes.add_picture(str(self.logo), Inches(1.1), Inches(1.7), width=Inches(2.4))
        self.text(s, 0.3, 4.6, 4.0, 1.0, UNI, 20, True, WHITE, PP_ALIGN.CENTER)
        self.text(s, 0.3, 5.5, 4.0, 0.5, "Dhaka, Bangladesh", 14, False, WHITE, PP_ALIGN.CENTER)
        self.text(s, 5.1, 0.9, 7.8, 1.9, m["title"], 34, True, BLUE, anchor=MSO_ANCHOR.MIDDLE)
        self.rect(s, 5.15, 2.9, 1.6, 0.07, GREEN)
        label = {"A": "Final Year Design Project Defense",
                 "B": f"Lab Project Presentation, {m.get('course_code', '')}: {m.get('course_title', '')}",
                 "C": f"Mini Lab Project Presentation, {m.get('course_code', '')}: {m.get('course_title', '')}"}[rep.mode]
        self.text(s, 5.1, 3.05, 7.8, 0.8, label, 18, True, INK)
        team = "\n".join(f"{t['name']}  (ID: {t['id']})" for t in m["team"])
        tb = self.text(s, 5.1, 3.9, 7.8, 1.9, team, 16, False, INK)
        sup = m["supervisor"]
        sv = f"Supervisor: {sup['name']}, {sup['designation']}"
        if m.get("co_supervisor"):
            c = m["co_supervisor"]
            sv += f"\nCo-Supervisor: {c['name']}, {c['designation']}"
        self.text(s, 5.1, 5.85, 7.8, 0.9, sv, 14, False, MUTED)
        self.text(s, 5.1, 6.7, 7.8, 0.4, m["date"], 13, False, MUTED)

    def bullets_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.chrome(s, d["title"])
        items = d.get("bullets", [])
        size = self.fit_size(items, 22 if d.get("small") else 24)
        self.bullets(s, 0.75, 1.5, 11.8, 5.3, items, size, numbered=d.get("numbered", False))

    def image_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.chrome(s, d["title"])
        items = d.get("bullets", [])
        if items:
            self.picture(s, d["image"], 0.65, 1.4, 7.9, 4.9)
            self.text(s, 0.65, 6.35, 7.9, 0.5, d.get("caption", ""), 12, False, MUTED, PP_ALIGN.CENTER, italic=True)
            self.bullets(s, 8.85, 1.6, 4.0, 5.0, items, self.fit_size(items, 18, 300), gap=12)
        else:
            self.picture(s, d["image"], 0.9, 1.4, 11.5, 4.95)
            self.text(s, 0.9, 6.4, 11.5, 0.5, d.get("caption", ""), 13, False, MUTED, PP_ALIGN.CENTER, italic=True)

    def images_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.chrome(s, d["title"])
        imgs = d["images"]
        k = len(imgs)
        gap = 0.3
        w = (11.9 - gap * (k - 1)) / k
        for i, im in enumerate(imgs):
            x = 0.7 + i * (w + gap)
            self.picture(s, im["path"], x, 1.45, w, 4.8)
            self.text(s, x, 6.3, w, 0.6, im.get("caption", ""), 12, False, MUTED, PP_ALIGN.CENTER, italic=True)

    def table_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.chrome(s, d["title"])
        cols, rows = d["columns"], d["rows"]
        items = d.get("bullets", [])
        width = 6.6 if items else 11.9
        nr, nc = len(rows) + 1, len(cols)
        h = min(5.2, 0.45 * nr)
        shape = s.shapes.add_table(nr, nc, Inches(0.7), Inches(1.5), Inches(width), Inches(h))
        t = shape.table
        weights = [max(len(str(c)), max([len(str(r[i])) for r in rows] + [3])) for i, c in enumerate(cols)]
        weights = [min(w, 28) + 6 for w in weights]
        tot = sum(weights)
        fs = 14 if nr * nc <= 24 else 12 if nr * nc <= 48 else 10
        for i in range(nc):
            t.columns[i].width = Inches(width * weights[i] / tot)
        for ci, c in enumerate(cols):
            cell = t.cell(0, ci)
            cell.text = str(c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = BLUE
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.name, r.font.size, r.font.bold = FONT, Pt(fs), True
                    r.font.color.rgb = WHITE
        for ri, row in enumerate(rows, 1):
            for ci in range(nc):
                cell = t.cell(ri, ci)
                val = str(row[ci]) if ci < len(row) else ""
                cell.text = val
                cell.fill.solid()
                cell.fill.fore_color.rgb = PALE if ri % 2 else WHITE
                for p in cell.text_frame.paragraphs:
                    p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
                    for r in p.runs:
                        r.font.name, r.font.size = FONT, Pt(fs)
                        r.font.color.rgb = GREEN if val.lower() == "yes" else INK
                        r.font.bold = val.lower() == "yes" or ri == nr - 1 and ci == 0 and False
        if items:
            self.bullets(s, 7.6, 1.6, 5.2, 4.8, items, self.fit_size(items, 20, 380), gap=12)

    def two_col_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.chrome(s, d["title"])
        for x, title, items in ((0.7, d["left_title"], d["left"]), (6.9, d["right_title"], d["right"])):
            self.rect(s, x, 1.5, 5.8, 0.55, BLUE)
            self.text(s, x + 0.1, 1.5, 5.6, 0.55, title, 20, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
            self.bullets(s, x, 2.2, 5.8, 4.6, items, self.fit_size(items, 18, 300), gap=10)

    def closing_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.rect(s, 0, 0, SW, SH, BLUE)
        self.rect(s, 0.8, 1.1, 1.3, 0.07, GREEN)
        self.text(s, 0.75, 0.4, 6, 0.7, "Conclusion", 28, True, WHITE)
        items = d.get("bullets", [])
        self.bullets(s, 0.8, 1.4, 6.3, 5.0, items, self.fit_size(items, 20, 380), color=WHITE, gap=12)
        self.rect(s, 7.6, 0.9, 5.1, 5.7, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE)
        if self.logo.exists():
            s.shapes.add_picture(str(self.logo), Inches(9.35), Inches(1.2), width=Inches(1.6))
        self.text(s, 7.7, 3.3, 4.9, 1.0, "Thank You", 40, True, BLUE, PP_ALIGN.CENTER)
        self.text(s, 7.7, 4.4, 4.9, 0.8, "Questions?", 30, False, INK, PP_ALIGN.CENTER)
        self.text(s, 7.7, 5.5, 4.9, 0.8, UNI, 13, False, MUTED, PP_ALIGN.CENTER)

    def render(self, slides):
        fn = dict(title=self.title_slide, bullets=self.bullets_slide, image=self.image_slide,
                  images=self.images_slide, table=self.table_slide, two_col=self.two_col_slide,
                  closing=self.closing_slide)
        for d in slides:
            fn[d["layout"]](d)

    def save(self, out):
        self.prs.save(out)


# --------------------------------------------------------------------------
# Viva prep sheet
# --------------------------------------------------------------------------
def first_sentences(text, n=3):
    return " ".join(split_sentences(re.sub(r"\s+", " ", text))[:n])


def build_viva_items(rep):
    sm = rep.sec_map
    C = {"Project Overview": [], "Architecture and Design": [], "Implementation and Testing": [],
         "Limitations and Future Work": [], "Engineering Standards, CEP and EA": [], "Team Contribution": []}

    def add(cat, q, a):
        a = (a or "").strip()
        if a:
            C[cat].append((q, a))
    add("Project Overview", "What problem does the project solve, and why does it matter?",
        first_sentences(" ".join(rep.paras("1.1")), 3))
    add("Project Overview", "What are the objectives of the project?", "; ".join(rep.items("1.3")))
    add("Project Overview", "What is the final outcome of the project?",
        first_sentences(" ".join(rep.paras(sm("1.5", "1.6"))), 3))
    sd = sm("3.1.2", "2.1.2")
    add("Architecture and Design", "Explain the system architecture.", first_sentences(" ".join(rep.paras(sd)), 4))
    if rep.mode != "C":
        add("Architecture and Design", "Which alternative designs did you consider, and why did you choose the final one?",
            first_sentences(" ".join(rep.paras("3.2")), 4))
    kw = re.compile(r"inherit|polymorph|encapsul|interface|abstract|pattern|singleton|strategy|factory|layer|exception",
                    re.I)
    sents = []
    for _, b in rep.blocks:
        if b.get("type") == "p":
            sents += [s for s in split_sentences(rep.res(b["text"])) if kw.search(s)]
    if sents:
        add("Architecture and Design", "Which design principles and patterns did you apply, and where?", " ".join(sents[:3]))
    for f in rep.figures():
        if any(k in f["text"] for k in DESIGN_KEYS + ARCH_KEYS):
            add("Architecture and Design", f"Walk us through Figure {f['num']} ({f['title']}).",
                first_sentences(rep.ref_text(f["block"]["id"]), 3))
    add("Implementation and Testing", "Which tools and versions did you use, and why?",
        first_sentences(" ".join(rep.paras(sm("4.1", "3.1"))), 3))
    ts = sm("4.2", "3.2")
    add("Implementation and Testing", "How did you test the system?", first_sentences(" ".join(rep.paras(ts)), 3))
    for t in rep.tables("test"):
        row = next((r for r in t["rows"] if len(r) > 1 and r[1].strip().lower() == "boundary"), None)
        if row:
            add("Implementation and Testing", f"Explain boundary test case {row[0]}.",
                f"Input or action: {row[2]}. Expected output: {row[3]}. Recorded result: {row[-1]}.")
    add("Implementation and Testing", "What do the results show?",
        first_sentences(" ".join(rep.paras(sm("4.3", "3.3"))), 3))
    lim = rep.items(sm("6.2", "5.2")) or [s for p in rep.paras(sm("6.2", "5.2")) for s in split_sentences(p)]
    fut = rep.items(sm("6.3", "5.3")) or [s for p in rep.paras(sm("6.3", "5.3")) for s in split_sentences(p)]
    for i, l in enumerate(lim[:4]):
        add("Limitations and Future Work", f"The report lists this limitation: \u201c{shorten(l, 140)}.\u201d How would you address it?",
            fut[i] if i < len(fut) else (fut[0] if fut else ""))
    add("Limitations and Future Work", "What would you improve with more time?", " ".join(fut[:3]))
    for kind in ("ep", "kp", "ea"):
        labels = dict(CHECK_SPECS[kind])
        for b in rep.tables(kind):
            for code in b.get("checked", []):
                ans = ""
                for _, x in rep.blocks:
                    if x.get("type") == "p" and re.match(rf"\s*{code}\b", x["text"]):
                        ans = rep.res(x["text"])
                        break
                    if x.get("type") == "table":
                        hit = next((r for r in x["rows"] if r and re.match(rf"\s*{code}\b", r[0])), None)
                        if hit:
                            ans = " ".join(hit[1:])
                            break
                add("Engineering Standards, CEP and EA", f"Why is {code} ({labels[code]}) mapped to your project?", ans)
    add("Engineering Standards, CEP and EA", "What ethical or privacy concerns apply, and how did you handle them?",
        first_sentences(" ".join(rep.paras(sm("5.2.3", "4.1.3"))), 3))
    add("Engineering Standards, CEP and EA", "How does the project affect society and the environment?",
        first_sentences(" ".join(rep.paras(sm("5.2.2", "4.1.2"))), 3))
    owners = {}
    for g in rep.tables("gantt"):
        for t in g.get("tasks", []):
            if t.get("owner"):
                owners.setdefault(t["owner"], []).append(t["name"])
    for t in rep.tables("team"):
        for r in t["rows"]:
            owners.setdefault(r[0], []).append(", ".join(r[1:]))
    if owners:
        add("Team Contribution", "Which part of the project did each member build?",
            " ".join(f"{k}: {'; '.join(v)}." for k, v in owners.items()))
    add("Team Contribution", "Which part of the code did you write personally, and can you explain it line by line?",
        "Each member answers from the personally owned module named in the task allocation. "
        "Open that module before the viva and be ready to explain its classes, methods and test cases.")
    for x in rep.spec.get("defense", {}).get("viva", []):
        C.setdefault(x.get("category", "Additional Questions"), []).append((x["q"], x["a"]))
    return {k: v for k, v in C.items() if v}


def build_viva(rep, out):
    items = build_viva_items(rep)
    d = Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = DInches(8.2677), DInches(11.6929)
    for a in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, a, DInches(1))
    style_font(d.styles["Normal"], 11)
    d.styles["Normal"].paragraph_format.space_after = DPt(4)
    d.styles["Normal"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for nm, sz in (("Heading 1", 18), ("Heading 2", 14)):
        style_font(d.styles[nm], sz, bold=True)
    m = rep.meta
    d.add_paragraph(f"Viva Preparation Sheet: {m['title']}", style="Heading 1")
    p = d.add_paragraph()
    r = p.add_run("Team: " + "; ".join(f"{t['name']} ({t['id']})" for t in m["team"]))
    run_font(r, size=11)
    p = d.add_paragraph()
    r = p.add_run(f"Supervisor: {m['supervisor']['name']}, {m['supervisor']['designation']}")
    run_font(r, size=11)
    note = d.add_paragraph()
    r = note.add_run("Answers below are drawn from the submitted report. Rehearse them in your own words and "
                     "verify each against the running application before the viva.")
    run_font(r, size=10, italic=True)
    qn_ = 0
    for cat, qa_ in items.items():
        d.add_paragraph(cat, style="Heading 2")
        for q, a in qa_:
            qn_ += 1
            p = d.add_paragraph()
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = DPt(6)
            run_font(p.add_run(f"Q{qn_}. {q}"), size=11, bold=True)
            p = d.add_paragraph()
            p.paragraph_format.left_indent = DInches(0.25)
            run_font(p.add_run(a), size=11)
    d.core_properties.title = f"Viva Preparation Sheet: {m['title']}"
    d.save(out)
    return qn_


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the DIU defense deck (.pptx) and viva sheet (.docx).")
    ap.add_argument("--input", "-i", required=True, help="report JSON (same file as the report generator)")
    ap.add_argument("--output", "-o", required=True, help="output .pptx path")
    ap.add_argument("--viva", help="also write the Viva Q&A prep sheet (.docx) to this path")
    ap.add_argument("--logo", help="logo PNG (default: assets/diu-logo.png)")
    ap.add_argument("--skip-qa", action="store_true", help="do not run the report QA gate first")
    a = ap.parse_args(argv)
    spec, base = load_spec(a.input)
    if not a.skip_qa:
        errs = [m for l, m in qa(spec, base) if l == "error"]
        if errs:
            print("The report JSON has QA errors; fix them first (python generate_diu_report.py --check-only):")
            for m in errs[:15]:
                print("  ERROR", m)
            return 1
    rep = Report(spec, base)
    custom = spec.get("defense", {}).get("slides")
    slides = custom if custom else plan_slides(rep)
    for d in slides:
        for k in ("image",):
            if k in d and d[k] and not Path(str(d[k])).is_absolute():
                d[k] = str(Path(base) / str(d[k]))
        for im in d.get("images", []):
            if not Path(str(im["path"])).is_absolute():
                im["path"] = str(Path(base) / str(im["path"]))
    logo = a.logo or rep.meta.get("logo") or DEFAULT_LOGO
    deck = Deck(rep, logo)
    deck.render(slides)
    deck.save(a.output)
    n = len(slides)
    print(f"Built {a.output}: {n} slides" + ("" if 12 <= n <= 15 else "  (WARNING: DIU decks should have 12-15 slides)"))
    if a.viva:
        k = build_viva(rep, a.viva)
        print(f"Built {a.viva}: {k} questions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
