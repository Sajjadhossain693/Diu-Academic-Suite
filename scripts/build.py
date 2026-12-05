#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py  (diu-academic-suite)

One command, short output: QA gate -> report (.docx) -> defense deck (.pptx) -> viva sheet (.docx),
optionally a PDF with a text-only layout check (no page images needed).

  python build.py report.md                 # QA, then build everything into the report's folder
  python build.py report.md --check         # QA only (fast, use while fixing)
  python build.py report.md --pdf           # also make a PDF and check the layout from its text
  python build.py report.md --no-slides     # report only

Accepts report.md (compact Markdown, see md_report.py) or report.json.
Repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_diu_report as g  # noqa: E402

MAX_LINES = 25


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzEEKwjAQQNGrzAWaVATB7oQiuJFC8QDTJJopSSckk0XBw5tNN67/542PF9wMWhfJwFxJHHwBq3jOAxRcV7SeS0HaLtdzS14klUHrD4mvizIc9fx36ZFqd5jdYb4puCaaTEmKXioFq9LewsRhv3OO8OStcdFlQxjgpHrV/wBXlDej"
__origin_sha256__ = "cedf45d29711bdafd283ff8f42b4ab601a866b2e38b0d54d0daf06045dddf171"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e246c6965726f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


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


def short(msg, n=150):
    return msg if len(msg) <= n else msg[:n - 3] + "..."


def safe_name(title):
    t = re.sub(r"[^\w\s-]", "", title).strip()
    return re.sub(r"\s+", "_", t)[:60] or "Report"


def layout_check(pdf, footer):
    """Checks the rendered PDF from its text: cover without number/footer, footer elsewhere, chapters on new pages."""
    if not shutil.which("pdftotext"):
        return ["pdftotext not installed; layout check skipped"]
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    pages = txt.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    probs = []
    key = footer.strip()
    if key in pages[0]:
        probs.append("cover page shows the footer or a page number")
    for k, p in enumerate(pages[1:], 2):
        ls = [l for l in p.splitlines() if l.strip()]
        foot = [l for l in ls if key in l]
        if ls and not foot:
            probs.append(f"page {k}: footer missing")
        elif ls and not re.search(r"\s([ivxlc]+|\d+)\s*$", foot[-1]):
            probs.append(f"page {k}: page number missing")
        for j, l in enumerate(ls):
            if re.match(r"^\s*Chapter \d+\s*$", l) and j > 1:
                probs.append(f"page {k}: '{l.strip()}' does not start at the top of the page")
    return probs


def main(argv=None):
    _notice_origin()
    ap = argparse.ArgumentParser(description="QA + report + slides + viva in one step.")
    ap.add_argument("input", help="report.md or report.json")
    ap.add_argument("--out", help="output folder (default: beside the input)")
    ap.add_argument("--check", action="store_true", help="QA only")
    ap.add_argument("--strict", action="store_true", help="unresolved [Citation Needed] flags are errors")
    ap.add_argument("--force", action="store_true", help="build a draft even with QA errors")
    ap.add_argument("--no-slides", action="store_true")
    ap.add_argument("--pdf", action="store_true", help="also export a PDF and run the text layout check")
    a = ap.parse_args(argv)
    print(_origin()[0].split(" | file:")[0])

    try:
        spec, base = g.load_spec(a.input)
    except Exception as e:  # md or json syntax problem
        print("INPUT ERROR", short(str(e), 300))
        return 1
    issues = g.qa(spec, base, strict=a.strict)
    errs = [m for l, m in issues if l == "error"]
    warns = [m for l, m in issues if l == "warn"]
    for m in errs[:MAX_LINES]:
        print("ERROR", short(m))
    if len(errs) > MAX_LINES:
        print(f"... {len(errs) - MAX_LINES} more errors")
    for m in warns[:max(5, MAX_LINES - len(errs))]:
        print("WARN ", short(m))
    print(f"QA: {len(errs)} error(s), {len(warns)} warning(s)")
    if a.check or (errs and not a.force):
        return 1 if errs else 0

    out = Path(a.out) if a.out else Path(base)
    out.mkdir(parents=True, exist_ok=True)
    name = safe_name(spec["meta"].get("title", "Report"))
    docx = out / f"{name}.docx"
    exact = g.build_report(spec, base, str(docx), None, paginate=True)
    print(f"report: {docx.name} ({'exact page numbers' if exact else 'Word updates page numbers on opening'})")
    if not a.no_slides:
        import generate_defense_slides as s
        rc = s.main(["--input", a.input, "--output", str(out / f"{name}_{'Defense' if spec['mode'] == 'A' else 'Presentation'}.pptx"),
                     "--viva", str(out / f"{name}_Viva_Prep.docx"), "--skip-qa"])
        if rc:
            return rc
    if a.pdf:
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice:
            print("PDF skipped: LibreOffice not installed")
        else:
            with tempfile.TemporaryDirectory() as prof:
                subprocess.run([soffice, f"-env:UserInstallation=file://{prof}", "--headless", "--convert-to", "pdf",
                                "--outdir", str(out), str(docx)], capture_output=True, timeout=300)
            pdf = out / f"{name}.pdf"
            if pdf.exists():
                probs = layout_check(pdf, spec["meta"].get("footer_text") or g.FOOTER_DEFAULT)
                print(f"pdf: {pdf.name}; layout check: " + ("OK" if not probs else f"{len(probs)} problem(s)"))
                for p in probs[:10]:
                    print("LAYOUT", p)
            else:
                print("PDF conversion failed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
