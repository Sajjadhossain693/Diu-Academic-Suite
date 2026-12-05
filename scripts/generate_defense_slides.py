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
Repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_diu_report import (CHECK_SPECS, DEFAULT_LOGO, DEPT, UNI, FONT, load_spec,  # noqa: E402
                                 number_items, resolve, split_sentences, style_font, run_font, qa,
                                 gap_rows, gap_norm, MODE_NAMES)

from docx import Document  # noqa: E402
from docx.shared import Inches as DInches, Pt as DPt  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

BLUE, GREEN = RGBColor(0x1A, 0x47, 0x99), RGBColor(0x52, 0xB5, 0x48)
INK, MUTED = RGBColor(0x1F, 0x29, 0x37), RGBColor(0x6B, 0x72, 0x80)
PALE, WHITE = RGBColor(0xEE, 0xF2, 0xFA), RGBColor(0xFF, 0xFF, 0xFF)
SW, SH = 13.333, 7.5
GAP_RGB = {"yes": RGBColor(0x00, 0xB0, 0x50), "no": RGBColor(0xFF, 0x00, 0x00), "partial": RGBColor(0xFF, 0xC0, 0x00)}
DESIGN_KEYS = ("uml", "module", "component", "gate", "entity", "research", "state machine", "context", "class diagram", "er diagram", "erd", "dfd", "data flow", "flowchart", "activity", "sequence",
               "use case", "use-case", "schema", "state", "diagram", "workflow")
ARCH_KEYS = ("architecture", "block diagram", "layered", "system design", "circuit")


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzcsKwjAQheFXmRdoUhEEuxOK4EaE4rrEZNpMyY1Msij48GbTjevz853x8YabVgY9aZgqFYQvqFpszAOw2jZlbGRWFC7Xc5tsKYkHKVcqtn6Ejl5Of5UcqXaH2R3mQg6bqDOlwnLFgFkVnA0uGBhndmSQRdpb+opuv8fs4RlDO/CYNSkHJ9GL/gew8j76"
__origin_sha256__ = "9c9042be3ea1f703d29b3c53a757fe7a477c739e6867eb0faa4c580f1f6e3cdc"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e237564696c637f55637e656665646f55647162756e65676f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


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
        out, level, on, cur = [], None, False, None
        for ci, b in self.blocks:
            if on and ci != cur:   # a section never runs into the next chapter
                break
            ty = b.get("type")
            if ty in ("h2", "h3"):
                lv = 2 if ty == "h2" else 3
                txt = b["text"].strip()
                if on and lv <= level:
                    break
                if txt == prefix or txt.startswith(prefix + " "):
                    on, level, cur = True, lv, ci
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

    def chapter_points(self, ci, n=5, width=120):
        """First sentences of a chapter's paragraphs and list items (used for Mode D)."""
        out = []
        for c, b in self.blocks:
            if c != ci:
                continue
            if b.get("type") in ("bullets", "numbered"):
                out += [shorten(self.res(i), width) for i in b["items"]]
            elif b.get("type") == "p":
                s_ = split_sentences(self.res(b["text"]))
                if s_ and not re.match(r"^(Figure|Table) \d", s_[0]):
                    out.append(shorten(s_[0], width))
        return [x for x in out if x][:n]

    def chapter_notes(self, ci, n=4):
        sents = []
        for c, b in self.blocks:
            if c == ci and b.get("type") == "p":
                sents += split_sentences(self.res(b["text"]))
        return " ".join(sents[:n])

    def figures(self):
        figs = []
        for ci, b in self.blocks:
            if b.get("type") == "figure" and not b.get("_placeholder"):   # no empty frames on slides
                p = Path(b["path"])
                p = p if p.is_absolute() else self.base / p
                kind = b.get("_diagram_kind", "")
                figs.append(dict(block=b, path=p, ch=ci, num=b["_num"], title=b["title"], kind=kind,
                                 text=(b["id"] + " " + b["title"] + " " + kind).lower()))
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
GAP_ROWS_PER_SLIDE = 8


