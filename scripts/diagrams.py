#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
diagrams.py  (diu-academic-suite)

Renders report diagrams and data graphs to print-quality PNG from a small JSON
description, so every DIU report can carry real design models instead of
placeholder images. Used automatically by generate_diu_report.py for blocks of
type "diagram"; can also be run on its own.

Kinds
  context      DFD Level 0 / context diagram (one process, external entities, stores)
  dfd          DFD Level 1 (processes, entities, stores, labelled flows)
  module       module / package dependency graph, optionally banded by layer
  component    UML component diagram, optionally banded by layer
  sequence     UML sequence diagram (actors, lifelines, activations, alt/opt/loop)
  activity     activity / workflow diagram (start, actions, decisions, fork/join, swimlanes)
  state        state machine diagram (initial, states, final, guarded transitions)
  gate         validation gate (e.g. PoA validity gate): ordered checks, reject paths, accept
  erd          entity-relationship diagram (PK/FK attributes, crow's-foot cardinality)
  class        UML class diagram (attributes, methods, inheritance, composition, ...)
  usecase      UML use case diagram (actors, system boundary, include/extend)
  research     research foundation diagram (foundations -> evidence -> gaps -> objectives -> system)
  flow         generic flowchart / graph with any node shapes
  chart        data & analytics graph: bar, barh, grouped_bar, stacked_bar, line, pie, donut,
               scatter, histogram (data must be the student's real measurements)

Usage
  python diagrams.py --spec diagram.json --out figure.png
  python diagrams.py --examples DIR          # render one example of every kind
  python diagrams.py --schema                # print the JSON contract per kind

Dependencies: matplotlib. Repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import argparse
import json
import math
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import (Circle, Ellipse, FancyArrowPatch, FancyBboxPatch,  # noqa: E402
                                Polygon, Rectangle)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["svg.fonttype"] = "none"

# --------------------------------------------------------------------------
# Visual language (one palette for every diagram so a report reads as one system)
# --------------------------------------------------------------------------
INK = "#1F2937"
MUTED = "#6B7280"
LINE = "#374151"
ACCENT = "#1A4799"      # DIU blue
ACCENT2 = "#52B548"     # DIU green
FILL = {
    "entity": "#F8DCE0", "process": "#FDEFD3", "store": "#DDEFDD", "node": "#E3ECF8",
    "component": "#E3ECF8", "module": "#EEF2FA", "state": "#E8F1FB", "action": "#E8F1FB",
    "decision": "#FFF4D6", "actor": "#FFFFFF", "database": "#DDEFDD", "note": "#FFFBE6",
    "accept": "#DCF3DC", "reject": "#FBE0E0", "input": "#E3ECF8", "usecase": "#EEF4FF",
    "band": ["#F5F8FD", "#F7FBF4", "#FDF8F1", "#F9F5FC", "#F4FAFA"],
}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
DPI = 220
CW = 0.0081  # inches per character per point of font size (DejaVu Sans average, slightly generous)


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzEEKwjAQQNGrzAWaVATB7oQiuJFC8QBjEpspSSckk0XBw5tNN67/542PF9wMWhfJwFxJHHwBq3jOAxRcV7SeS0HaLtdzS14klUHrhcTXtzIc9fx36ZFqd5jdYX4ouCaaTEmKtoRLxlhU2lubOOx3zhGevDUxumwIA5xUr/ofB5o42w=="
__origin_sha256__ = "c17fca8bc00cdf1c1a6360723c68cd6e2fc8cc5c9f111ff695c6fdaf17dfe587"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e237d6162776169646f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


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


class DiagramError(ValueError):
    pass


def tw(text, fs):
    """Approximate rendered width (in) of the longest line of text."""
    return max((len(s) for s in str(text).split("\n")), default=0) * CW * fs


def wrap(text, max_chars):
    out = []
    for para in str(text).split("\n"):
        out.extend(textwrap.wrap(para, max(4, int(max_chars)), break_long_words=False) or [""])
    return "\n".join(out)


def fit_label(text, fs, max_w, min_w=0.9, pad=0.28):
    """Wrap text to max_w and return (wrapped, w, h) of the containing box."""
    chars = max(6, int((max_w - pad) / (CW * fs)))
    t = wrap(text, chars)
    lines = t.count("\n") + 1
    w = max(min_w, tw(t, fs) + pad)
    h = lines * fs * 1.32 / 72 + 0.2
    return t, w, h


# --------------------------------------------------------------------------
# Canvas: inches, y grows downward
# --------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.fig = plt.figure(figsize=(w, h), dpi=DPI)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(h, 0)
        self.ax.axis("off")
        self.obst = []   # rectangles (x0, y0, x1, y1) already occupied by nodes and labels

    def block(self, x0, y0, x1, y1):
        self.obst.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))

    def _overlap(self, r):
        tot = 0.0
        for o in self.obst:
            w = min(r[2], o[2]) - max(r[0], o[0])
            h = min(r[3], o[3]) - max(r[1], o[1])
            if w > 0 and h > 0:
                tot += w * h
        if r[0] < 0 or r[1] < 0 or r[2] > self.w or r[3] > self.h:
            tot += 1.0
        return tot

    def place_label(self, pts, label, fs, near_start=False):
        """Pick a label position along the polyline that does not cover nodes or other labels."""
        lw = tw(label, fs) + 0.12
        lh = (label.count("\n") + 1) * fs * 1.3 / 72 + 0.06
        segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        order = sorted(range(len(segs)), key=lambda i: -math.dist(*segs[i]))
        if near_start:
            order = list(range(len(segs)))
        best, best_s = None, 1e9
        for i in order:
            a, b = segs[i]
            for f in ((0.3, 0.5, 0.2, 0.7) if near_start else (0.5, 0.35, 0.65, 0.25, 0.75, 0.15, 0.85)):
                cx, cy = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                for nx, ny in ((0, 0), (0, -lh * 0.75), (0, lh * 0.75), (lw * 0.6, 0), (-lw * 0.6, 0)):
                    r = (cx + nx - lw / 2, cy + ny - lh / 2, cx + nx + lw / 2, cy + ny + lh / 2)
                    sc = self._overlap(r) + (abs(nx) + abs(ny)) * 0.01
                    if sc < best_s:
                        best, best_s = (cx + nx, cy + ny), sc
                    if sc < 0.005:
                        return best
        return best

    def save(self, path):
        self.fig.savefig(str(path), dpi=DPI, facecolor="white")
        plt.close(self.fig)

    def text(self, x, y, s, fs=9, color=INK, weight="normal", ha="center", va="center", rot=0,
             style="normal", box=False, z=6):
        kw = {}
        if box:
            kw["bbox"] = dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.95)
        self.ax.text(x, y, s, fontsize=fs, color=color, fontweight=weight, ha=ha, va=va, rotation=rot,
                     fontstyle=style, zorder=z, linespacing=1.25, **kw)

    def line(self, pts, color=LINE, lw=1.1, dash=False, z=2):
        xs, ys = zip(*pts)
        self.ax.add_line(Line2D(xs, ys, color=color, lw=lw, ls=(0, (4, 3)) if dash else "-", zorder=z,
                                solid_capstyle="round", solid_joinstyle="round"))

    def head(self, tip, frm, kind="filled", color=LINE, size=0.11):
        """Arrowhead/marker at tip, pointing away from frm."""
        dx, dy = tip[0] - frm[0], tip[1] - frm[1]
        d = math.hypot(dx, dy) or 1.0
        ux, uy = dx / d, dy / d
        px, py = -uy, ux
        bx, by = tip[0] - ux * size, tip[1] - uy * size
        if kind in ("filled", "open", "hollow"):
            pts = [tip, (bx + px * size * 0.45, by + py * size * 0.45), (bx - px * size * 0.45, by - py * size * 0.45)]
            if kind == "open":
                self.line([pts[1], tip, pts[2]], color=color, lw=1.1, z=4)
            else:
                self.ax.add_patch(Polygon(pts, closed=True, fc=color if kind == "filled" else "white",
                                          ec=color, lw=1.0, zorder=4))
        elif kind in ("diamond", "diamond_filled"):
            s = size * 1.25
            mx, my = tip[0] - ux * s, tip[1] - uy * s
            ex, ey = tip[0] - ux * 2 * s, tip[1] - uy * 2 * s
            pts = [tip, (mx + px * s * 0.5, my + py * s * 0.5), (ex, ey), (mx - px * s * 0.5, my - py * s * 0.5)]
            self.ax.add_patch(Polygon(pts, closed=True, fc=color if kind == "diamond_filled" else "white",
                                      ec=color, lw=1.0, zorder=4))
            return (ex, ey)
        return (bx, by)

    def arrow(self, pts, label=None, head="filled", tail=None, dash=False, color=LINE, fs=7.5,
              label_at=None, lw=1.1):
        pts = [tuple(p) for p in pts]
        if len(pts) < 2:
            return
        if head:
            pts[-1] = pts[-1]
            end = self.head(pts[-1], pts[-2], head, color)
            body = pts[:-1] + [end] if head not in ("open",) else pts
        else:
            body = pts
        if tail:
            start = self.head(pts[0], pts[1], tail, color)
            body = [start] + body[1:]
        self.line(body, color=color, lw=lw, dash=dash)
        if label:
            x, y = label_at or self.place_label(pts, label, fs)
            lw_ = tw(label, fs) + 0.12
            lh_ = (label.count("\n") + 1) * fs * 1.3 / 72 + 0.06
            self.block(x - lw_ / 2, y - lh_ / 2, x + lw_ / 2, y + lh_ / 2)
            self.text(x, y, label, fs=fs, color=INK, box=True, z=7)


def polyline_mid(pts):
    segs = [(pts[i], pts[i + 1], math.dist(pts[i], pts[i + 1])) for i in range(len(pts) - 1)]
    a, b, _ = max(segs, key=lambda s: s[2])
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