def gap_slides(g, title, notes):
    """Every gap feature is shown: up to 8 rows per slide, split evenly (14 rows -> 7 + 7)."""
    gcols, grows = gap_rows(g)
    if not grows:
        return []
    parts = -(-len(grows) // GAP_ROWS_PER_SLIDE)
    per = -(-len(grows) // parts)
    out = []
    for k in range(parts):
        chunk = grows[k * per:(k + 1) * per]
        t = title if parts == 1 else f"{title} ({k + 1}/{parts})"
        out.append(dict(layout="table", title=t, columns=gcols[:7], gap=True,
                        rows=[r[:7] for r in chunk], bullets=[], notes=notes))
    return out


def plan_slides(rep):
    m, mode = rep.meta, rep.mode
    sm = rep.sec_map
    slides = []
    figs = rep.figures()
    if mode == "D":
        return plan_slides_d(rep)
    arch = next((f for f in figs if f["kind"] in ("component", "module")), None) or \
        next((f for f in figs if any(k in f["text"] for k in ARCH_KEYS) and f["kind"] != "chart"), None)
    design = [f for f in figs if f is not arch and f["kind"] != "chart" and
              (f["kind"] or any(k in f["text"] for k in DESIGN_KEYS))]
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
        slides.extend(gap_slides(g, "Literature and Gap Summary",
                                 (rep.notes("2.3", 3) or rep.notes("2.2", 3))))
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


def plan_slides_d(rep):
    """Mode D (industry activity report): a slide per chapter (two for a long chapter), its figures,
    a What We Learned slide and the closing slide; 12-15 slides."""
    chs = rep.spec["chapters"]
    figs = rep.figures()
    slides = [dict(layout="title"),
              dict(layout="bullets", title="Outline", numbered=True,
                   bullets=[c["title"] for c in chs] + ["Questions and Answers"],
                   notes="Walk through the agenda in one sentence per item.")]
    fig_by_ch = {}
    for f in figs:
        fig_by_ch.setdefault(f["ch"], []).append(f)
    last = len(chs)
    budget = 15 - 2

    def section_points(ci):
        out = []
        for b in chs[ci - 1]["blocks"]:
            if b.get("type") == "h2" and re.match(r"^\d+\.\d+ ", b["text"]):
                num, title = b["text"].split(" ", 1)
                body = " ".join(rep.res(x["text"]) for x in rep.section(num) if x.get("type") == "p")
                if not body:
                    body = " ".join(rep.res(i) for x in rep.section(num) if x.get("type") == "bullets"
                                    for i in x["items"][:1])
                first = split_sentences(body)[:1]
                out.append(shorten(f"{title}: {first[0]}" if first else title, 120))
        return out

    for ci, ch in enumerate(chs[:-1], 1):
        sp = section_points(ci)
        if len(sp) > 4:
            half = -(-len(sp) // 2)
            for k, part in enumerate((sp[:half], sp[half:]), 1):
                slides.append(dict(layout="bullets", title=f"{ch['title']} ({k}/2)", bullets=part,
                                   notes=rep.chapter_notes(ci)))
        else:
            pts = sp or rep.chapter_points(ci, 5)
            if pts:
                slides.append(dict(layout="bullets", title=ch["title"], bullets=pts, notes=rep.chapter_notes(ci)))
        for f in fig_by_ch.get(ci, [])[:3]:
            if len(slides) >= budget - (last - ci):
                break
            ref = rep.ref_text(f["block"]["id"])
            slides.append(dict(layout="image", title=f["title"], image=f["path"], caption=f"Figure {f['num']}: {f['title']}",
                               bullets=[shorten(s_, 110) for s_ in split_sentences(ref)[:2]] if ref else [],
                               notes=ref or rep.chapter_notes(ci)))
        for g in [b for c, b in rep.blocks if c == ci and b.get("kind") == "gap"][:1]:
            if len(slides) < budget:
                slides.extend(gap_slides(g, "Gap Analysis", shorten(g.get("summary", ""), 400)))
    learned = [rep.res(b["text"]) for b in chs[-1]["blocks"] if b.get("type") == "p"]
    concl_at = next((i for i, b in enumerate(chs[-1]["blocks"])
                     if b.get("type") == "h2" and b["text"].strip().lower() == "conclusion"), None)
    if concl_at is not None:
        learned = [rep.res(b["text"]) for b in chs[-1]["blocks"][:concl_at] if b.get("type") == "p"]
        concl = [rep.res(b["text"]) for b in chs[-1]["blocks"][concl_at:] if b.get("type") == "p"]
    else:
        concl = learned
    if learned and len(slides) < 14:
        slides.append(dict(layout="bullets", title=chs[-1]["title"],
                           bullets=[shorten(first_sentences(x, 1), 130) for x in learned[:4]],
                           notes=" ".join(learned)))
    slides.append(dict(layout="closing",
                       bullets=[shorten(x, 115) for x in split_sentences(" ".join(concl))[:3]] or rep.chapter_points(last, 3, 115),
                       notes="Summarize the contribution in two sentences, then invite questions."))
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
        # DIU defense look (mode A); UniqueDeck replaces these with a per-team theme
        self.primary, self.accent, self.ink, self.muted, self.pale = BLUE, GREEN, INK, MUTED, PALE
        self.font, self.head_font, self.glyph, self.bg = FONT, FONT, "\u2022", None

    # -- primitives
    def text(self, slide, x, y, w, h, text, size=18, bold=False, color=None, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, italic=False):
        color = self.ink if color is None else color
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
        f.name, f.size, f.bold, f.italic = (self.head_font if bold and size >= 24 else self.font), Pt(size), bold, italic
        f.color.rgb = color
        return tb

    def rect(self, slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
        s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        s.line.fill.background()
        s.shadow.inherit = False
        return s

    def bullets(self, slide, x, y, w, h, items, size=22, color=None, numbered=False, gap=10):
        color = self.ink if color is None else color
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        # shrink-on-overflow as a second safety net (PowerPoint and LibreOffice honour it)
        tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        size = self.fit_box(items, w, h, size, gap)
        for i, it in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(gap)
            r = p.add_run()
            r.text = f"{i + 1}.  {it}" if numbered else f"{self.glyph}  {it}"
            r.font.name, r.font.size = self.font, Pt(size)
            r.font.color.rgb = color
        return tb

    @staticmethod
    def fit_box(items, w, h, size, gap=10, min_size=12):
        """Largest font (<= size) at which the wrapped bullets fit the box height."""
        s = size
        while s > min_size:
            cpl = max(10, int(w * 72 / (s * 0.5)))          # characters per line
            lines = sum(max(1, -(-(len(str(i)) + 4) // cpl)) for i in items)
            need = lines * s * 1.2 / 72 + len(items) * gap / 72 + 0.1
            if need <= h:
                break
            s -= 1
        return s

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
        if self.bg is not None:
            s.background.fill.solid()
            s.background.fill.fore_color.rgb = self.bg
        if notes and notes.strip():
            s.notes_slide.notes_text_frame.text = re.sub(r"\s+", " ", notes).strip()
        return s

    def chrome(self, s, title):
        size = 30
        while size > 18 and len(title) * size * 0.5 / 72 > 11.0:
            size -= 1
        self.text(s, 0.6, 0.32, 11.0, 0.8, title, size, True, self.primary, anchor=MSO_ANCHOR.MIDDLE)
        self.rect(s, 0.65, 1.12, 1.3, 0.07, self.accent)
        if self.logo.exists():
            s.shapes.add_picture(str(self.logo), Inches(12.05), Inches(0.28), height=Inches(0.8))
        self.rect(s, 0, 7.05, SW, 0.012, RGBColor(0xD1, 0xD5, 0xDB))
        self.text(s, 0.6, 7.08, 6, 0.3, UNI, 11, False, self.muted)
        self.text(s, 11.7, 7.08, 1.0, 0.3, str(self.n), 11, False, self.muted, align=PP_ALIGN.RIGHT)

    # -- layouts
    def title_slide(self, d):
        m, rep = self.rep.meta, self.rep
        s = self.new(d.get("notes") or "Introduce the team, the supervisor and the project title.")
        self.rect(s, 0, 0, 4.6, SH, self.primary)
        if self.logo.exists():
            s.shapes.add_picture(str(self.logo), Inches(1.1), Inches(1.7), width=Inches(2.4))
        self.text(s, 0.3, 4.6, 4.0, 1.0, UNI, 20, True, WHITE, PP_ALIGN.CENTER)
        self.text(s, 0.3, 5.5, 4.0, 0.5, "Dhaka, Bangladesh", 14, False, WHITE, PP_ALIGN.CENTER)
        ts = 34
        while ts > 20:
            cpl = int(7.8 * 72 / (ts * 0.52))
            lines = -(-len(m["title"]) // cpl)
            if lines * ts * 1.2 / 72 <= 1.85:
                break
            ts -= 1
        self.text(s, 5.1, 0.9, 7.8, 1.9, m["title"], ts, True, self.primary, anchor=MSO_ANCHOR.MIDDLE)
        self.rect(s, 5.15, 2.9, 1.6, 0.07, self.accent)
        course = f"{m.get('course_code', '')}: {m.get('course_title', '')}".strip(": ")
        label = {"A": "Final Year Design Project Defense",
                 "B": f"Lab Project Presentation, {course}",
                 "C": f"Mini Lab Project Presentation, {course}",
                 "D": f"{m.get('report_label') or 'Project'} Presentation" + (f", {course}" if course else "")}[rep.mode]
        self.text(s, 5.1, 3.05, 7.8, 0.8, label, 18 if len(label) < 70 else 15, True, self.ink)
        team = "\n".join(f"{t['name']}  (ID: {t['id']})" for t in m["team"])
        n = len(m["team"])
        fs_team = 16 if n <= 4 else 14 if n <= 5 else 12 if n <= 7 else 10
        tb = self.text(s, 5.1, 3.9, 7.8, 1.9, team, fs_team, False, self.ink)
        sup = m["supervisor"]
        sv = f"Supervisor: {sup['name']}, {sup['designation']}"
        if m.get("co_supervisor"):
            c = m["co_supervisor"]
            sv += f"\nCo-Supervisor: {c['name']}, {c['designation']}"
        self.text(s, 5.1, 5.85, 7.8, 0.9, sv, 14, False, self.muted)
        self.text(s, 5.1, 6.7, 7.8, 0.4, m["date"], 13, False, self.muted)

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
            self.text(s, 0.65, 6.35, 7.9, 0.5, d.get("caption", ""), 12, False, self.muted, PP_ALIGN.CENTER, italic=True)
            self.bullets(s, 8.85, 1.6, 4.0, 5.0, items, self.fit_size(items, 18, 300), gap=12)
        else:
            self.picture(s, d["image"], 0.9, 1.4, 11.5, 4.95)
            self.text(s, 0.9, 6.4, 11.5, 0.5, d.get("caption", ""), 13, False, self.muted, PP_ALIGN.CENTER, italic=True)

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
            self.text(s, x, 6.3, w, 0.6, im.get("caption", ""), 12, False, self.muted, PP_ALIGN.CENTER, italic=True)

    def table_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.chrome(s, d["title"])
        cols, rows = d["columns"], d["rows"]
        items = d.get("bullets", [])
        width = 6.6 if items else 11.9
        nr, nc = len(rows) + 1, len(cols)
        h = min(5.2, 0.42 * nr)
        shape = s.shapes.add_table(nr, nc, Inches(0.7), Inches(1.5), Inches(width), Inches(h))
        t = shape.table
        weights = [max(len(str(c)), max([len(str(r[i])) for r in rows] + [3])) for i, c in enumerate(cols)]
        weights = [min(w, 28) + 6 for w in weights]
        tot = sum(weights)
        fs = 14 if nr * nc <= 24 else 12 if nr * nc <= 48 else 10
        longest = max(len(str(x)) for r in [cols] + rows for x in r)
        if longest > 28 or nc > 6:
            fs = min(fs, 11)
        for i in range(nc):
            t.columns[i].width = Inches(width * weights[i] / tot)
        for ci, c in enumerate(cols):
            cell = t.cell(0, ci)
            cell.text = str(c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = self.primary
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.name, r.font.size, r.font.bold = self.font, Pt(fs), True
                    r.font.color.rgb = WHITE
        for ri, row in enumerate(rows, 1):
            for ci in range(nc):
                cell = t.cell(ri, ci)
                val = str(row[ci]) if ci < len(row) else ""
                cell.text = val
                cell.fill.solid()
                gv = gap_norm(val).lower() if (d.get("gap") and ci) else ""
                cell.fill.fore_color.rgb = GAP_RGB[gv] if gv in GAP_RGB else (self.pale if ri % 2 else WHITE)
                cell.margin_top = cell.margin_bottom = Inches(0.03)
                for p in cell.text_frame.paragraphs:
                    p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
                    for r in p.runs:
                        r.font.name, r.font.size = self.font, Pt(fs)
                        if gv in GAP_RGB:
                            r.font.color.rgb = self.ink if gv == "partial" else WHITE
                            r.font.bold = True
                        else:
                            r.font.color.rgb = self.accent if val.lower() == "yes" else self.ink
                            r.font.bold = val.lower() == "yes"
        if items:
            self.bullets(s, 7.6, 1.6, 5.2, 4.8, items, self.fit_size(items, 20, 380), gap=12)

    def two_col_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.chrome(s, d["title"])
        for x, title, items in ((0.7, d["left_title"], d["left"]), (6.9, d["right_title"], d["right"])):
            self.rect(s, x, 1.5, 5.8, 0.55, self.primary)
            self.text(s, x + 0.1, 1.5, 5.6, 0.55, title, 20, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
            self.bullets(s, x, 2.2, 5.8, 4.6, items, self.fit_size(items, 18, 300), gap=10)

    def closing_slide(self, d):
        s = self.new(d.get("notes", ""))
        self.rect(s, 0, 0, SW, SH, self.primary)
        self.rect(s, 0.8, 1.1, 1.3, 0.07, self.accent)
        self.text(s, 0.75, 0.4, 6, 0.7, "Conclusion", 28, True, WHITE)
        items = d.get("bullets", [])
        self.bullets(s, 0.8, 1.4, 6.3, 5.0, items, self.fit_size(items, 20, 380), color=WHITE, gap=12)
        self.rect(s, 7.6, 0.9, 5.1, 5.7, WHITE, MSO_SHAPE.ROUNDED_RECTANGLE)
        if self.logo.exists():
            s.shapes.add_picture(str(self.logo), Inches(9.35), Inches(1.2), width=Inches(1.6))
        self.text(s, 7.7, 3.3, 4.9, 1.0, "Thank You", 40, True, self.primary, PP_ALIGN.CENTER)
        self.text(s, 7.7, 4.4, 4.9, 0.8, "Questions?", 30, False, self.ink, PP_ALIGN.CENTER)
        self.text(s, 7.7, 5.5, 4.9, 0.8, UNI, 13, False, self.muted, PP_ALIGN.CENTER)

    def render(self, slides):
        fn = dict(title=self.title_slide, bullets=self.bullets_slide, image=self.image_slide,
                  images=self.images_slide, table=self.table_slide, two_col=self.two_col_slide,
                  closing=self.closing_slide)
        for d in slides:
            fn[d["layout"]](d)

    def save(self, out):
        self.prs.save(out)


# --------------------------------------------------------------------------
# Unique presentation decks (lab and industry reports): no DIU template, a theme of its own per team
# --------------------------------------------------------------------------
def _rgb(h):
    return RGBColor.from_string(h)


PALETTES = [  # name: primary, accent, ink, muted, pale
    ("teal-coral", "0F766E", "F97316", "1F2937", "6B7280", "E6F4F1"),
    ("indigo-amber", "3730A3", "D97706", "1E1B4B", "6B7280", "EEF0FB"),
    ("forest-lime", "166534", "65A30D", "14261A", "5F6B63", "EAF5EC"),
    ("plum-pink", "6B21A8", "DB2777", "2A1338", "6E6478", "F4ECFA"),
    ("navy-cyan", "0C4A6E", "0891B2", "0F1E2C", "5B6B78", "E6F1F7"),
    ("crimson-slate", "9F1239", "475569", "2B1118", "6B6467", "FBEDF1"),
    ("charcoal-gold", "1F2937", "CA8A04", "111827", "6B7280", "F3F4F6"),
    ("ocean-orange", "1E40AF", "EA580C", "172033", "64748B", "EAF0FC"),
    ("emerald-violet", "047857", "7C3AED", "10251E", "5E6B66", "E8F6F1"),
    ("cocoa-teal", "78350F", "0D9488", "2B1A0E", "75685E", "F7EFE7"),
    ("steel-red", "334155", "DC2626", "0F172A", "64748B", "EEF1F5"),
    ("ink-mint", "1E3A5F", "10B981", "132235", "5F6F80", "E9F0F7"),
]
FONT_PAIRS = [("Georgia", "Calibri"), ("Trebuchet MS", "Calibri"), ("Cambria", "Calibri"),
              ("Century Gothic", "Calibri"), ("Palatino Linotype", "Arial"), ("Segoe UI", "Segoe UI"),
              ("Verdana", "Verdana"), ("Calibri", "Calibri")]
GLYPHS = ["\u2022", "\u25B8", "\u25A0", "\u2013", "\u25C6", "\u203A", "\u25CF"]
BACKGROUNDS = ["FFFFFF", "FAF7F2", "F7F9FC", None]
TITLE_VARIANTS = {  # fixed headings of the automatic plan, reworded per team (meaning unchanged)
    "Outline": ["Outline", "Agenda", "Presentation Roadmap", "What We Will Cover"],
    "Problem Statement and Motivation": ["Problem Statement and Motivation", "The Problem We Address",
                                         "Why This Project", "Motivation and Problem"],
    "Objectives": ["Objectives", "Project Goals", "What We Set Out to Do", "Our Objectives"],
    "Literature and Gap Summary": ["Literature and Gap Summary", "Existing Solutions and Gaps",
                                   "How Others Solve It", "Related Work and Gaps"],
    "System Architecture": ["System Architecture", "How the System Is Built", "Architecture Overview",
                            "System Structure"],
    "Methodology and Core Design Models": ["Methodology and Core Design Models", "Design Models",
                                           "How We Designed It", "Methodology and Design"],
    "Tech Stack and Implementation Highlights": ["Tech Stack and Implementation Highlights", "Implementation",
                                                 "Building the System", "Tools and Implementation"],
    "Testing and Results": ["Testing and Results", "Results", "How We Tested It", "Evaluation and Results"],
    "Performance and Results": ["Performance and Results", "Measured Performance", "Results at a Glance",
                                "Performance"],
    "Engineering Standards, Ethics and CEP/EA Mapping": ["Engineering Standards, Ethics and CEP/EA Mapping",
                                                         "Standards, Ethics and Complex Engineering Mapping",
                                                         "Professional and Engineering Considerations",
                                                         "Standards and CEP/EA Mapping"],
    "Limitations and Future Work": ["Limitations and Future Work", "Limits and Next Steps",
                                    "What Comes Next", "Current Limits and Future Plans"],
    "Introduction": ["Introduction", "Getting Started", "About the Tool", "Background"],
    "Feature Overview": ["Feature Overview", "The Feature at a Glance", "What the Feature Does", "Feature Overview"],
    "Technical Deep Dive": ["Technical Deep Dive", "Under the Hood", "How It Works Inside", "Inside the Feature"],
    "OOP Fundamentals Connection": ["OOP Fundamentals Connection", "OOP Concepts in the Feature",
                                    "Where OOP Appears", "Object-Oriented View"],
    "Trade-offs and Design Decisions": ["Trade-offs and Design Decisions", "Design Choices and Costs",
                                        "Why It Is Built This Way", "Trade-offs"],
    "What We Learned": ["What We Learned", "Lessons Learned", "Our Takeaways", "Reflections"],
}  # None: very light tint of the primary colour


class UniqueDeck(Deck):
    """Same content as the defense deck, but with a theme chosen from the team, title and course, so two teams
    with the same topic still get different-looking decks. defense.theme in the front matter overrides parts:
    {"palette": "teal-coral", "fonts": ["Georgia", "Calibri"], "title": 0-3, "chrome": 0-3, "seed": "any text"}."""

    def __init__(self, rep, logo):
        super().__init__(rep, logo)
        import hashlib
        import random
        m = rep.meta
        th = (rep.spec.get("defense") or {}).get("theme") or {}
        key = "|".join([str(m.get("title", "")), str(m.get("course_code", "")),
                        ",".join(sorted(str(t.get("id", "")) for t in m.get("team", []))), str(th.get("seed", ""))])
        rnd = random.Random(int(hashlib.sha256(key.encode()).hexdigest(), 16))
        pal = next((x for x in PALETTES if x[0] == th.get("palette")), None) or rnd.choice(PALETTES)
        self.theme_name = pal[0]
        self.primary, self.accent, self.ink, self.muted, self.pale = (_rgb(c) for c in pal[1:])
        fonts = th.get("fonts") or rnd.choice(FONT_PAIRS)
        self.head_font, self.font = fonts[0], fonts[1]
        self.glyph = th.get("glyph") or rnd.choice(GLYPHS)
        bg = rnd.choice(BACKGROUNDS)
        self.bg = _rgb(bg) if bg else _rgb(self._mix(pal[5], "FFFFFF", 0.55))
        self.title_variant = int(th.get("title", rnd.randrange(4))) % 4
        self.chrome_variant = int(th.get("chrome", rnd.randrange(4))) % 4
        self.close_variant = rnd.randrange(3)
        self.short = shorten(str(m.get("title", "")), 70)
        self.wording = rnd.randrange(4)

    def render(self, slides):
        for d in slides:  # reword the automatic headings (custom defense.slides titles are kept as written)
            t = str(d.get("title", ""))
            mm = re.match(r"^(.*?)(\s*\(\d+/\d+\))?$", t)
            base, part = mm.group(1), mm.group(2) or ""
            if base in TITLE_VARIANTS and not d.get("_keep_title"):
                d["title"] = TITLE_VARIANTS[base][self.wording] + part
        super().render(slides)

    @staticmethod
    def _mix(a, b, t):
        ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
        cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
        return "".join(f"{round(x * (1 - t) + y * t):02X}" for x, y in zip(ca, cb))

    def _title_size(self, title, width, height, top=34, low=20):
        ts = top
        while ts > low:
            cpl = int(width * 72 / (ts * 0.52))
            if -(-len(title) // cpl) * ts * 1.2 / 72 <= height:
                break
            ts -= 1
        return ts

    def _label(self):
        m = self.rep.meta
        course = f"{m.get('course_code', '')}: {m.get('course_title', '')}".strip(": ")
        kind = {"B": "Lab Project", "C": "Mini Lab Project",
                "D": m.get("report_label") or "Industry Activity Report"}.get(self.rep.mode, "Project")
        return kind, course

    def _people(self):
        m = self.rep.meta
        team = "\n".join(f"{t['name']}  ({t['id']})" for t in m["team"])
        sup = m["supervisor"]
        sv = f"Instructor: {sup['name']}, {sup['designation']}"
        if m.get("co_supervisor"):
            c = m["co_supervisor"]
            sv += f"\nCo-Instructor: {c['name']}, {c['designation']}"
        n = len(m["team"])
        return team, sv, (16 if n <= 4 else 14 if n <= 5 else 12 if n <= 7 else 10)

    def title_slide(self, d):
        m = self.rep.meta
        s = self.new(d.get("notes") or "Introduce the team, the instructor and the project title.")
        kind, course = self._label()
        team, sv, fs = self._people()
        title, W = m["title"], WHITE
        v = self.title_variant
        if v == 0:    # colour panel on the left, details on the right
            self.rect(s, 0, 0, 5.4, SH, self.primary)
            self.rect(s, 5.4, 0, 0.12, SH, self.accent)
            self.text(s, 0.55, 0.7, 4.5, 0.5, kind.upper(), 14, True, W)
            self.text(s, 0.55, 1.3, 4.5, 3.9, title, self._title_size(title, 4.5, 3.8, 32), True, W,
                      anchor=MSO_ANCHOR.MIDDLE)
            self.text(s, 0.55, 6.3, 4.5, 0.6, course, 13, False, W)
            self.text(s, 6.0, 1.2, 6.8, 0.4, "Presented by", 14, True, self.accent)
            self.text(s, 6.0, 1.65, 6.8, 2.6, team, fs)
            self.text(s, 6.0, 4.6, 6.8, 0.9, sv, 14, False, self.muted)
            self.text(s, 6.0, 5.6, 6.8, 0.5, f"{DEPT}, {UNI}", 12, False, self.muted)
            self.text(s, 6.0, 6.3, 6.8, 0.4, m["date"], 12, False, self.muted)
        elif v == 1:  # full-bleed colour, large title, details at the bottom
            self.rect(s, 0, 0, SW, SH, self.primary)
            self.rect(s, 0.8, 1.0, 0.12, 2.6, self.accent)
            self.text(s, 1.15, 0.85, 11.2, 0.5, f"{kind}  |  {course}" if course else kind, 15, True, self.pale)
            self.text(s, 1.15, 1.4, 11.2, 2.4, title, self._title_size(title, 11.2, 2.3, 40, 24), True, W,
                      anchor=MSO_ANCHOR.TOP)
            self.rect(s, 0.8, 4.35, 11.7, 0.02, W)
            self.text(s, 0.8, 4.6, 6.2, 2.4, team, fs, False, W)
            self.text(s, 7.3, 4.6, 5.3, 1.2, sv, 13, False, W)
            self.text(s, 7.3, 6.2, 5.3, 0.8, f"{UNI}\n{m['date']}", 12, False, W)
        elif v == 2:  # light page with geometric accents on the right
            self.rect(s, 10.2, -1.2, 4.4, 4.4, self.pale, MSO_SHAPE.OVAL)
            self.rect(s, 11.3, 4.6, 2.6, 2.6, self.accent, MSO_SHAPE.OVAL)
            self.rect(s, 9.4, 3.2, 1.2, 1.2, self.primary, MSO_SHAPE.OVAL)
            self.text(s, 0.8, 0.7, 8.5, 0.45, kind, 15, True, self.accent)
            self.text(s, 0.8, 1.2, 8.6, 2.5, title, self._title_size(title, 8.6, 2.4, 38, 22), True, self.primary,
                      anchor=MSO_ANCHOR.MIDDLE)
            self.rect(s, 0.85, 3.85, 2.2, 0.08, self.accent)
            self.text(s, 0.8, 4.1, 8.5, 2.0, team, fs)
            self.text(s, 0.8, 6.0, 8.5, 0.9, f"{sv}\n{course}  |  {m['date']}", 12, False, self.muted)
        else:         # top band with the title, two columns of details below
            self.rect(s, 0, 0, SW, 3.4, self.primary)
            self.rect(s, 0, 3.4, SW, 0.1, self.accent)
            self.text(s, 0.8, 0.45, 11.7, 0.45, kind.upper(), 14, True, self.pale)
            self.text(s, 0.8, 0.95, 11.7, 2.2, title, self._title_size(title, 11.7, 2.2, 38, 22), True, W,
                      anchor=MSO_ANCHOR.MIDDLE)
            self.text(s, 0.8, 3.85, 5.8, 0.4, "Team", 15, True, self.primary)
            self.text(s, 0.8, 4.3, 5.8, 2.6, team, fs)
            self.text(s, 7.0, 3.85, 5.6, 0.4, "Course", 15, True, self.primary)
            self.text(s, 7.0, 4.3, 5.6, 2.6, f"{course}\n{sv}\n{UNI}\n{m['date']}", 13, False, self.muted)

    def chrome(self, s, title):
        v = self.chrome_variant
        size = 30
        while size > 18 and len(title) * size * 0.5 / 72 > 11.0:
            size -= 1
        if v == 0:    # vertical bar on the left edge
            self.rect(s, 0, 0, 0.28, SH, self.primary)
            self.rect(s, 0.28, 0, 0.06, SH, self.accent)
            self.text(s, 0.75, 0.32, 11.6, 0.8, title, size, True, self.primary, anchor=MSO_ANCHOR.MIDDLE)
        elif v == 1:  # filled band at the top
            self.rect(s, 0, 0, SW, 1.15, self.primary)
            self.rect(s, 0, 1.15, SW, 0.05, self.accent)
            self.text(s, 0.6, 0.18, 12.0, 0.8, title, size, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
        elif v == 2:  # title with a full-width rule
            self.text(s, 0.6, 0.3, 12.0, 0.8, title, size, True, self.ink, anchor=MSO_ANCHOR.MIDDLE)
            self.rect(s, 0.6, 1.12, 12.1, 0.03, self.accent)
        else:         # square marker before the title
            self.rect(s, 0.6, 0.5, 0.42, 0.42, self.accent)
            self.text(s, 1.2, 0.3, 11.4, 0.8, title, size, True, self.primary, anchor=MSO_ANCHOR.MIDDLE)
        self.text(s, 0.6, 7.05, 9.5, 0.3, self.short, 10, False, self.muted)
        if v in (1, 3):
            self.rect(s, 12.25, 6.98, 0.45, 0.4, self.primary, MSO_SHAPE.OVAL)
            self.text(s, 12.25, 7.0, 0.45, 0.36, str(self.n), 11, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        else:
            self.text(s, 11.7, 7.05, 1.0, 0.3, f"{self.n:02d}", 11, True, self.accent, align=PP_ALIGN.RIGHT)

    def closing_slide(self, d):
        s = self.new(d.get("notes", ""))
        items = d.get("bullets", [])
        v = self.close_variant
        if v == 0:
            self.rect(s, 0, 0, 5.0, SH, self.primary)
            self.text(s, 0.5, 2.3, 4.0, 1.2, "Thank You", 40, True, WHITE)
            self.text(s, 0.5, 3.5, 4.0, 0.8, "Questions are welcome", 18, False, WHITE)
            self.text(s, 5.6, 0.6, 7.0, 0.7, "Key Takeaways", 28, True, self.primary)
            self.rect(s, 5.65, 1.3, 1.2, 0.07, self.accent)
            self.bullets(s, 5.6, 1.6, 7.1, 5.0, items, self.fit_size(items, 20, 380), gap=12)
        elif v == 1:
            self.rect(s, 0, 0, SW, SH, self.primary)
            self.text(s, 0.8, 0.5, 8, 0.7, "In Summary", 28, True, WHITE)
            self.rect(s, 0.85, 1.2, 1.2, 0.07, self.accent)
            self.bullets(s, 0.8, 1.4, 7.4, 5.0, items, self.fit_size(items, 20, 380), color=WHITE, gap=12)
            self.rect(s, 8.8, 2.0, 3.8, 3.8, self.accent, MSO_SHAPE.OVAL)
            self.text(s, 8.8, 3.2, 3.8, 0.8, "Thank You", 32, True, WHITE, PP_ALIGN.CENTER)
            self.text(s, 8.8, 4.0, 3.8, 0.6, "Questions?", 18, False, WHITE, PP_ALIGN.CENTER)
        else:
            self.text(s, 0.8, 0.5, 11.5, 0.7, "What We Delivered", 28, True, self.primary)
            self.rect(s, 0.85, 1.2, 1.2, 0.07, self.accent)
            self.bullets(s, 0.8, 1.5, 11.6, 3.6, items, self.fit_size(items, 20, 420), gap=10)
            self.rect(s, 0, 5.4, SW, 2.1, self.primary)
            self.text(s, 0.8, 5.7, 11.7, 0.9, "Thank You  \u00B7  Questions?", 32, True, WHITE, PP_ALIGN.CENTER)
            self.text(s, 0.8, 6.6, 11.7, 0.5, self.short, 13, False, WHITE, PP_ALIGN.CENTER)


# --------------------------------------------------------------------------
# Viva prep sheet
# --------------------------------------------------------------------------
def first_sentences(text, n=3):
    return " ".join(split_sentences(re.sub(r"\s+", " ", text))[:n])


def build_viva_items_d(rep):
    """Industry Activity Report: questions follow the six chapters of the DIU format."""
    C = {"Tool and Feature": [], "How It Works Internally": [], "Course Concepts": [],
         "Trade-offs and Scale": [], "What We Learned": [], "Team Contribution": []}
    chs = rep.spec["chapters"]

    def sec(num, k=3):
        parts = []
        for b in rep.section(num):
            if b.get("type") == "p":
                parts.append(rep.res(b["text"]))
            elif b.get("type") in ("bullets", "numbered"):
                parts.extend(rep.res(i).rstrip(".") + "." for i in b["items"][:4])
        return first_sentences(" ".join(parts), k + 2)

    def title_of(num):
        for ch in chs:
            for b in ch["blocks"]:
                if b.get("type") == "h2" and b["text"].startswith(num + " "):
                    return b["text"][len(num) + 1:]
        return ""

    C["Tool and Feature"].append(("Which tool and which feature did you study, and why did you choose it?",
                                  rep.chapter_notes(1, 3)))
    if len(chs) > 1:
        C["Tool and Feature"].append(("Describe the feature from the user's point of view.", rep.chapter_notes(2, 3)))
    for n in range(1, 8):
        num = f"3.{n}"
        t = title_of(num)
        if t:
            C["How It Works Internally"].append((f"Explain '{t}'.", sec(num)))
    for f in rep.figures():
        C["How It Works Internally"].append((f"Draw and explain Figure {f['num']} ({f['title']}) on the board.",
                                             "Redraw the diagram from memory, name every element in it, and "
                                             "connect it to the section where it appears."))
    for n in range(1, 6):
        num = f"4.{n}"
        t = title_of(num)
        if t:
            C["Course Concepts"].append((f"How does the feature show {t.lower()}?", sec(num)))
    for n in range(1, 6):
        num = f"5.{n}"
        t = title_of(num)
        if t:
            C["Trade-offs and Scale"].append((f"{t}: what did you find?", sec(num)))
    if len(chs) >= 6:
        C["What We Learned"].append(("What surprised you most, and what would you study next?", rep.chapter_notes(6, 4)))
    C["Team Contribution"].append(("Which part of the investigation did you do personally?",
                                   "Each member answers from the sections they researched and the commands or "
                                   "experiments they ran, and is ready to repeat one experiment live."))
    for x in rep.spec.get("defense", {}).get("viva", []):
        C.setdefault(x.get("category", "Additional Questions"), []).append((x["q"], x["a"]))
    return {k: [(q, a) for q, a in v if a] for k, v in C.items() if any(a for _, a in v)}


def build_viva_items(rep):
    if rep.mode == "D":
        return build_viva_items_d(rep)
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
    _notice_origin()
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
    if custom:
        for d in slides:
            d["_keep_title"] = True
    for d in slides:
        for k in ("image",):
            if k in d and d[k] and not Path(str(d[k])).is_absolute():
                d[k] = str(Path(base) / str(d[k]))
        for im in d.get("images", []):
            if not Path(str(im["path"])).is_absolute():
                im["path"] = str(Path(base) / str(im["path"]))
    logo = a.logo or rep.meta.get("logo") or DEFAULT_LOGO
    unique = rep.mode != "A" and (spec.get("defense") or {}).get("style", "unique") != "diu"
    deck = (UniqueDeck if unique else Deck)(rep, logo)
    deck.render(slides)
    deck.save(a.output)
    n = len(slides)
    print(f"Built {a.output}: {n} slides" + (f", theme {deck.theme_name}" if unique else "") + ("" if 12 <= n <= 15 else "  (WARNING: DIU decks should have 12-15 slides)"))
    if a.viva:
        k = build_viva(rep, a.viva)
        print(f"Built {a.viva}: {k} questions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