# --------------------------------------------------------------------------
# Node shapes
# --------------------------------------------------------------------------
class Node:
    def __init__(self, nid, label, shape="rect", fs=8.5, max_w=1.9, fill=None, **extra):
        self.id, self.label, self.shape, self.fs = nid, str(label), shape, fs
        self.extra = extra
        self.fill = fill
        self.x = self.y = 0.0
        if shape == "start":
            self.text, self.w, self.h = "", 0.24, 0.24
        elif shape == "end":
            self.text, self.w, self.h = "", 0.28, 0.28
        elif shape == "bar":
            self.text, self.w, self.h = "", max(1.4, float(extra.get("width", 1.6))), 0.08
        else:
            t, w, h = fit_label(label, fs, max_w, min_w=1.0 if shape not in ("circle",) else 0.9)
            if shape == "diamond":
                t, w, h = fit_label(label, fs, max_w * 0.8, min_w=0.9, pad=0.16)
                w, h = w * 1.55, max(h * 1.55, 0.62)
            elif shape in ("ellipse", "usecase"):
                w, h = w * 1.22, h * 1.25
            elif shape == "circle":
                d = max(w, h) * 1.12
                w = h = max(d, 1.05)
            elif shape == "store":
                w = w + 0.4
            elif shape == "component":
                w = w + 0.35
                h = max(h, 0.6)
            elif shape == "database":
                h = h + 0.3
            elif shape == "actor":
                w, h = max(w, 0.8), 0.95 + h - 0.2
            elif shape == "terminal":
                w = w + 0.2
            self.text, self.w, self.h = t, w, max(h, 0.42)
        if "w" in extra:
            self.w = float(extra["w"])

    # point on the boundary from the centre toward (tx, ty)
    def clip(self, tx, ty):
        dx, dy = tx - self.x, ty - self.y
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            return (self.x, self.y)
        hw, hh = self.w / 2, self.h / 2
        if self.shape in ("ellipse", "usecase", "circle", "start", "end"):
            t = 1 / math.sqrt((dx / hw) ** 2 + (dy / hh) ** 2)
        elif self.shape == "diamond":
            t = 1 / (abs(dx) / hw + abs(dy) / hh)
        else:
            t = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
        return (self.x + dx * t, self.y + dy * t)

    def draw(self, cv):
        x, y, w, h = self.x, self.y, self.w, self.h
        cv.block(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        ax = cv.ax
        s = self.shape
        fill = self.fill or FILL.get({"rect": "node", "round": "action", "ellipse": "process",
                                      "circle": "process", "terminal": "accept"}.get(s, s), FILL["node"])
        x0, y0 = x - w / 2, y - h / 2
        if s == "start":
            ax.add_patch(Circle((x, y), w / 2, fc=INK, ec=INK, zorder=3))
            return
        if s == "end":
            ax.add_patch(Circle((x, y), w / 2, fc="white", ec=INK, lw=1.3, zorder=3))
            ax.add_patch(Circle((x, y), w / 2 - 0.06, fc=INK, ec=INK, zorder=3))
            return
        if s == "bar":
            ax.add_patch(Rectangle((x0, y0), w, h, fc=INK, ec=INK, zorder=3))
            return
        if s in ("rect", "entity", "module", "input"):
            ax.add_patch(Rectangle((x0, y0), w, h, fc=fill, ec=LINE, lw=1.0, zorder=3))
            if s == "module":
                ax.add_patch(Rectangle((x0, y0 - 0.1), min(0.6, w * 0.35), 0.1, fc=fill, ec=LINE, lw=1.0, zorder=3))
        elif s in ("round", "state", "action", "terminal", "note"):
            r = min(0.12 if s != "terminal" else h / 2, h / 2)
            ax.add_patch(FancyBboxPatch((x0 + r, y0 + r), w - 2 * r, h - 2 * r,
                                        boxstyle=f"round,pad={r}", fc=fill, ec=LINE, lw=1.0, zorder=3))
        elif s in ("ellipse", "usecase"):
            ax.add_patch(Ellipse((x, y), w, h, fc=fill, ec=LINE, lw=1.0, zorder=3))
        elif s == "circle":
            ax.add_patch(Circle((x, y), w / 2, fc=fill, ec=LINE, lw=1.0, zorder=3))
        elif s == "diamond":
            ax.add_patch(Polygon([(x, y0), (x + w / 2, y), (x, y0 + h), (x0, y)], closed=True,
                                 fc=fill, ec=LINE, lw=1.0, zorder=3))
        elif s == "store":
            ax.add_patch(Rectangle((x0, y0), w, h, fc=fill, ec="none", zorder=3))
            cv.line([(x0 + w, y0), (x0, y0), (x0, y0 + h), (x0 + w, y0 + h)], lw=1.1, z=4)
            cv.line([(x0 + 0.38, y0), (x0 + 0.38, y0 + h)], lw=1.0, z=4)
            tag = self.extra.get("tag", "D")
            cv.text(x0 + 0.19, y, tag, fs=self.fs, weight="bold")
            cv.text(x + 0.19, y, self.text, fs=self.fs)
            return
        elif s == "component":
            ax.add_patch(Rectangle((x0, y0), w, h, fc=fill, ec=LINE, lw=1.0, zorder=3))
            ix, iy = x0 + w - 0.3, y0 + 0.08
            ax.add_patch(Rectangle((ix, iy), 0.2, 0.24, fc="white", ec=LINE, lw=0.8, zorder=4))
            for k in (0.04, 0.13):
                ax.add_patch(Rectangle((ix - 0.05, iy + k), 0.1, 0.06, fc="white", ec=LINE, lw=0.8, zorder=5))
            cv.text(x - 0.12, y + 0.04, self.text, fs=self.fs)
            st = self.extra.get("stereotype")
            if st:
                cv.text(x - 0.12, y0 + 0.1, f"«{st}»", fs=self.fs - 1.5, color=MUTED)
            return
        elif s == "database":
            e = 0.12
            ax.add_patch(Rectangle((x0, y0 + e), w, h - 2 * e, fc=fill, ec="none", zorder=3))
            ax.add_patch(Ellipse((x, y0 + h - e), w, 2 * e, fc=fill, ec=LINE, lw=1.0, zorder=3))
            ax.add_patch(Rectangle((x0, y0 + e), w, h - 2 * e, fc=fill, ec="none", zorder=3.1))
            cv.line([(x0, y0 + e), (x0, y0 + h - e)], lw=1.0, z=3.2)
            cv.line([(x0 + w, y0 + e), (x0 + w, y0 + h - e)], lw=1.0, z=3.2)
            ax.add_patch(Ellipse((x, y0 + e), w, 2 * e, fc=fill, ec=LINE, lw=1.0, zorder=3.3))
            cv.text(x, y + 0.06, self.text, fs=self.fs)
            return
        elif s == "actor":
            hy = y0 + 0.13
            ax.add_patch(Circle((x, hy), 0.11, fc="white", ec=INK, lw=1.1, zorder=4))
            cv.line([(x, hy + 0.11), (x, hy + 0.42)], color=INK, z=4)
            cv.line([(x - 0.2, hy + 0.22), (x + 0.2, hy + 0.22)], color=INK, z=4)
            cv.line([(x - 0.17, hy + 0.66), (x, hy + 0.42), (x + 0.17, hy + 0.66)], color=INK, z=4)
            cv.text(x, hy + 0.72, self.text, fs=self.fs, va="top")
            return
        cv.text(x, y, self.text, fs=self.fs)


# --------------------------------------------------------------------------
# Layered (Sugiyama-style) layout, computed in abstract (cross, rank) axes
# --------------------------------------------------------------------------
def layered_layout(nodes, edges, direction="TB", rank_sep=0.55, node_sep=0.38, forced=None, lanes=None,
                   lane_of=None, pair_gap=None, back_dummies=True):
    """nodes: {id: Node}; edges: [(u, v)]. Assigns node.x/node.y. Returns routing info.
    back_dummies=False: back edges get no dummy slots (orthogonal routing sends them round the outside)."""
    ids = list(nodes)
    forced = forced or {}
    out = {i: [] for i in ids}
    for u, v in edges:
        if u != v:
            out[u].append(v)
    # 1. cycle removal by DFS in declaration order
    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for v in out[u]:
            if state.get(v) == 1:
                back.add((u, v))
            elif v not in state:
                dfs(v)
        state[u] = 2
    sys.setrecursionlimit(10000)
    for i in ids:
        if i not in state:
            dfs(i)
    fwd = [(u, v) for u, v in edges if u != v and (u, v) not in back]
    # 2. ranks: longest path, respecting forced ranks
    rank = {i: forced.get(i, 0) for i in ids}
    for _ in range(len(ids) + 2):
        changed = False
        for u, v in fwd:
            if v in forced and u in forced:
                continue
            if rank[v] < rank[u] + 1 and v not in forced:
                rank[v] = rank[u] + 1
                changed = True
        if not changed:
            break
    # pull sources down next to their first successor (avoid long edges from rank 0)
    for i in ids:
        if i in forced:
            continue
        succ = [rank[v] for u, v in fwd if u == i]
        pred = [u for u, v in fwd if v == i]
        if succ and not pred:
            rank[i] = max(rank[i], min(succ) - 1)
    # 3. dummy nodes for long edges; back edges are laid out reversed so they get their own slots
    dummies, chains, owner = {}, {}, {}
    todo = [(u, v, (u, v), False) for u, v in fwd] + ([(v, u, (u, v), True) for u, v in back] if back_dummies else [])
    for (u, v, key, rev) in todo:
        span = rank[v] - rank[u]
        chain = [u]
        for k in range(1, max(span, 0)):
            did = f"__d{len(dummies)}"
            dummies[did] = rank[u] + k
            owner[did] = (u, v, k / span)
            chain.append(did)
        chain.append(v)
        chains[key] = list(reversed(chain)) if rev else chain
    allr = dict(rank)
    allr.update(dummies)
    nr = max(allr.values()) + 1 if allr else 1
    layers = [[] for _ in range(nr)]
    for i in ids + list(dummies):
        layers[allr[i]].append(i)
    adj_up, adj_dn = {i: [] for i in allr}, {i: [] for i in allr}
    for chain in chains.values():
        for a, b in zip(chain, chain[1:]):
            if allr[b] < allr[a]:
                a, b = b, a
            if allr[b] > allr[a]:
                adj_dn[a].append(b)
                adj_up[b].append(a)
    # 4. ordering by barycentre sweeps
    pos = {}
    for layer in layers:
        for k, i in enumerate(layer):
            pos[i] = k
    for sweep in range(8):
        rng = range(1, nr) if sweep % 2 == 0 else range(nr - 2, -1, -1)
        for r in rng:
            nb = adj_up if sweep % 2 == 0 else adj_dn

            def key(i):
                ns = nb[i]
                return (sum(pos[n] for n in ns) / len(ns)) if ns else pos[i]
            layers[r].sort(key=key)
            for k, i in enumerate(layers[r]):
                pos[i] = k
    if lanes and lane_of:
        base_lane = lane_of

        def lane_of(i):  # noqa: F811
            if i in owner:
                u, v, f = owner[i]
                return base_lane(u) if f <= 0.5 else base_lane(v)
            return base_lane(i)
        li = {l: k for k, l in enumerate(lanes)}
        for r in range(nr):
            layers[r].sort(key=lambda i: (li.get(lane_of(i), 0), pos[i]))
            for k, i in enumerate(layers[r]):
                pos[i] = k

    horiz = direction == "LR"
    pair_gap = pair_gap or {}

    def gap(a, b):
        return pair_gap.get(frozenset((a, b)), 0.0)

    def cross_size(i):
        if i in nodes:
            return nodes[i].h if horiz else nodes[i].w
        return 0.12

    def along_size(i):
        if i in nodes:
            return nodes[i].w if horiz else nodes[i].h
        return 0.1
    # 5. cross coordinates
    c = {}
    if lanes and lane_of:
        lane_w = {l: 0.0 for l in lanes}
        for r in range(nr):
            per = {}
            for i in layers[r]:
                per.setdefault(lane_of(i), []).append(i)
            for l, its in per.items():
                lane_w[l] = max(lane_w.get(l, 0), sum(cross_size(i) for i in its) + node_sep * (len(its) + 1))
        lane_x, acc = {}, 0.0
        for l in lanes:
            lane_w[l] = max(lane_w[l], 1.5)
            lane_x[l] = (acc, acc + lane_w[l])
            acc += lane_w[l]
        for r in range(nr):
            per = {}
            for i in layers[r]:
                per.setdefault(lane_of(i), []).append(i)
            for l, its in per.items():
                a, b = lane_x[l]
                tot = sum(cross_size(i) for i in its) + node_sep * (len(its) - 1)
                x = (a + b) / 2 - tot / 2
                for i in its:
                    c[i] = x + cross_size(i) / 2
                    x += cross_size(i) + node_sep
    else:
        lane_x = None
        for r in range(nr):
            x = 0.0
            prev = None
            for i in layers[r]:
                x += gap(prev, i) if prev else 0
                c[i] = x + cross_size(i) / 2
                x += cross_size(i) + node_sep
                prev = i
        for it in range(12):
            order = range(nr) if it % 2 == 0 else range(nr - 1, -1, -1)
            for r in order:
                L = layers[r]
                want = {}
                for i in L:
                    ns = adj_up[i] + adj_dn[i]
                    want[i] = sum(c[n] for n in ns) / len(ns) if ns else c[i]
                for i in L:
                    c[i] = want[i]
                for k in range(1, len(L)):  # left-to-right push
                    a, b = L[k - 1], L[k]
                    mn = c[a] + (cross_size(a) + cross_size(b)) / 2 + node_sep + gap(a, b)
                    if c[b] < mn:
                        c[b] = mn
                for k in range(len(L) - 2, -1, -1):  # right-to-left settle toward wanted
                    a, b = L[k], L[k + 1]
                    mx = c[b] - (cross_size(a) + cross_size(b)) / 2 - node_sep - gap(a, b)
                    if c[a] > mx:
                        c[a] = mx
        mn = min(c[i] - cross_size(i) / 2 for i in c)
        for i in c:
            c[i] -= mn
    # 6. rank coordinates
    rpos, acc = [], 0.0
    for r in range(nr):
        th = max([along_size(i) for i in layers[r]] + [0.1])
        rpos.append(acc + th / 2)
        acc += th + rank_sep
    a = {i: rpos[allr[i]] for i in allr}
    for i, n in nodes.items():
        if horiz:
            n.x, n.y = a[i], c[i]
        else:
            n.x, n.y = c[i], a[i]
    pt = {i: ((a[i], c[i]) if horiz else (c[i], a[i])) for i in allr}
    thick = [max([along_size(i) for i in layers[r]] + [0.1]) for r in range(nr)]
    return dict(chains=chains, back=back, pt=pt, rank=allr, rpos=rpos, thick=thick, nr=nr, horiz=horiz,
                lane_x=lane_x, layers=layers, cross_size=cross_size)


def route_edges(cv, nodes, edges, L, style="ortho", ox=0.0, oy=0.0, labels=None, kinds=None, fs=7.5):
    """Draw edges after the layout has been shifted by (ox, oy)."""
    horiz, rank = L["horiz"], L["rank"]
    labels = labels or {}
    kinds = kinds or {}
    pairs = {}
    for e in edges:
        pairs.setdefault(frozenset(e[:2]), []).append(e)
    shift = ox if horiz else oy

    def P(i):
        if i in nodes:
            return (nodes[i].x, nodes[i].y)
        x, y = L["pt"][i]
        return (x + ox, y + oy)

    def gap_mid(r):  # middle of the gap between rank r and rank r + 1 (along axis)
        lo = L["rpos"][r] + L["thick"][r] / 2
        hi = L["rpos"][r + 1] - L["thick"][r + 1] / 2
        return (lo + hi) / 2 + shift

    def along(p):
        return p[0] if horiz else p[1]

    def cross(p):
        return p[1] if horiz else p[0]

    def mk(c, a_):
        return (a_, c) if horiz else (c, a_)

    def half_along(n):
        return n.w / 2 if horiz else n.h / 2

    def half_cross(n):
        return n.h / 2 if horiz else n.w / 2

    for idx, e in enumerate(edges):
        u, v = e[0], e[1]
        k = kinds.get(idx, {})
        lab = labels.get(idx)
        head, tail, dash = k.get("head", "filled"), k.get("tail"), k.get("dash", False)
        nu, nv = nodes[u], nodes[v]
        if u == v:  # self loop on the far cross side
            x, y = nu.x + nu.w / 2, nu.y
            pts = [(x, y - 0.08), (x + 0.35, y - 0.08), (x + 0.35, y + 0.12), (x, y + 0.12)]
            cv.arrow(pts, lab, head=head, dash=dash, fs=fs)
            continue
        grp = pairs[frozenset((u, v))]
        off = 0.0
        if len(grp) > 1:
            off = (grp.index(e) - (len(grp) - 1) / 2) * 0.18
            if (u, v) != tuple(sorted((u, v))):
                off = -off if len(grp) == 2 else off
        chain = L["chains"].get((u, v), [u, v])
        ru, rv = rank[u], rank[v]
        if ru == rv:
            # same rank: straight when neighbours, otherwise detour below the rank
            layer = L["layers"][ru]
            iu, iv = layer.index(u), layer.index(v)
            between = [i for i in layer[min(iu, iv) + 1:max(iu, iv)] if i in nodes]
            if not between:
                p0 = nu.clip(nv.x, nv.y)
                p1 = nv.clip(nu.x, nu.y)
                cv.arrow([p0, p1], lab, head=head, tail=tail, dash=dash, fs=fs)
            else:
                # bow over the nodes in between instead of running through them
                p0 = mk(cross(P(u)), along(P(u)) - half_along(nu))
                p1 = mk(cross(P(v)), along(P(v)) - half_along(nv))
                sgn_c = 1 if cross(p1) > cross(p0) else -1
                rad = (-0.18 if not horiz else 0.18) * sgn_c
                cv.ax.add_patch(FancyArrowPatch(p0, p1, connectionstyle=f"arc3,rad={rad}",
                                                arrowstyle="-|>" if head else "-", mutation_scale=11,
                                                lw=1.1, color=LINE, ls=(0, (4, 3)) if dash else "-", zorder=2))
                if lab:
                    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                    d = math.dist(p0, p1)
                    lp = mk(cross((mx, my)), along((mx, my)) - abs(rad) * d - 0.02)
                    cv.text(lp[0], lp[1], lab, fs=fs, box=True, z=7)
            continue
        down = rv > ru
        sgn = 1 if down else -1
        if style == "straight":
            pts = [P(i) for i in chain]
            if off:
                dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
                d = math.hypot(dx, dy) or 1
                pts = [(x - dy / d * off, y + dx / d * off) for x, y in pts]
            if len(pts) == 2 and off:
                pts = [_clip_shift(nu, pts[0], pts[1]), _clip_shift(nv, pts[1], pts[0])]
            else:
                pts[0] = nu.clip(*pts[1])
                pts[-1] = nv.clip(*pts[-2])
            cv.arrow(pts, lab, head=head, tail=tail, dash=dash, fs=fs)
            continue
        if (u, v) in L["back"] and not L.get("back_dummies", True):
            # back edge: leave on the far cross side, run outside every node, re-enter the target's side
            bi = sorted(L["back"]).index((u, v))
            lane = L["loop_base"] + bi * 0.2
            a0, a1 = along(P(u)) + off, along(P(v)) + off
            start = mk(cross(P(u)) + half_cross(nu), a0)
            end = mk(cross(P(v)) + half_cross(nv), a1)
            pts = [start, mk(lane, a0), mk(lane, a1), end]
            cv.arrow(pts, lab, head=head, tail=tail, dash=dash, fs=fs,
                     label_at=cv.place_label(pts, lab, fs, near_start=True) if lab else None)
            continue
        # orthogonal routing through the chain
        nxt = P(chain[1])
        fan = sum(1 for x in edges if x[0] == u) >= 2
        if nu.shape == "diamond" and abs(cross(nxt) - cross(P(u))) > (0.05 if fan else half_cross(nu)):
            side = 1 if cross(nxt) > cross(P(u)) else -1
            start = mk(cross(P(u)) + side * half_cross(nu), along(P(u)))
            pts = [start, mk(cross(nxt), along(start))]
        else:
            pts = [mk(cross(P(u)) + off, along(P(u)) + sgn * half_along(nu))]
        for a_, b_ in zip(chain, chain[1:]):
            pa, pb = pts[-1], P(b_)
            m = gap_mid(min(rank[a_], rank[b_]))
            if b_ == v:
                tgt = mk(cross(pb) + off, along(pb) - sgn * half_along(nv))
            else:
                tgt = pb
            if abs(cross(pa) - cross(tgt)) > 1e-6:
                pts += [mk(cross(pa), m), mk(cross(tgt), m)]
            pts.append(tgt)
        pts = _dedupe(pts)
        cv.arrow(pts, lab, head=head, tail=tail, dash=dash, fs=fs,
                 label_at=cv.place_label(pts, lab, fs, near_start=True) if (lab and nu.shape == "diamond") else None)


def _clip_shift(n, p_self, p_other):
    """Boundary point of n on the line p_self -> p_other (a line parallel-offset from the centre)."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        x = p_self[0] + (p_other[0] - p_self[0]) * mid
        y = p_self[1] + (p_other[1] - p_self[1]) * mid
        bx, by = n.clip(x, y)
        inside = math.dist((n.x, n.y), (x, y)) < math.dist((n.x, n.y), (bx, by))
        lo, hi = (mid, hi) if inside else (lo, mid)
    return (p_self[0] + (p_other[0] - p_self[0]) * hi, p_self[1] + (p_other[1] - p_self[1]) * hi)


def _clip_off(n, toward, off):
    p = n.clip(*toward)
    return p


def _dedupe(pts):
    out = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, out[-1]) > 1e-6:
            out.append(p)
    # drop collinear middle points
    res = [out[0]]
    for i in range(1, len(out) - 1):
        a, b, c = res[-1], out[i], out[i + 1]
        if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 1e-9:
            res.append(b)
    res.append(out[-1])
    return res


# --------------------------------------------------------------------------
# Graph-family renderer (dfd, module, component, activity, state, flow, research-like)
# --------------------------------------------------------------------------
SHAPE_DEFAULT = {"dfd": "circle", "module": "module", "component": "component", "activity": "round",
                 "state": "state", "flow": "rect"}
KIND_SHAPES = {
    "dfd": {"process": "circle", "entity": "entity", "store": "store"},
    "activity": {"start": "start", "end": "end", "action": "round", "decision": "diamond", "merge": "diamond",
                 "fork": "bar", "join": "bar", "note": "note"},
    "state": {"initial": "start", "final": "end", "state": "state", "choice": "diamond"},
    "component": {"component": "component", "database": "database", "interface": "ellipse", "actor": "actor",
                  "external": "rect"},
    "module": {"module": "module", "database": "database", "external": "rect"},
}


def _mk_nodes(spec, kind, max_w=1.9, fs=8.5):
    nodes = {}
    for n in spec.get("nodes", []):
        if "id" not in n:
            raise DiagramError(f"{kind}: every node needs an id")
        t = n.get("type") or n.get("shape")
        shape = KIND_SHAPES.get(kind, {}).get(t, t) or SHAPE_DEFAULT.get(kind, "rect")
        extra = {k: v for k, v in n.items() if k in ("tag", "stereotype", "width", "w")}
        if shape == "store" and "tag" not in extra:
            extra["tag"] = n.get("tag", "D")
        nodes[n["id"]] = Node(n["id"], n.get("label", n["id"]), shape, fs=n.get("fs", fs), max_w=n.get("max_w", max_w),
                              fill=n.get("color"), **extra)
    return nodes


def _edges(spec, nodes, kind):
    edges, labels, kinds = [], {}, {}
    for e in spec.get("edges", []):
        u, v = e.get("from"), e.get("to")
        if u not in nodes or v not in nodes:
            raise DiagramError(f"{kind}: edge {u} -> {v} names a node that does not exist")
        idx = len(edges)
        edges.append((u, v))
        lab = e.get("label")
        if kind == "state" and (e.get("event") or e.get("guard") or e.get("action")):
            lab = (e.get("event", "") + (f" [{e['guard']}]" if e.get("guard") else "")
                   + (f" / {e['action']}" if e.get("action") else "")).strip()
        if lab:
            labels[idx] = wrap(lab, 26)
        st = e.get("style", "")
        kinds[idx] = {"dash": st in ("dashed", "dependency", "async", "uses") or e.get("dashed", False),
                      "head": None if st == "line" else ("open" if st in ("dependency", "uses", "async") else "filled")}
    return edges, labels, kinds


MAX_W = 6.6   # widest natural diagram (in) before compaction; the report prints up to 5.7 in wide


def render_graph(spec, kind, out):
    direction = spec.get("direction", "auto")
    fs = float(spec.get("font_size", 8.5))
    layers = spec.get("layers")
    lanes = spec.get("lanes")
    lane_map = {n.get("id"): n.get("lane") for n in spec.get("nodes", [])}
    if lanes:
        for i, l in lane_map.items():
            if l not in lanes:
                raise DiagramError(f"{kind}: node '{i}' needs a lane from {lanes}")
    if layers:
        for n in spec.get("nodes", []):
            if n.get("layer") not in layers:
                raise DiagramError(f"{kind}: node '{n.get('id')}' needs a layer from {layers}")
    style = spec.get("edge_style") or ("straight" if kind in ("dfd", "state") else "ortho")
    band_w = 0.0
    if layers:
        band_w = max(tw(wrap(l, 12), 8) for l in layers) + 0.25

    def lane_of(i):
        return lane_map.get(i) or lanes[0]

    # progressively tighter settings until the natural width fits a printed page
    presets = [(1.9, 0.42, 1.0), (1.6, 0.32, 0.9), (1.35, 0.25, 0.82), (1.15, 0.2, 0.75)]
    best = None
    for max_w, node_sep, rs_mul in presets:
        nodes = _mk_nodes(spec, kind, max_w=max_w, fs=fs)
        if not nodes:
            raise DiagramError(f"{kind}: no nodes")
        edges, labels, kinds = _edges(spec, nodes, kind)
        forced = {n["id"]: layers.index(n["layer"]) for n in spec["nodes"]} if layers else {}
        rank_sep = float(spec.get("rank_sep", (0.75 if labels else 0.5) if style == "ortho" else (0.85 if labels else 0.55)))
        rank_sep *= rs_mul

        def attempt(d):
            L = layered_layout(nodes, edges, d, rank_sep=rank_sep, node_sep=float(spec.get("node_sep", node_sep)),
                               back_dummies=(style != "ortho"),
                               forced=forced, lanes=lanes if d == "TB" else None,
                               lane_of=lane_of if lanes and d == "TB" else None,
                               pair_gap={frozenset(edges[i]): tw(l, 7.5) + 0.15 for i, l in labels.items()}
                               if d == "TB" else {frozenset(edges[i]): (l.count("\n") + 1) * 0.13 + 0.1
                                                  for i, l in labels.items()})
            xs = [n.x - n.w / 2 for n in nodes.values()] + [n.x + n.w / 2 for n in nodes.values()]
            ys = [n.y - n.h / 2 for n in nodes.values()] + [n.y + n.h / 2 for n in nodes.values()]
            if L["lane_x"]:
                xs += [0.0, max(b_ for a_, b_ in L["lane_x"].values())]
            for px, py in L["pt"].values():
                xs.append(px)
                ys.append(py)
            loops = 0.25 + 0.2 * len(L["back"]) if (L["back"] and style == "ortho") else 0.0
            if d == "TB":
                xs.append(max(xs) + loops)
            else:
                ys.append(max(ys) + loops)
            return L, max(xs) - min(xs), max(ys) - min(ys)
        d = direction
        if d == "auto":
            if lanes or layers:
                d = "TB"
            else:
                tb, lr = attempt("TB"), attempt("LR")
                s_tb = min(6.3 / (tb[1] + 0.8), 8.4 / (tb[2] + 0.8))
                s_lr = min(6.3 / (lr[1] + 0.8), 8.4 / (lr[2] + 0.8))
                d = "LR" if s_lr > s_tb * 1.08 else "TB"
        L, w, h = attempt(d)
        best = (nodes, edges, labels, kinds, L, w, h, d)
        if w + band_w + 0.8 <= MAX_W:
            break
    nodes, edges, labels, kinds, L, w, h, direction = best
    title = spec.get("caption_in_image")
    tpad = 0.3 if title else 0.0
    left = 0.3 + (band_w + 0.1 if layers and direction == "TB" else 0)
    top = 0.3 + tpad + (0.42 if lanes else 0) + (0.42 if layers and direction == "LR" else 0)
    W = w + left + 0.4
    H = h + top + 0.4
    minx = min(n.x - n.w / 2 for n in nodes.values())
    miny = min(n.y - n.h / 2 for n in nodes.values())
    if L["lane_x"]:
        minx = min(minx, 0.0)
    if L["pt"]:
        minx = min([minx] + [px for px, py in L["pt"].values()])
        miny = min([miny] + [py for px, py in L["pt"].values()])
    ox, oy = left - minx, top - miny
    for n in nodes.values():
        n.x += ox
        n.y += oy
    L["back_dummies"] = style != "ortho"
    if direction == "TB":
        L["loop_base"] = max(n.x + n.w / 2 for n in nodes.values()) + 0.25
    else:
        L["loop_base"] = max(n.y + n.h / 2 for n in nodes.values()) + 0.25
    cv = Canvas(W, H)
    if title:
        cv.text(W / 2, 0.22, title, fs=10, weight="bold", color=ACCENT)
    if lanes and L["lane_x"]:
        for k, l in enumerate(lanes):
            a_, b_ = L["lane_x"][l]
            y0 = top - 0.42
            cv.ax.add_patch(Rectangle((a_ + ox, y0), b_ - a_, H - y0 - 0.12, fc=FILL["band"][k % 5], ec="#C7CED9",
                                      lw=0.8, zorder=0))
            cv.ax.add_patch(Rectangle((a_ + ox, y0), b_ - a_, 0.34, fc=ACCENT, ec="#C7CED9", lw=0.8, zorder=0.5))
            cv.text(a_ + ox + (b_ - a_) / 2, y0 + 0.17, l, fs=8.5, weight="bold", color="white")
    if layers:
        for k, lay in enumerate(layers):
            mid, th = L["rpos"][k], L["thick"][k]
            if direction == "TB":
                y0 = mid - th / 2 - 0.16 + oy
                hh = th + 0.32
                cv.ax.add_patch(Rectangle((0.12, y0), W - 0.24, hh, fc=FILL["band"][k % 5], ec="#C7CED9",
                                          lw=0.8, zorder=0))
                cv.ax.add_patch(Rectangle((0.12, y0), band_w, hh, fc=ACCENT, ec="none", zorder=0.5))
                cv.text(0.12 + band_w / 2, y0 + hh / 2, wrap(lay, 12), fs=8, color="white", weight="bold")
            else:
                x0 = mid - th / 2 - 0.16 + ox
                cv.ax.add_patch(Rectangle((x0, 0.12), th + 0.32, H - 0.24, fc=FILL["band"][k % 5], ec="#C7CED9",
                                          lw=0.8, zorder=0))
                cv.ax.add_patch(Rectangle((x0, 0.12), th + 0.32, 0.36, fc=ACCENT, ec="none", zorder=0.5))
                cv.text(x0 + (th + 0.32) / 2, 0.3, wrap(lay, max(6, int((th + 0.2) / (CW * 8)))), fs=8,
                        color="white", weight="bold")
    for n in nodes.values():
        n.draw(cv)
    route_edges(cv, nodes, edges, L, style=style, ox=ox, oy=oy, labels=labels, kinds=kinds)
    cv.save(out)


# --------------------------------------------------------------------------
# Context diagram (DFD Level 0)
# --------------------------------------------------------------------------
def render_context(spec, out):
    proc = Node("P", spec.get("process", "System"), "circle", fs=10.5, max_w=1.6)
    ents = spec.get("entities", [])
    stores = spec.get("stores", [])
    if not ents:
        raise DiagramError("context: list at least one external entity")
    nodes = {"P": proc}
    W = 6.6
    proc.x, proc.y = W / 2, 0.0
    sides = {"left": [], "right": [], "top": [], "bottom": []}
    auto = ["left", "right", "left", "right", "top", "bottom", "left", "right"]
    for k, e in enumerate(ents):
        sides[e.get("side") or auto[k % len(auto)]].append(e)
    for side, lst in sides.items():
        m = len(lst)
        for k, e in enumerate(lst):
            n = Node(e["id"], e.get("label", e["id"]), "entity", fs=9.5, max_w=1.5)
            n.w, n.h = max(n.w, 1.45), max(n.h, 0.62)
            if side in ("left", "right"):
                n.x = 0.3 + n.w / 2 if side == "left" else W - 0.3 - n.w / 2
                n.y = (k - (m - 1) / 2) * 1.55
            else:
                n.y = -1.9 if side == "top" else 1.9
                n.x = proc.x + (k - (m - 1) / 2) * 2.0
            nodes[e["id"]] = n
    for k, s_ in enumerate(stores):
        n = Node(s_["id"], s_.get("label", s_["id"]), "store", fs=9, max_w=2.2, tag=s_.get("tag", f"D{k + 1}"))
        n.w = max(n.w, 2.1)
        n.y = 2.0 + (0.9 if sides["bottom"] else 0)
        n.x = proc.x + (k - (len(stores) - 1) / 2) * 2.5
        nodes[s_["id"]] = n
    miny = min(n.y - n.h / 2 for n in nodes.values()) - 0.35
    maxy = max(n.y + n.h / 2 for n in nodes.values()) + 0.35
    for n in nodes.values():
        n.y -= miny
    cv = Canvas(W, maxy - miny)
    for n in nodes.values():
        n.draw(cv)
    flows = spec.get("flows", [])
    pairs = {}
    for f in flows:
        if f.get("from") not in nodes or f.get("to") not in nodes:
            raise DiagramError(f"context: flow {f.get('from')} -> {f.get('to')} names an unknown element")
        pairs.setdefault(tuple(sorted((f["from"], f["to"]))), []).append(f)
    for key, grp in pairs.items():
        a, b = nodes[key[0]], nodes[key[1]]
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy) or 1
        px, py = -dy / d, dx / d            # one perpendicular for the whole pair
        for j, f in enumerate(grp):
            off = (j - (len(grp) - 1) / 2) * 0.24
            src, dst = nodes[f["from"]], nodes[f["to"]]
            s0 = (src.x + px * off, src.y + py * off)
            d0 = (dst.x + px * off, dst.y + py * off)
            p0 = _clip_shift(src, s0, d0)
            p1 = _clip_shift(dst, d0, s0)
            lab = wrap(f.get("label", ""), 22)
            side = 1 if off >= 0 else -1
            if off == 0:
                side = 1 if py <= 0 else -1
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            lh = (lab.count("\n") + 1) * 0.12 + 0.08
            lw = tw(lab, 7.8)
            # push the label clear of the line, on this arrow's own side
            sx, sy = px * side, py * side
            dist = 0.06 + abs(sx) * lw / 2 + abs(sy) * lh / 2
            cv.arrow([p0, p1], lab, fs=7.8, label_at=(mx + sx * dist, my + sy * dist))
    cv.save(out)


# --------------------------------------------------------------------------
# Sequence diagram
# --------------------------------------------------------------------------
def render_sequence(spec, out):
    parts = spec.get("participants", [])
    msgs = spec.get("messages", [])
    if len(parts) < 2 or not msgs:
        raise DiagramError("sequence: needs at least two participants and one message")
    idx = {p["id"]: k for k, p in enumerate(parts)}
    for m in msgs:
        if m.get("from") not in idx or m.get("to") not in idx:
            raise DiagramError(f"sequence: message '{m.get('text', '')}' names an unknown participant")
    fs = 8.0
    # column gaps sized to the widest message label between neighbours
    gaps = [1.45] * (len(parts) - 1)
    for m in msgs:
        a, b = sorted((idx[m["from"]], idx[m["to"]]))
        need = tw(m.get("text", ""), fs) + 0.35
        if b > a:
            per = need / (b - a)
            for k in range(a, b):
                gaps[k] = max(gaps[k], min(per, 3.2))
    heads = []
    for p in parts:
        shape = {"actor": "actor", "database": "database"}.get(p.get("kind"), "rect")
        heads.append(Node(p["id"], p.get("label", p["id"]), shape, fs=8.5, max_w=1.45))
    xs, x = [], 0.5 + heads[0].w / 2
    for k, h in enumerate(heads):
        if k:
            x += max(gaps[k - 1], (heads[k - 1].w + h.w) / 2 + 0.25)
        xs.append(x)
    head_h = max(h.h for h in heads)
    frags = spec.get("fragments", [])
    row = 0.42
    y = 0.3 + head_h + 0.35
    ys = []
    for i, m in enumerate(msgs, 1):
        for f in frags:
            if f.get("start") == i:
                y += 0.32
            if f.get("else", {}).get("at") == i:
                y += 0.4
        ys.append(y)
        y += row + (0.22 if m.get("type") == "self" else 0)
    last_x = xs[-1] + heads[-1].w / 2
    self_extra = max([tw(m.get("text", ""), fs) + 0.5 for m in msgs if m.get("type") == "self"] + [0])
    W = last_x + 0.5 + (self_extra if any(m.get("type") == "self" and idx[m["from"]] == len(parts) - 1 for m in msgs) else 0.2)
    H = y + 0.35
    cv = Canvas(W, H)
    top = 0.3
    for k, h in enumerate(heads):
        h.x, h.y = xs[k], top + head_h / 2 if h.shape != "actor" else top + h.h / 2
        h.fill = FILL["actor"] if h.shape == "actor" else (FILL["database"] if h.shape == "database" else FILL["node"])
        h.draw(cv)
        cv.line([(xs[k], top + head_h + 0.05), (xs[k], H - 0.2)], color=MUTED, lw=0.9, dash=True, z=1)
    # activation bars: sync call to B until B returns to the caller
    acts = []
    for i, m in enumerate(msgs):
        if m.get("type", "sync") in ("sync", "create") and m["from"] != m["to"]:
            end = next((j for j in range(i + 1, len(msgs)) if msgs[j].get("type") == "return"
                        and msgs[j]["from"] == m["to"] and msgs[j]["to"] == m["from"]), None)
            if end is not None:
                acts.append((idx[m["to"]], ys[i] - 0.06, ys[end] + 0.06))
    depth = {}
    for k, a, b in sorted(acts, key=lambda t: t[1]):
        d = sum(1 for kk, aa, bb in acts if kk == k and aa < a and bb > b)
        depth[(k, a)] = d
        cv.ax.add_patch(Rectangle((xs[k] - 0.06 + d * 0.06, a), 0.12, b - a, fc="white", ec=LINE, lw=0.9, zorder=3))
    for f in frags:
        s, e = f.get("start", 1), f.get("end", len(msgs))
        if not (1 <= s <= e <= len(msgs)):
            raise DiagramError("sequence: fragment start/end must be message numbers")
        involved = [idx[msgs[i - 1]["from"]] for i in range(s, e + 1)] + [idx[msgs[i - 1]["to"]] for i in range(s, e + 1)]
        x0 = xs[min(involved)] - 0.45
        x1 = xs[max(involved)] + 0.45 + (0.6 if any(msgs[i - 1].get("type") == "self" for i in range(s, e + 1)) else 0)
        y0, y1 = ys[s - 1] - 0.5, ys[e - 1] + 0.22
        cv.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec=ACCENT, lw=1.0, zorder=2))
        lab = f.get("kind", "alt")
        cv.ax.add_patch(Polygon([(x0, y0), (x0 + 0.5, y0), (x0 + 0.5, y0 + 0.13), (x0 + 0.42, y0 + 0.21), (x0, y0 + 0.21)],
                                closed=True, fc=FILL["node"], ec=ACCENT, lw=1.0, zorder=2))
        cv.text(x0 + 0.23, y0 + 0.105, lab, fs=7.5, weight="bold", color=ACCENT)
        if f.get("label"):
            cv.text(x0 + 0.58, y0 + 0.11, f["label"], fs=7.5, ha="left", color=ACCENT, style="italic")
        el = f.get("else")
        if el:
            ey = ys[el["at"] - 1] - 0.46
            cv.line([(x0, ey), (x1, ey)], color=ACCENT, lw=0.9, dash=True)
            cv.text(x0 + 0.08, ey + 0.1, el.get("label", "[else]"), fs=7.5, ha="left", color=ACCENT, style="italic")
    for i, m in enumerate(msgs):
        a, b = idx[m["from"]], idx[m["to"]]
        y = ys[i]
        ty = m.get("type", "sync")
        txt = f"{i + 1}. {m.get('text', '')}" if spec.get("numbered", True) else m.get("text", "")
        if a == b or ty == "self":
            x = xs[a] + 0.06
            pts = [(x, y - 0.08), (x + 0.4, y - 0.08), (x + 0.4, y + 0.16), (x + 0.06, y + 0.16)]
            cv.arrow(pts, None, head="filled")
            cv.text(x + 0.48, y + 0.04, txt, fs=fs, ha="left", box=True)
            continue
        sgn = 1 if b > a else -1
        x0 = xs[a] + 0.06 * sgn
        x1 = xs[b] - 0.06 * sgn
        dash = ty == "return"
        head = "open" if ty in ("return", "async") else "filled"
        cv.arrow([(x0, y), (x1, y)], None, head=head, dash=dash)
        cv.text((x0 + x1) / 2, y - 0.12, txt, fs=fs, color=INK if not dash else MUTED)
    cv.save(out)


# --------------------------------------------------------------------------
# Validation gate (e.g. PoA validity gate)
# --------------------------------------------------------------------------
def render_gate(spec, out):
    checks = spec.get("checks", [])
    if not checks:
        raise DiagramError("gate: list the ordered checks")
    fs = 8.5
    nodes = []
    inp = Node("in", spec.get("input", "Request received"), "input", fs=fs, max_w=2.4)
    nodes.append(inp)
    ds = [Node(f"c{k}", c.get("name", f"Check {k + 1}"), "diamond", fs=fs, max_w=1.9) for k, c in enumerate(checks)]
    rej = [Node(f"r{k}", c.get("fail", "Reject"), "terminal", fs=8, max_w=2.0, fill=FILL["reject"])
           for k, c in enumerate(checks)]
    acc = Node("ok", spec.get("pass", "Accepted"), "terminal", fs=fs, max_w=2.4, fill=FILL["accept"])
    cx = 0.4 + max([d.w for d in ds] + [inp.w, acc.w]) / 2
    y = 0.35 + inp.h / 2
    inp.x, inp.y = cx, y
    y += inp.h / 2 + 0.45
    for d, r in zip(ds, rej):
        d.x, d.y = cx, y + d.h / 2
        r.x, r.y = cx + d.w / 2 + 0.75 + r.w / 2, d.y
        y += d.h + 0.4
    acc.x, acc.y = cx, y + acc.h / 2
    W = max(r.x + r.w / 2 for r in rej) + 0.35
    H = acc.y + acc.h / 2 + 0.35
    title = spec.get("title_in_image")
    cv = Canvas(W, H)
    for n in [inp] + ds + rej + [acc]:
        n.draw(cv)
    prev = inp
    yes, no = spec.get("yes_label", "Yes"), spec.get("no_label", "No")
    for k, (d, r) in enumerate(zip(ds, rej)):
        cv.arrow([(cx, prev.y + prev.h / 2), (cx, d.y - d.h / 2)], yes if k else None,
                 label_at=(cx + 0.25, (prev.y + prev.h / 2 + d.y - d.h / 2) / 2) if k else None)
        cv.arrow([(d.x + d.w / 2, d.y), (r.x - r.w / 2, r.y)], no, label_at=(d.x + d.w / 2 + 0.3, d.y - 0.13))
        cv.text(d.x - d.w / 2 - 0.05, d.y - d.h / 2 + 0.05, f"G{k + 1}", fs=7.5, weight="bold", color=ACCENT, ha="right")
        prev = d
    cv.arrow([(cx, prev.y + prev.h / 2), (cx, acc.y - acc.h / 2)], yes,
             label_at=(cx + 0.25, (prev.y + prev.h / 2 + acc.y - acc.h / 2) / 2))
    if title:
        cv.text(W / 2, 0.15, title, fs=9, weight="bold", color=ACCENT)
    cv.save(out)


# --------------------------------------------------------------------------
# ERD and class diagrams (compartment boxes + layered layout)
# --------------------------------------------------------------------------
class Box(Node):
    def __init__(self, nid, name, sections, fs=8, stereotype=None):
        self.id, self.label, self.shape, self.fs = nid, name, "rect", fs
        self.sections = [[str(x) for x in s] for s in sections]
        self.stereotype = stereotype
        self.extra, self.fill = {}, None
        lines = [name] + [x for s in self.sections for x in s]
        self.w = max(1.5, max(tw(l, fs) for l in lines) + 0.5)
        self.lh = fs * 1.45 / 72
        self.head_h = 0.34 + (0.16 if stereotype else 0)
        self.h = self.head_h + sum(max(1, len(s)) * self.lh + 0.1 for s in self.sections)
        self.x = self.y = 0.0

    def draw(self, cv):
        x0, y0 = self.x - self.w / 2, self.y - self.h / 2
        cv.block(x0, y0, x0 + self.w, y0 + self.h)
        cv.ax.add_patch(Rectangle((x0, y0), self.w, self.h, fc="white", ec=LINE, lw=1.0, zorder=3))
        cv.ax.add_patch(Rectangle((x0, y0), self.w, self.head_h, fc=ACCENT, ec=LINE, lw=1.0, zorder=3))
        if self.stereotype:
            cv.text(self.x, y0 + 0.12, f"«{self.stereotype}»", fs=self.fs - 1, color="white")
            cv.text(self.x, y0 + 0.32, self.label, fs=self.fs + 1, color="white", weight="bold")
        else:
            cv.text(self.x, y0 + self.head_h / 2, self.label, fs=self.fs + 1, color="white", weight="bold")
        y = y0 + self.head_h
        for s in self.sections:
            sh = max(1, len(s)) * self.lh + 0.1
            for k, line in enumerate(s):
                bold = line.startswith("PK ")
                key = line.split(" ")[0] if line.split(" ")[0] in ("PK", "FK", "UK") else ""
                body = line[len(key):].strip() if key else line
                ly = y + 0.05 + (k + 0.5) * self.lh
                if key:
                    cv.text(x0 + 0.1, ly, key, fs=self.fs - 1, ha="left", weight="bold",
                            color=ACCENT if key == "PK" else "#9A3412")
                cv.text(x0 + (0.42 if key else 0.1), ly, body, fs=self.fs, ha="left", weight="bold" if bold else "normal")
            y += sh
            if s is not self.sections[-1]:
                cv.line([(x0, y), (x0 + self.w, y)], lw=0.8, z=4)


def _crow(cv, tip, frm, card):
    """Crow's-foot end marker at tip (the entity side)."""
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    d = math.hypot(dx, dy) or 1
    ux, uy = dx / d, dy / d
    px, py = -uy, ux
    card = str(card).strip().upper()
    many = card in ("N", "M", "*", "0..*", "1..*", "MANY")
    optional = card.startswith("0")
    base = (tip[0] - ux * 0.16, tip[1] - uy * 0.16)
    if many:
        for s in (-1, 0, 1):
            cv.line([base, (tip[0] + px * 0.09 * s, tip[1] + py * 0.09 * s)], lw=1.0, z=4)
    else:
        b2 = (tip[0] - ux * 0.08, tip[1] - uy * 0.08)
        cv.line([(b2[0] + px * 0.08, b2[1] + py * 0.08), (b2[0] - px * 0.08, b2[1] - py * 0.08)], lw=1.0, z=4)
    m = (tip[0] - ux * 0.24, tip[1] - uy * 0.24)
    if optional:
        cv.ax.add_patch(Circle(m, 0.045, fc="white", ec=LINE, lw=0.9, zorder=5))
    else:
        cv.line([(m[0] + px * 0.08, m[1] + py * 0.08), (m[0] - px * 0.08, m[1] - py * 0.08)], lw=1.0, z=4)


def render_boxes(spec, kind, out):
    fs = 8.0
    nodes = {}
    items = spec.get("entities" if kind == "erd" else "classes", [])
    if not items:
        raise DiagramError(f"{kind}: no {'entities' if kind == 'erd' else 'classes'}")
    for e in items:
        if kind == "erd":
            nodes[e["name"]] = Box(e["name"], e["name"], [e.get("attributes", [])], fs)
        else:
            nodes[e["name"]] = Box(e["name"], e["name"], [e.get("attributes", []), e.get("methods", [])], fs,
                                   stereotype=e.get("stereotype"))
    rels = spec.get("relationships", [])
    edges = []
    for r in rels:
        if r.get("from") not in nodes or r.get("to") not in nodes:
            raise DiagramError(f"{kind}: relationship {r.get('from')} -> {r.get('to')} names an unknown box")
        t = r.get("type", "association")
        # layout direction: parent/whole above child/part
        if kind == "class" and t in ("inheritance", "realization"):
            edges.append((r["to"], r["from"]))
        elif kind == "class" and t in ("composition", "aggregation"):
            edges.append((r["from"], r["to"]))
        else:
            edges.append((r["from"], r["to"]))
    direction = spec.get("direction", "TB" if kind == "class" else "LR")
    L = layered_layout(nodes, edges, direction, rank_sep=1.1 if kind == "erd" else 0.75, node_sep=0.55)
    minx = min(n.x - n.w / 2 for n in nodes.values())
    miny = min(n.y - n.h / 2 for n in nodes.values())
    for n in nodes.values():
        n.x += 0.4 - minx
        n.y += 0.4 - miny
    W = max(n.x + n.w / 2 for n in nodes.values()) + 0.4
    H = max(n.y + n.h / 2 for n in nodes.values()) + 0.4
    cv = Canvas(W, H)
    for n in nodes.values():
        n.draw(cv)
    seen = {}
    for r in rels:
        a, b = nodes[r["from"]], nodes[r["to"]]
        key = frozenset((a.id, b.id))
        k = seen.get(key, 0)
        seen[key] = k + 1
        off = k * 0.18
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy) or 1
        px, py = -dy / d * off, dx / d * off
        p0 = a.clip(b.x + px, b.y + py)
        p1 = b.clip(a.x + px, a.y + py)
        p0, p1 = (p0[0] + px, p0[1] + py), (p1[0] + px, p1[1] + py)
        t = r.get("type", "association")
        lab = r.get("label")
        if kind == "erd":
            cv.line([p0, p1], lw=1.1)
            card = str(r.get("card", "1:N"))
            ca, cb = (card.split(":") + ["1"])[:2]
            _crow(cv, p0, p1, ca)
            _crow(cv, p1, p0, cb)
            if lab:
                cv.text((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, lab, fs=7.5, box=True, style="italic")
            for tip, other, c in ((p0, p1, ca), (p1, p0, cb)):
                ux, uy = (other[0] - tip[0]) / (math.dist(tip, other) or 1), (other[1] - tip[1]) / (math.dist(tip, other) or 1)
                cv.text(tip[0] + ux * 0.42 + uy * 0.13, tip[1] + uy * 0.42 - ux * 0.13, c, fs=7.5, color=MUTED)
        else:
            if t in ("inheritance", "realization"):
                cv.arrow([p0, p1], lab, head="hollow", dash=(t == "realization"))
            elif t in ("composition", "aggregation"):
                cv.arrow([p1, p0], lab, head=None, tail="diamond_filled" if t == "composition" else "diamond")
            elif t == "dependency":
                cv.arrow([p0, p1], lab or None, head="open", dash=True)
            else:
                cv.arrow([p0, p1], lab, head="open" if r.get("directed") else None)
            for tip, other, c in ((p0, p1, r.get("from_mult")), (p1, p0, r.get("to_mult"))):
                if c:
                    ux, uy = (other[0] - tip[0]) / (math.dist(tip, other) or 1), (other[1] - tip[1]) / (math.dist(tip, other) or 1)
                    cv.text(tip[0] + ux * 0.3 + uy * 0.12, tip[1] + uy * 0.3 - ux * 0.12, c, fs=7.5, color=MUTED)
    cv.save(out)


# --------------------------------------------------------------------------
# Use case diagram
# --------------------------------------------------------------------------
def render_usecase(spec, out):
    actors = spec.get("actors", [])
    ucs = spec.get("usecases", [])
    if not actors or not ucs:
        raise DiagramError("usecase: needs actors and usecases")
    rel = spec.get("relations", [])
    secondary = {r["to"] for r in rel if r.get("type") in ("include", "extend")}
    col1 = [u for u in ucs if u["id"] not in secondary]
    col2 = [u for u in ucs if u["id"] in secondary]
    nodes = {}
    for u in ucs:
        n = Node(u["id"], u.get("label", u["id"]), "usecase", fs=8.5, max_w=1.8)
        n.w, n.h = max(n.w, 1.75), max(n.h, 0.55)
        nodes[u["id"]] = n
    gap = 0.22
    left_actors = [a for a in actors if a.get("side", "left") == "left"]
    right_actors = [a for a in actors if a.get("side") == "right"]
    bx0 = 1.25
    cw1 = max(nodes[u["id"]].w for u in col1)
    cw2 = max([nodes[u["id"]].w for u in col2] + [0])
    bw = cw1 + (cw2 + 0.6 if col2 else 0) + 0.6
    y = 0.85
    for u in col1:
        n = nodes[u["id"]]
        n.x, n.y = bx0 + 0.3 + cw1 / 2, y + n.h / 2
        y += n.h + gap
    h1 = y
    y2 = 0.85
    for u in col2:
        n = nodes[u["id"]]
        src = [nodes[r["from"]].y for r in rel if r.get("to") == u["id"] and r.get("from") in nodes]
        want = (sum(src) / len(src)) if src else y2 + n.h / 2
        n.x, n.y = bx0 + 0.3 + cw1 + 0.6 + cw2 / 2, max(want, y2 + n.h / 2)
        y2 = n.y + n.h / 2 + gap
    bh = max(h1, y2) - 0.35
    W = bx0 + bw + (1.25 if right_actors else 0.4)
    H = 0.35 + bh + 0.4
    cv = Canvas(W, H)
    cv.ax.add_patch(Rectangle((bx0, 0.35), bw, bh, fc="#FAFBFE", ec=LINE, lw=1.1, zorder=1))
    cv.text(bx0 + bw / 2, 0.55, spec.get("system", "System"), fs=9.5, weight="bold", color=ACCENT)
    for n in nodes.values():
        n.draw(cv)
    links = spec.get("links", [])
    for side, lst, ax_ in (("left", left_actors, 0.6), ("right", right_actors, W - 0.6)):
        for k, a in enumerate(lst):
            mine = [nodes[l["usecase"]].y for l in links if l.get("actor") == a["id"] and l.get("usecase") in nodes]
            ay = sum(mine) / len(mine) if mine else 0.8 + k * 1.3
            n = Node(a["id"], a.get("label", a["id"]), "actor", fs=8.5, max_w=1.2)
            n.x, n.y = ax_, ay - 0.15
            nodes[a["id"]] = n
    # de-overlap actors on each side
    for lst in (left_actors, right_actors):
        acts = sorted((nodes[a["id"]] for a in lst), key=lambda n: n.y)
        for i in range(1, len(acts)):
            if acts[i].y < acts[i - 1].y + 1.2:
                acts[i].y = acts[i - 1].y + 1.2
        for n in acts:
            n.y = min(max(n.y, 0.75), H - 0.75)
            n.draw(cv)
    for l in links:
        a, u = nodes.get(l.get("actor")), nodes.get(l.get("usecase"))
        if not a or not u:
            raise DiagramError("usecase: a link names an unknown actor or use case")
        p0 = (a.x + (0.25 if u.x > a.x else -0.25), a.y - 0.05)
        cv.line([p0, u.clip(*p0)], lw=1.0)
    for r in rel:
        a, b = nodes.get(r.get("from")), nodes.get(r.get("to"))
        if not a or not b:
            raise DiagramError("usecase: a relation names an unknown use case")
        p0, p1 = a.clip(b.x, b.y), b.clip(a.x, a.y)
        cv.arrow([p0, p1], f"«{r.get('type', 'include')}»", head="open", dash=True, fs=7)
    cv.save(out)


# --------------------------------------------------------------------------
# Research foundation diagram
# --------------------------------------------------------------------------
def render_research(spec, out):
    tiers = spec.get("tiers", [])
    if len(tiers) < 2:
        raise DiagramError("research: give at least two tiers, listed from the foundation upward")
    fs = 8.2
    W = 6.4
    lab_w = 1.45
    inner = W - lab_w - 0.8
    rows = []
    for t in tiers:
        its = t.get("items", []) or [t.get("label", "")]
        k = len(its)
        per = min(5, k)
        nrow = math.ceil(k / per)
        bw = (inner - 0.15 * (per - 1)) / per
        boxes = [fit_label(i, fs, bw, min_w=bw, pad=0.2) for i in its]
        bh = max(b[2] for b in boxes)
        rows.append((t, its, per, nrow, bw, boxes, bh))
    H = 0.35 + sum(r[3] * (r[6] + 0.12) + 0.5 for r in rows)
    cv = Canvas(W, H)
    y = H - 0.3
    centers = []
    for k, (t, its, per, nrow, bw, boxes, bh) in enumerate(rows):
        th = nrow * (bh + 0.12) - 0.12
        y0 = y - th
        col = SERIES[k % len(SERIES)] if t.get("color") is None else t["color"]
        band = FILL["band"][k % 5]
        cv.ax.add_patch(FancyBboxPatch((0.3, y0 - 0.08), W - 0.6, th + 0.16, boxstyle="round,pad=0.02,rounding_size=0.08",
                                       fc=band, ec="#C7CED9", lw=0.8, zorder=0))
        cv.ax.add_patch(FancyBboxPatch((0.36, y0 - 0.02), lab_w - 0.1, th + 0.04, boxstyle="round,pad=0.0,rounding_size=0.06",
                                       fc=ACCENT if k < len(rows) - 1 else ACCENT2, ec="none", zorder=1))
        cv.text(0.31 + lab_w / 2, y0 + th / 2, wrap(t.get("label", ""), 16), fs=8.5, weight="bold", color="white")
        for j, (txt, w_, h_) in enumerate(boxes):
            r_, c_ = divmod(j, per)
            ncol = min(per, len(its) - r_ * per)
            rowx0 = 0.3 + lab_w + 0.1 + (inner - (ncol * bw + 0.15 * (ncol - 1))) / 2
            bx = rowx0 + c_ * (bw + 0.15)
            by = y0 + r_ * (bh + 0.12)
            cv.ax.add_patch(FancyBboxPatch((bx, by), bw, bh, boxstyle="round,pad=0,rounding_size=0.05",
                                           fc="white", ec=col if k < len(rows) - 1 else ACCENT2, lw=1.1, zorder=2))
            cv.text(bx + bw / 2, by + bh / 2, txt, fs=fs)
        centers.append((y0, y))
        y = y0 - 0.5
    cx = 0.3 + lab_w + 0.1 + inner / 2
    for (a0, a1), (b0, b1) in zip(centers, centers[1:]):
        # arrow from lower tier (a) up to the tier above (b)
        cv.ax.add_patch(FancyArrowPatch((cx, a0 - 0.1), (cx, b1 + 0.1), arrowstyle="simple,head_width=0.9,head_length=0.7,tail_width=0.35",
                                        mutation_scale=14, fc=MUTED, ec="none", zorder=1))
    cv.save(out)


# --------------------------------------------------------------------------
# Data & analytics charts
# --------------------------------------------------------------------------
def render_chart(spec, out):
    ctype = spec.get("chart", "bar")
    cats = [str(c) for c in spec.get("categories", [])]
    series = spec.get("series", [])
    if not series:
        raise DiagramError("chart: give at least one series with real values")
    for s in series:
        vals = s.get("values", [])
        if not vals or any(not isinstance(v, (int, float)) for v in vals):
            raise DiagramError(f"chart: series '{s.get('name', '')}' needs numeric values (real measurements only)")
        if ctype not in ("histogram", "scatter") and cats and len(vals) != len(cats):
            raise DiagramError(f"chart: series '{s.get('name', '')}' has {len(vals)} values for {len(cats)} categories")
    if len(series) > 8:
        raise DiagramError("chart: more than 8 series; fold the rest into 'Other' or split the chart")
    w, h = float(spec.get("width", 6.4)), float(spec.get("height", 3.6))
    fig, ax = plt.subplots(figsize=(w, h), dpi=DPI)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#9CA3AF")
    ax.tick_params(colors=INK, labelsize=8.5, length=0)
    ax.set_axisbelow(True)
    unit = spec.get("unit", "")
    fmt = (lambda v: f"{v:g}{unit}")
    multi = len(series) > 1
    import numpy as np
    x = np.arange(len(cats))
    if ctype in ("bar", "grouped_bar", "stacked_bar", "barh"):
        ax.grid(axis="x" if ctype == "barh" else "y", color="#E5E7EB", lw=0.8)
        n = len(series)
        if ctype == "stacked_bar":
            bottom = np.zeros(len(cats))
            for k, s in enumerate(series):
                ax.bar(x, s["values"], 0.6, bottom=bottom, color=SERIES[k], label=s.get("name"),
                       edgecolor="white", linewidth=1.2)
                bottom += np.array(s["values"], dtype=float)
            for i, tot in enumerate(bottom):
                ax.text(i, tot, fmt(round(tot, 2)), ha="center", va="bottom", fontsize=8, color=INK)
        elif ctype == "barh":
            s = series[0]
            ax.barh(x, s["values"], 0.6, color=SERIES[0], edgecolor="white")
            for i, v in enumerate(s["values"]):
                ax.text(v, i, " " + fmt(v), va="center", fontsize=8, color=INK)
            ax.set_yticks(x, cats)
            ax.invert_yaxis()
        else:
            bw = 0.75 / n
            for k, s in enumerate(series):
                pos = x - 0.375 + bw * (k + 0.5)
                ax.bar(pos, s["values"], bw * 0.92, color=SERIES[k], label=s.get("name"), edgecolor="white")
                if n <= 2 and len(cats) <= 10:
                    for p, v in zip(pos, s["values"]):
                        ax.text(p, v, fmt(v), ha="center", va="bottom", fontsize=7.5, color=INK)
        if ctype != "barh":
            ax.set_xticks(x, cats)
            if max((len(c) for c in cats), default=0) * len(cats) > 70:
                plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    elif ctype == "line":
        ax.grid(axis="y", color="#E5E7EB", lw=0.8)
        for k, s in enumerate(series):
            ax.plot(x, s["values"], color=SERIES[k], lw=2, marker="o", ms=4.5, label=s.get("name"))
            ax.annotate(fmt(s["values"][-1]), (x[-1], s["values"][-1]), textcoords="offset points", xytext=(6, 0),
                        fontsize=8, color=INK, va="center")
        ax.set_xticks(x, cats)
    elif ctype in ("pie", "donut"):
        s = series[0]
        if len(s["values"]) > 8:
            raise DiagramError("chart: pie/donut takes at most 8 slices; fold small ones into 'Other'")
        wedges, _ = ax.pie(s["values"], colors=SERIES[:len(s["values"])], startangle=90, counterclock=False,
                           wedgeprops=dict(width=0.42 if ctype == "donut" else 1, edgecolor="white", linewidth=2))
        tot = float(sum(s["values"])) or 1
        ax.legend(wedges, [f"{c} ({v / tot * 100:.1f}%)" for c, v in zip(cats, s["values"])], loc="center left",
                  bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=8.5)
        ax.set_aspect("equal")
        multi = False
    elif ctype == "scatter":
        ax.grid(color="#E5E7EB", lw=0.8)
        if len(series) > 3:
            raise DiagramError("chart: scatter supports at most 3 series")
        for k, s in enumerate(series):
            xs_ = s.get("x")
            if not xs_ or len(xs_) != len(s["values"]):
                raise DiagramError("chart: scatter series need matching 'x' and 'values'")
            ax.scatter(xs_, s["values"], s=30, color=SERIES[k], label=s.get("name"), edgecolor="white", linewidth=0.8)
    elif ctype == "histogram":
        ax.grid(axis="y", color="#E5E7EB", lw=0.8)
        ax.hist(series[0]["values"], bins=int(spec.get("bins", 10)), color=SERIES[0], edgecolor="white")
        multi = False
    else:
        raise DiagramError(f"chart: unknown chart type '{ctype}'")
    if spec.get("xlabel"):
        ax.set_xlabel(spec["xlabel"], fontsize=9, color=INK)
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], fontsize=9, color=INK)
    if multi:
        ax.legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(0, 1.13), ncol=min(4, len(series)))
    if spec.get("note"):
        fig.text(0.01, 0.01, spec["note"], fontsize=7, color=MUTED)
    fig.tight_layout()
    fig.savefig(str(out), dpi=DPI, facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# Dispatcher
# --------------------------------------------------------------------------
RENDERERS = {
    "context": render_context, "sequence": render_sequence, "gate": render_gate, "usecase": render_usecase,
    "research": render_research, "chart": render_chart,
    "erd": lambda s, o: render_boxes(s, "erd", o), "class": lambda s, o: render_boxes(s, "class", o),
    "dfd": lambda s, o: render_graph(s, "dfd", o), "module": lambda s, o: render_graph(s, "module", o),
    "component": lambda s, o: render_graph(s, "component", o), "activity": lambda s, o: render_graph(s, "activity", o),
    "state": lambda s, o: render_graph(s, "state", o), "flow": lambda s, o: render_graph(s, "flow", o),
}
KIND_ALIASES = {"dfd0": "context", "dfd_level_0": "context", "dfd1": "dfd", "workflow": "activity",
                "state_machine": "state", "validity_gate": "gate", "poa_gate": "gate", "er": "erd",
                "use_case": "usecase", "graph": "chart", "analytics": "chart", "module_graph": "module",
                "research_foundation": "research", "flowchart": "flow",
                "wiring": "component", "block": "component", "hardware_block": "component", "layered": "component",
                "architecture": "component"}
KIND_LABELS = {"context": "context diagram (DFD Level 0)", "dfd": "data flow diagram (Level 1)",
               "module": "module graph", "component": "component diagram", "sequence": "sequence diagram",
               "activity": "activity / workflow diagram", "state": "state machine diagram",
               "gate": "validation gate", "erd": "entity-relationship diagram", "class": "class diagram",
               "usecase": "use case diagram", "research": "research foundation diagram",
               "flow": "flowchart", "chart": "data / analytics graph"}


def norm_kind(kind):
    k = str(kind or "").lower().strip()
    return KIND_ALIASES.get(k, k)


def render(spec, out):
    kind = norm_kind(spec.get("kind"))
    if kind not in RENDERERS:
        raise DiagramError(f"unknown diagram kind '{spec.get('kind')}'; use one of {sorted(RENDERERS)}")
    RENDERERS[kind](spec, out)
    return out


SCHEMA = """
Every diagram: {"kind": "<kind>", ...}. Labels are plain text; keep each under ~60 characters.
context   {"process": "Blood Bank System",
           "entities": [{"id": "req", "label": "Requester", "side": "left|right|top|bottom"}],
           "stores": [{"id": "db", "label": "MySQL Database", "tag": "D1"}],
           "flows": [{"from": "req", "to": "P", "label": "blood request"}]}         (the process id is "P")
dfd       {"nodes": [{"id": "p1", "type": "process|entity|store", "label": "1.0 Validate Request", "tag": "D1"}],
           "edges": [{"from": "a", "to": "p1", "label": "request"}]}
module    {"layers": ["Presentation", "Service", "Data"],                             (optional bands)
           "nodes": [{"id": "ui", "label": "auth-ui", "layer": "Presentation", "type": "module|database|external"}],
           "edges": [{"from": "ui", "to": "svc", "label": "calls", "style": "uses|dashed|line"}]}
component same as module; node type "component|database|interface|actor|external", optional "stereotype"
sequence  {"participants": [{"id": "u", "label": "User", "kind": "actor|database|system"}],
           "messages": [{"from": "u", "to": "api", "text": "POST /login", "type": "sync|async|return|self"}],
           "fragments": [{"kind": "alt|opt|loop", "label": "[valid]", "start": 3, "end": 6,
                          "else": {"at": 5, "label": "[invalid]"}}]}                (start/end/at are message numbers)
activity  {"lanes": ["Donor", "System"],                                             (optional swimlanes)
           "nodes": [{"id": "s", "type": "start|action|decision|merge|fork|join|end", "label": "...", "lane": "System"}],
           "edges": [{"from": "d", "to": "x", "label": "Yes"}]}
state     {"nodes": [{"id": "i", "type": "initial|state|choice|final", "label": "Pending"}],
           "edges": [{"from": "a", "to": "b", "event": "approve", "guard": "stock > 0", "action": "notify"}]}
gate      {"input": "PoA document submitted", "checks": [{"name": "Signature valid?", "fail": "Reject: unsigned"}],
           "pass": "PoA accepted as valid", "yes_label": "Yes", "no_label": "No"}
erd       {"entities": [{"name": "Donor", "attributes": ["PK donor_id", "name", "FK group_id"]}],
           "relationships": [{"from": "BloodGroup", "to": "Donor", "card": "1:N", "label": "has"}]}  (card: 1, N, M, 0..1, 0..*)
class     {"classes": [{"name": "User", "stereotype": "abstract", "attributes": ["- id: int"], "methods": ["+ login(): bool"]}],
           "relationships": [{"from": "Donor", "to": "User", "type": "inheritance|realization|composition|aggregation|association|dependency",
                              "from_mult": "1", "to_mult": "0..*", "label": "..."}]}   (composition/aggregation: from = whole)
usecase   {"system": "Blood Bank System", "actors": [{"id": "d", "label": "Donor", "side": "left|right"}],
           "usecases": [{"id": "u1", "label": "Register"}], "links": [{"actor": "d", "usecase": "u1"}],
           "relations": [{"from": "u1", "to": "u2", "type": "include|extend"}]}
research  {"tiers": [{"label": "Theoretical Foundations", "items": ["..."]}, ..., {"label": "Proposed System", "items": ["..."]}]}
           (list from the foundation upward: foundations, literature evidence, identified gaps, objectives, proposed system)
flow      generic graph: nodes with "shape": rect|round|ellipse|circle|diamond|store|database|terminal|start|end
chart     {"chart": "bar|barh|grouped_bar|stacked_bar|line|pie|donut|scatter|histogram",
           "categories": ["Q1", "Q2"], "series": [{"name": "Response time (ms)", "values": [420, 65]}],
           "xlabel": "...", "ylabel": "...", "unit": " ms"}      (values must be the student's real measurements)
Optional on graph kinds: "direction": "TB|LR|auto", "edge_style": "ortho|straight", "font_size": 8.5.
"""


# --------------------------------------------------------------------------
# Examples (fictional Blood Bank System; used by --examples and the README gallery)
# --------------------------------------------------------------------------
EXAMPLES = {
    "context": {"kind": "context", "process": "Blood Bank System",
                "entities": [{"id": "req", "label": "Requester", "side": "left"},
                             {"id": "don", "label": "Donor", "side": "left"},
                             {"id": "adm", "label": "Admin", "side": "right"}],
                "stores": [{"id": "db", "label": "MySQL Database", "tag": "D1"}],
                "flows": [{"from": "req", "to": "P", "label": "blood request"},
                          {"from": "P", "to": "req", "label": "request status"},
                          {"from": "P", "to": "don", "label": "matching requests"},
                          {"from": "don", "to": "P", "label": "accept / reject"},
                          {"from": "adm", "to": "P", "label": "update stock"},
                          {"from": "P", "to": "adm", "label": "reports"},
                          {"from": "P", "to": "db", "label": "read / write"}]},
    "module": {"kind": "module", "layers": ["Presentation", "Service", "Data Access"],
               "nodes": [{"id": "web", "label": "web-ui", "layer": "Presentation"},
                         {"id": "adm", "label": "admin-panel", "layer": "Presentation"},
                         {"id": "auth", "label": "auth-service", "layer": "Service"},
                         {"id": "req", "label": "request-service", "layer": "Service"},
                         {"id": "stock", "label": "stock-service", "layer": "Service"},
                         {"id": "repo", "label": "repository", "layer": "Data Access"},
                         {"id": "db", "label": "MySQL 8.0", "layer": "Data Access", "type": "database"}],
               "edges": [{"from": "web", "to": "auth"}, {"from": "web", "to": "req"}, {"from": "adm", "to": "stock"},
                         {"from": "adm", "to": "auth"}, {"from": "req", "to": "stock", "style": "uses"},
                         {"from": "auth", "to": "repo"}, {"from": "req", "to": "repo"}, {"from": "stock", "to": "repo"},
                         {"from": "repo", "to": "db"}]},
    "component": {"kind": "component", "layers": ["Client", "Application Server", "Persistence"],
                  "nodes": [{"id": "br", "label": "Web Browser", "layer": "Client", "type": "external"},
                            {"id": "ctl", "label": "Request Controller", "layer": "Application Server", "stereotype": "controller"},
                            {"id": "match", "label": "Donor Matcher", "layer": "Application Server", "stereotype": "service"},
                            {"id": "notif", "label": "Notification Service", "layer": "Application Server", "stereotype": "service"},
                            {"id": "dao", "label": "JDBC DAO", "layer": "Persistence"},
                            {"id": "db", "label": "MySQL", "layer": "Persistence", "type": "database"}],
                  "edges": [{"from": "br", "to": "ctl", "label": "HTTPS / JSON"}, {"from": "ctl", "to": "match"},
                            {"from": "match", "to": "notif", "style": "async", "label": "event"},
                            {"from": "match", "to": "dao"}, {"from": "dao", "to": "db", "label": "SQL"}]},
    "sequence": {"kind": "sequence",
                 "participants": [{"id": "r", "label": "Requester", "kind": "actor"},
                                  {"id": "ui", "label": "Web UI"}, {"id": "api", "label": "Request Controller"},
                                  {"id": "db", "label": "MySQL", "kind": "database"}],
                 "messages": [{"from": "r", "to": "ui", "text": "submit blood request"},
                              {"from": "ui", "to": "api", "text": "POST /requests"},
                              {"from": "api", "to": "api", "text": "validate fields", "type": "self"},
                              {"from": "api", "to": "db", "text": "SELECT stock"},
                              {"from": "db", "to": "api", "text": "units available", "type": "return"},
                              {"from": "api", "to": "ui", "text": "201 Created", "type": "return"},
                              {"from": "api", "to": "ui", "text": "409 Out of stock", "type": "return"},
                              {"from": "ui", "to": "r", "text": "show request status", "type": "return"}],
                 "fragments": [{"kind": "alt", "label": "[units >= requested]", "start": 6, "end": 7,
                                "else": {"at": 7, "label": "[insufficient stock]"}}]},
    "activity": {"kind": "activity", "lanes": ["Requester", "System", "Donor"],
                 "nodes": [{"id": "s", "type": "start", "lane": "Requester"},
                           {"id": "a1", "label": "Submit request", "lane": "Requester"},
                           {"id": "a2", "label": "Validate request", "lane": "System"},
                           {"id": "d1", "type": "decision", "label": "Stock available?", "lane": "System"},
                           {"id": "a3", "label": "Reserve units", "lane": "System"},
                           {"id": "a4", "label": "Notify matching donors", "lane": "System"},
                           {"id": "a5", "label": "Accept or reject", "lane": "Donor"},
                           {"id": "a6", "label": "Send status", "lane": "System"},
                           {"id": "e", "type": "end", "lane": "Requester"}],
                 "edges": [{"from": "s", "to": "a1"}, {"from": "a1", "to": "a2"}, {"from": "a2", "to": "d1"},
                           {"from": "d1", "to": "a3", "label": "Yes"}, {"from": "d1", "to": "a4", "label": "No"},
                           {"from": "a4", "to": "a5"}, {"from": "a5", "to": "a6"}, {"from": "a3", "to": "a6"},
                           {"from": "a6", "to": "e"}]},
    "state": {"kind": "state",
              "nodes": [{"id": "i", "type": "initial"}, {"id": "p", "label": "Pending"}, {"id": "m", "label": "Matching"},
                        {"id": "a", "label": "Approved"}, {"id": "f", "label": "Fulfilled"}, {"id": "c", "label": "Cancelled"},
                        {"id": "x", "type": "final"}],
              "edges": [{"from": "i", "to": "p", "event": "submit"}, {"from": "p", "to": "m", "event": "validate", "guard": "fields ok"},
                        {"from": "m", "to": "a", "event": "donor accepts"}, {"from": "m", "to": "p", "event": "timeout"},
                        {"from": "a", "to": "f", "event": "units issued"}, {"from": "p", "to": "c", "event": "cancel"},
                        {"from": "f", "to": "x"}, {"from": "c", "to": "x"}]},
    "gate": {"kind": "gate", "input": "Power of Attorney (PoA) document submitted",
             "checks": [{"name": "Signed by the principal?", "fail": "Reject: missing signature"},
                        {"name": "Within validity period?", "fail": "Reject: expired PoA"},
                        {"name": "Scope covers this request?", "fail": "Reject: outside granted scope"},
                        {"name": "Witness or notary verified?", "fail": "Hold: manual verification"}],
             "pass": "PoA accepted as valid"},
    "erd": {"kind": "erd",
            "entities": [{"name": "BloodGroup", "attributes": ["PK group_id", "label"]},
                         {"name": "Donor", "attributes": ["PK donor_id", "name", "phone", "FK group_id", "last_donation"]},
                         {"name": "Request", "attributes": ["PK request_id", "FK requester_id", "FK group_id", "units", "status"]},
                         {"name": "Requester", "attributes": ["PK requester_id", "name", "hospital"]}],
            "relationships": [{"from": "BloodGroup", "to": "Donor", "card": "1:N", "label": "has"},
                              {"from": "BloodGroup", "to": "Request", "card": "1:N", "label": "for"},
                              {"from": "Requester", "to": "Request", "card": "1:N", "label": "places"}]},
    "class": {"kind": "class",
              "classes": [{"name": "User", "stereotype": "abstract", "attributes": ["# id: int", "# name: String"],
                           "methods": ["+ login(): boolean"]},
                          {"name": "Donor", "attributes": ["- bloodGroup: String"], "methods": ["+ respond(r: Request)"]},
                          {"name": "Admin", "attributes": [], "methods": ["+ updateStock(n: int)"]},
                          {"name": "Request", "attributes": ["- units: int", "- status: Status"], "methods": ["+ approve()"]}],
              "relationships": [{"from": "Donor", "to": "User", "type": "inheritance"},
                                {"from": "Admin", "to": "User", "type": "inheritance"},
                                {"from": "Donor", "to": "Request", "type": "association", "from_mult": "1", "to_mult": "0..*"}]},
    "usecase": {"kind": "usecase", "system": "Blood Bank System",
                "actors": [{"id": "r", "label": "Requester"}, {"id": "d", "label": "Donor"},
                           {"id": "a", "label": "Admin", "side": "right"}],
                "usecases": [{"id": "u1", "label": "Request blood"}, {"id": "u2", "label": "Track request"},
                             {"id": "u3", "label": "Respond to request"}, {"id": "u4", "label": "Update stock"},
                             {"id": "u5", "label": "Log in"}],
                "links": [{"actor": "r", "usecase": "u1"}, {"actor": "r", "usecase": "u2"}, {"actor": "d", "usecase": "u3"},
                          {"actor": "a", "usecase": "u4"}],
                "relations": [{"from": "u1", "to": "u5", "type": "include"}, {"from": "u4", "to": "u5", "type": "include"}]},
    "research": {"kind": "research",
                 "tiers": [{"label": "Theoretical Foundations", "items": ["Relational data modelling", "Role-based access control", "Event notification"]},
                           {"label": "Literature Evidence", "items": ["Donor shortages in emergencies", "Manual registers delay matching"]},
                           {"label": "Identified Gaps", "items": ["No live stock view", "No donor response loop", "No audit trail"]},
                           {"label": "Objectives", "items": ["Real-time stock", "Automated donor matching"]},
                           {"label": "Proposed System", "items": ["Blood Bank System with matching, stock and reports"]}]},
    "chart": {"kind": "chart", "chart": "grouped_bar", "categories": ["Login", "Search", "Request", "Report"],
              "series": [{"name": "Before indexing", "values": [420, 380, 510, 900]},
                         {"name": "After indexing", "values": [65, 90, 120, 210]}],
              "ylabel": "Average response time (ms)", "note": "Illustrative example data"},
}


def main(argv=None):
    _notice_origin()
    ap = argparse.ArgumentParser(description="Render DIU report diagrams to PNG.")
    ap.add_argument("--spec", help="diagram JSON file")
    ap.add_argument("--out", help="output PNG")
    ap.add_argument("--examples", metavar="DIR", help="render one example of every kind into DIR")
    ap.add_argument("--schema", action="store_true")
    a = ap.parse_args(argv)
    if a.schema:
        print(SCHEMA)
        return 0
    if a.examples:
        d = Path(a.examples)
        d.mkdir(parents=True, exist_ok=True)
        for k, s in EXAMPLES.items():
            render(s, d / f"{k}.png")
            print("rendered", d / f"{k}.png")
        return 0
    if not a.spec or not a.out:
        ap.error("--spec and --out are required")
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    try:
        render(spec, a.out)
    except DiagramError as e:
        print("ERROR", e)
        return 1
    print("rendered", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
