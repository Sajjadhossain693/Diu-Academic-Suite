<div align="center">

<img src="assets/diu-logo.png" alt="Daffodil International University crest" width="110">

# DIU Academic Suite

**Submission-ready Daffodil International University (DIU) CSE reports, diagrams, defense slides and viva sheets, built by Claude from your real project facts.**

[![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/License-PolyForm%20Noncommercial%201.0.0-1A4799.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-52B548.svg)
![Claude Skill](https://img.shields.io/badge/Claude-Skill-1A4799.svg)
![Output](https://img.shields.io/badge/Output-.docx%20%7C%20.pptx%20%7C%20.png-52B548.svg)
![Version](https://img.shields.io/badge/version-1.5.0-1A4799.svg)

[Features](#features) · [Report modes](#report-modes) · [Diagrams](#diagram-gallery) · [Gap analysis](#feature-level-gap-analysis) · [Install](#installation) · [Usage](#usage) · [QA gate](#zero-error-qa-gate) · [FAQ](#faq) · [Disclaimer](#disclaimer)

</div>

> [!IMPORTANT]
> **Disclaimer: for educational purposes only.** DIU Academic Suite is a *helping tool*. It does not do a student's project, research or report for them. It formats, organises and checks the content the student provides and drafts supporting parts (diagrams, tables, structure) that the student must read, correct and own. The project, the code, the results and the final report remain the student's own work and responsibility. See the full [Disclaimer](#disclaimer).

---

## Overview

DIU Academic Suite is a [Claude Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) and a set of Python scripts. Give Claude your project idea, team details, screenshots and test results; it drafts the report in DIU's format, renders a full set of UML/DFD diagrams, checks everything with a strict QA gate, and produces:

| Output | Format |
|---|---|
| FYDP / thesis, major lab, mini lab, or industry activity report | `.docx` (Word) |
| Defense presentation, 12–15 slides with speaker notes | `.pptx` (PowerPoint) |
| Viva preparation sheet grounded in the report | `.docx` |
| Design diagrams and result charts | `.png` (220 dpi, print quality) |

<p align="center"><img src="docs/images/report-pages.png" alt="Cover, diagram page and DIU gap-analysis page of a generated report" width="900"></p>

## Features

- **Low token use:** the report is written once in compact Markdown (about half the size of JSON), one short template per mode replaces the long reference files, gap ratings come from the student's list or Claude's own product knowledge instead of web browsing, and `build.py` runs QA, report, slides, viva and a text-based PDF layout check in one command with short output, so a full report fits in a free-plan conversation.
- **Four report modes:** FYDP/thesis, major lab, mini lab and a new **Industry Activity Report** mode (one feature of a real tool explained in six chapters) whose cover and chapter plan follow the DIU sample.
- **14 generated diagram types** from plain JSON (no Graphviz, no drawing tool): context DFD, Level-1 DFD, use case, component, module graph, class, ERD, sequence, activity/workflow with swimlanes, state machine, validation gate (such as a PoA validity gate), research foundation, flowchart and data/analytics charts.
- **DIU-format gap analysis:** independent verification notes per competitor, only `Yes` / `No` / `Partial` ratings, green/red/amber cells as in the DIU sample, and a formal summary paragraph. The QA gate rejects `Not verified`, `Unknown` and `N/A`.
- **Correct DIU page layout:** no number on the cover, Roman numerals until Chapter 1, Arabic numerals after it, an italic `© Daffodil International University` footer on every other page, every major heading on a new page, tables that never split across pages, and no words broken inside table cells.
- **Zero-Error QA gate:** names, IDs, spelling, report-type leakage, template leftovers, cross-references, citations, test coverage, CEP/EA mapping, diagram coverage and an academic-tone lint, all checked before a single page is built.
- **Project evidence check (software and hardware):** `inventory.py` scans the student's code zip or folder without Claude reading every file and drafts the class diagram, ERD, module graph, hardware wiring diagram and components table. The QA gate checks that each report carries what DIU examiners expect: source code, running-app screenshots and code-based diagrams for software; circuit photos in several states, circuit diagram, firmware, control-app screenshots and components for hardware; work distribution and cost analysis for both. Missing photos become clearly marked `INSERT PHOTO / SCREENSHOT` frames, never generated images.
- **Course and program outcomes from the course code:** `course.py` maps a DIU course code (or title, since codes differ between batches) to its CO statements and CO-PO-Bloom-KP-CEP mapping. Mode C shows Table 1 (Course Outcome Statements), Table 2 (Mapping) and Table 3 (Program Outcome Statements, BAETE PO1-PO12 wording) with the 4.3.1-4.3.3 note; the QA gate requires a 4.3.1 justification for every mapped PO.
- **Horizontal CEP tables:** EP1-EP7, EA1-EA5 and K1-K8 mapping tables are laid out across the page with ticks, as in the DIU sample.
- **Code listings:** source code highlighted in colour (Java, Python, C/C++/Arduino, JS, PHP, SQL...), or an empty framed space when the student wants to paste code by hand.
- **Unique presentation decks:** lab and industry decks get a design of their own per team, so classmates with the same topic never hand in the same-looking slides; the FYDP defense deck keeps the DIU style.
- **Defense deck and viva sheet** from the same file, with text fitted to every box so nothing overlaps.
- **Honest by design:** no invented student IDs, results, chart data, competitor features or references. Missing evidence is flagged as `[Insert Measured Value]` or `[Citation Needed: ...]`.

## Report modes

| Mode | Report | Chapters | Front matter |
|:---:|---|:---:|---|
| **A** | FYDP / Thesis | 6 | Approval, Declaration, Acknowledgements, Abstract, TOC, LoF, LoT |
| **B** | Major Lab Project | 6 | Declaration, Acknowledgements, Abstract, TOC, LoF, LoT |
| **C** | Mini Lab Project | 5 | Declaration, Course & Program Outcome, TOC |
| **D** | Industry Activity Report (one feature of Git, Docker, React, Spring…) | 6 | Optional Acknowledgements and Abstract, TOC, LoF, LoT |

Full chapter specifications: [`references/diu-official-formats.md`](references/diu-official-formats.md).

### Page layout

| Rule | Implementation |
|---|---|
| Paper and margins | A4; 1.5 in left (binding), 1.0 in elsewhere |
| Type | Times New Roman 12 pt, justified, 1.5 spacing; headings 16/14/12 pt bold |
| Page numbers | None on the cover; `i, ii, iii` for front matter; `1, 2, 3` from Chapter 1 |
| Footer | *© Daffodil International University* (italic, left) and the page number (right), on every page except the cover |
| Major headings | Chapters, front-matter pages, contents lists and References each start on a new page |
| Tables | Kept whole on one page; header row repeats only for tables taller than a page |
| Captions | `Table X.Y: Title` above tables, `Figure X.Y: Title` below figures, numbered automatically |

## Diagram gallery

Every diagram below was generated by [`scripts/diagrams.py`](scripts/diagrams.py) from a few lines of JSON (example data: a Blood Bank System).

| Context Diagram (DFD Level 0) | Sequence Diagram |
|:---:|:---:|
| <img src="docs/images/context.png" width="420"> | <img src="docs/images/sequence.png" width="420"> |
| **Activity Diagram with Swimlanes** | **State Machine Diagram** |
| <img src="docs/images/activity.png" width="420"> | <img src="docs/images/state.png" width="260"> |
| **Component Diagram** | **Module Graph** |
| <img src="docs/images/component.png" width="420"> | <img src="docs/images/module.png" width="420"> |
| **Entity-Relationship Diagram** | **Class Diagram** |
| <img src="docs/images/erd.png" width="380"> | <img src="docs/images/class.png" width="360"> |
| **Use Case Diagram** | **Validation Gate (PoA validity gate)** |
| <img src="docs/images/usecase.png" width="420"> | <img src="docs/images/gate.png" width="360"> |
| **Research Foundation Diagram** | **Data & Analytics Graph** |
| <img src="docs/images/research.png" width="420"> | <img src="docs/images/chart.png" width="420"> |

A diagram block inside a report:

```json
{"type": "diagram", "id": "ctx", "title": "Context Diagram (DFD Level 0)",
 "diagram": {"kind": "context", "process": "Blood Bank System",
   "entities": [{"id": "req", "label": "Requester", "side": "left"},
                {"id": "adm", "label": "Admin", "side": "right"}],
   "stores": [{"id": "db", "label": "MySQL Database", "tag": "D1"}],
   "flows": [{"from": "req", "to": "P", "label": "blood request"},
             {"from": "P", "to": "req", "label": "request status"},
             {"from": "P", "to": "db", "label": "read / write"}]}}
```

The catalogue of kinds, and where each belongs in a DIU report, is in [`references/diagram-catalog.md`](references/diagram-catalog.md). Run `python scripts/diagrams.py --schema` for every field.

## Feature-level gap analysis

The gap table follows the DIU sample format and the rules in [`references/gap-analysis-method.md`](references/gap-analysis-method.md):

1. **Verification and justification notes:** one note per competitor explaining its ratings and the evidence used.
2. **Gap table:** `Features | App 1 … App 5 | Proposed System`, with green `Yes`, red `No` and amber `Partial` cells.
3. **Gap analysis summary:** a formal paragraph naming the gaps and how the proposed system closes them.

Tables are full size like the DIU sample (5 apps × 10–15 features; the gate rejects fewer than 5 features and warns below 10 for FYDP and major lab reports). On slides, every feature is shown, split over two slides when there are more than 8. The QA gate enforces the rules: only the three allowed ratings, no competitor rated `No` on every feature, at least one real gap, the proposed system rated `Yes` only for implemented features (or a justification), and a summary present.

## Installation

### Claude on the web or desktop

1. Download this repository and zip the `diu-academic-suite` folder (the zip must contain the folder with `SKILL.md` inside).
2. Open **Settings → Capabilities → Skills**, upload the zip and turn on **Code execution and file creation**.
3. Start a chat, attach your screenshots (or a sample report) and describe your project.

### Claude Code

```bash
mkdir -p ~/.claude/skills
```

```bash
cp -r diu-academic-suite ~/.claude/skills/
```

```bash
pip install python-docx python-pptx Pillow matplotlib pygments
```

Restart Claude Code and ask for a DIU report. The `.claude-plugin/plugin.json` manifest lets you share the folder as a plugin.

### Optional

[LibreOffice](https://www.libreoffice.org/) (`soffice`) and `pdftotext` (poppler-utils) give exact page numbers in the Table of Contents. Without them, Word asks to update fields when the file opens; choose **Yes**.

## Usage

### With Claude

> *Use diu-academic-suite. Industry activity report (Mode D) for Object Oriented Programming, instructor Md. Example Name, Lecturer. Team and IDs: … Feature: Git merge conflict resolution. Connect chapter 4 to abstraction, encapsulation, object relationships and polymorphism.*

Claude asks for everything missing in one message, copies the template for the mode, writes `report.md` once, fixes only the lines the QA gate names, runs one build command and lists anything you still need to verify.

### From the command line

```bash
cd diu-academic-suite
```

```bash
python scripts/md_report.py --template D > report.md
```

```bash
python scripts/build.py report.md --check
```

```bash
python scripts/build.py report.md --pdf
```

| Command | Purpose |
|---|---|
| `md_report.py --template A\|B\|C\|D` | Write the skeleton for a mode (same as `templates/mode-X.md`) |
| `inventory.py project.zip --drafts drafts.md` | Scan source code: languages, classes, tables, pins, parts, images, git authors, evidence checklist and ready-to-paste diagram/components blocks |
| `course.py CSE222 --title "..."` | Course code -> title, COs, CO-PO mapping and PO statements (JSON for the front matter) |
| `verify.py` | Check a copy against the official release hashes in `CHECKSUMS.sha256` |
| `build.py report.md --check` | QA gate only, short output |
| `build.py report.md [--pdf] [--strict] [--no-slides]` | Report, defense deck, viva sheet and optional PDF with layout check |
| `md_report.py old.json --from-json report.md` | Convert a JSON report to the Markdown format |
| `generate_diu_report.py --demo DIR --mode A\|B\|C\|D` | Build a fictional self-test report |
| `diagrams.py --schema` / `--examples DIR` | Diagram contract / one example of every kind |

The engines still accept JSON (`generate_diu_report.py -i report.json -o Report.docx`, `generate_defense_slides.py -i report.json -o Defense.pptx --viva Viva.docx`).

<p align="center"><img src="docs/images/defense-slides.png" alt="Generated defense slides" width="760"></p>

## Zero-Error QA gate

| Area | Checks |
|---|---|
| Identity | Student names and IDs consistent everywhere; supervisor spelling; exact "Daffodil International University" |
| Structure | Chapter count, required headings and tables per mode, chapter outlines, abstract of 100–300 words |
| Report type | No FYDP wording in lab or industry activity reports; no lab wording in an FYDP |
| Gap analysis | Yes/No/Partial only, per-app notes, no all-No competitor, a real gap, summary paragraph |
| Evidence | Valid, Invalid and Boundary tests; ✓ cells with rationale for EP/K/EA; charts state their data source |
| Figures and tables | Images exist, diagrams render, every item cross-referenced, uniform captions |
| Citations | Every `[n]` matches a reference; unsupported authority claims flagged |
| Writing | Stock AI words, em dashes, contractions, second person, filler phrases |

## Project structure

```text
diu-academic-suite/
├── SKILL.md                          # instructions Claude follows
├── README.md
├── LICENSE                           # PolyForm Noncommercial 1.0.0
├── NOTICE                            # author, repository, Required Notice
├── CHECKSUMS.sha256                  # SHA-256 of every file in the official release
├── FINGERPRINT.txt                   # release fingerprint (SHA-256 of CHECKSUMS.sha256)
├── .claude-plugin/plugin.json        # plugin manifest
├── assets/diu-logo.png               # crest for covers and slides
├── docs/images/                      # README gallery
├── templates/mode-A|B|C|D.md         # start here: one skeleton per report type
├── references/
│   ├── diu-official-formats.md       # layout and chapter specs (modes A-D)
│   ├── gap-analysis-method.md        # verification and rating method
│   ├── diagram-catalog.md            # diagram kinds and placement
│   └── academic-humanizer-rules.md   # formal academic prose rules
└── scripts/
    ├── build.py                      # one command: QA + report + slides + viva (+ PDF check)
    ├── inventory.py                  # code/hardware scan, evidence checklist, diagram drafts
    ├── course.py                     # course code -> COs, CO-PO mapping, PO statements
    ├── verify.py                     # release integrity check (SHA-256)
    ├── md_report.py                  # compact Markdown format, templates, JSON conversion
    ├── generate_diu_report.py        # report engine + QA gate
    ├── diagrams.py                   # JSON -> diagram / chart PNG
    └── generate_defense_slides.py    # JSON -> .pptx + viva .docx
```

## FAQ

**Does it work on the free plan?**
It is built to use few tokens: one template read, one write of the report, short QA output and no web browsing or page images by default. Long FYDP reports (8,000+ words) still take a large part of a free conversation, so give all facts in the first message and keep the competitor list ready.

**Can I follow my department's sample report?**
Yes. Upload it. Claude follows its cover wording (Mode D supports a custom report label, cover statement and collaborator heading) while keeping the DIU chapter plan and DIU's page-numbering, footer, heading and table rules.

**Can I use my own draw.io or Lucidchart diagrams?**
Yes. Add them as ordinary `figure` blocks. Generated diagrams are optional, but they give every report a consistent, legible style.

**Why does a table jump to the next page and leave space behind?**
DIU reports must not split a table across pages, so a table that does not fit moves whole to the next page. Only tables longer than a page break, and their header row repeats.

**Are the gap ratings and charts made up?**
No. To save tokens Claude rates competitors from its own product knowledge (or your list) without browsing, and marks the basis "confirm on the live sites"; check each cell before submission. Ratings come from the verification notes you confirm, and chart values must be your measured data. The QA gate blocks placeholders such as `Not verified` and data marked as illustrative (with `--strict`).

## Disclaimer

**Educational use only.** This project is provided to help students learn how a DIU academic report is structured and to save time on formatting. It is not a service that completes academic work.

- **A helping tool, not a full solution.** The suite does not build the project, run experiments, measure results, find real sources or write the student's understanding for them. It works only from the facts, code, screenshots and results the student supplies, and it marks anything missing (`[Citation Needed]`, `[Insert Measured Value]`, photo placeholders) instead of inventing it.
- **The student is responsible.** Every report must be read, checked and edited by the student before submission. Names, IDs, results, references, course outcomes and every generated diagram or table must be verified against the real project and the course outline.
- **Follow your university's rules.** Use this tool only as Daffodil International University and your course instructor permit. Follow DIU's policy on AI-assisted writing, declare AI assistance where required, and run the required similarity check. Submitting generated text as entirely your own work where that is not allowed is academic misconduct.
- **No guarantee.** The software is provided "as is", without warranty of any kind. The author is not responsible for grades, rejected submissions, academic penalties or any other consequence of its use.
- **Not affiliated with DIU.** This is an independent student project. It is not made, endorsed or maintained by Daffodil International University; the university name and crest are used only to reproduce its public report format.

## Responsible use

This tool formats and checks your own work. Verify every fact against your running application, collect the required signatures, follow DIU's policy on AI-assisted writing, and run the required similarity check before submission.

## Changelog

**1.5.0**
- Lab and industry presentation decks (modes B, C, D) no longer use the DIU template: each team gets its own palette, fonts, layouts, bullet style and heading wording, derived from the title, course and team IDs (12 palettes, 8 font pairs, 4 title, 4 content and 3 closing layouts). The FYDP defense deck (mode A) is unchanged.
- `course.py`: DIU course code or title to CO statements, CO-PO-Bloom-KP-CEP mapping and Program Outcome statements; Table 3 (Program Outcome Statements) added automatically; QA checks a 4.3.1 justification for every mapped PO.
- EP, EA and KP mapping tables are horizontal with ticks, as in the DIU sample.
- Supervisor name and designation in bold in the declaration; the QA gate blocks bracket notes such as `[Confirm ...]` on the cover and declaration, `course.py` asks for the course title instead of guessing, and lab reports (modes B and C) always get the COURSE & PROGRAM OUTCOME page, filled from the catalogue when the student has no course outline (CSE224 added: Digital Logic Design Lab, with the older Electronic Devices and Circuits mapping).
- Code blocks: `lang=` syntax highlighting, `title=` file label, `blank lines=N` empty space for hand-pasted code; the intake asks whether the student gives the code, Claude writes it, or a blank space is left.
- License changed from MIT to PolyForm Noncommercial 1.0.0 (free for students and teachers, not for sale); `NOTICE` and a `Required Notice:` line in every file.
- Author and official repository shown in the skill description, the SKILL.md header, every build and Claude's delivery message; an encoded, hash-checked author signature inside every script (a single file taken alone still names its author and prints a notice when the signature is changed); `CHECKSUMS.sha256` and `verify.py` for release integrity.

**1.4.0**
- Evidence check for software and hardware lab reports (`meta.project_type`): code snippet, running-app screenshots, code-based diagrams, circuit photos per state, circuit diagram, components table, control-app screenshots, work distribution and cost analysis.
- `inventory.py`: scans a project zip or folder (Java, Python, JS/TS, C/C++/Arduino, PHP, Dart, SQL) and drafts class diagram, ERD, module graph, wiring diagram and components table, so Claude never reads the whole codebase.
- Placeholder figures `![Title](?){#id hint="..."}` render as marked frames, are listed by the QA gate and skipped in slides.
- C/assembly and hardware projects get flowchart, context and wiring diagrams instead of UML class diagrams.
- Mode C prefilled with the DIU OOP lab CO1-CO4 statements and the CO-PO-Bloom-KP-CEP mapping; templates carry a code and screenshot evidence block.

**1.3.0**
- Low-token workflow: compact Markdown report format (`md_report.py`), one template per mode (`templates/`), single build command with short output (`build.py`), text-based PDF layout check instead of page images, and gap analysis without web browsing by default.
- SKILL.md shortened and reorganised around a token budget.

**1.2.0**
- Mode D is now the **Industry Activity Report** (replaces the flexible project report): DIU cover, fixed six-chapter plan, depth checks (2,000+ words, 60+ words per section, 3+ references), a full demo, a 14-slide plan and chapter-based viva questions.
- Gap analysis tables sized like the DIU sample (10–15 features); every feature shown on slides.
- Diagrams: loop-back arrows in flowcharts now run outside the boxes instead of off the image.
- QA: command-line flags such as `--no-cache` are no longer flagged as dashes.

**1.1.0**
- Mode D: flexible project report (replaced in 1.2.0).
- `diagrams.py`: 14 diagram and chart types, rendered at print size.
- `gap_analysis` block: verification notes, Yes/No/Partial ratings in DIU colours, summary paragraph and new QA rules.
- Layout: italic `© Daffodil International University` footer, direct page breaks for every major heading, tables kept whole, font-aware column widths, vertical CEP mapping tables.
- Slides: text sized to fit every box; DIU-coloured gap slide; Mode D slide plan and viva sheet.
- Fix: images were skipped when the JSON path was relative.

**1.0.0**: first release (modes A–C, QA gate, defense deck, viva sheet).

## License

[PolyForm Noncommercial License 1.0.0](LICENSE). Copyright (c) 2026 [sajjadhossain693](https://github.com/Sajjadhossain693).

Free for students, teachers and any other noncommercial use. Selling the skill, or running a paid report-writing service with it, is not permitted. Every copy must keep [`NOTICE`](NOTICE), [`LICENSE`](LICENSE) and every `Required Notice:` line.
Official repository: <https://github.com/Sajjadhossain693/Diu-Academic-Suite>

Release integrity: every file of the official release is listed with its SHA-256 hash in [`CHECKSUMS.sha256`](CHECKSUMS.sha256). The release fingerprint (SHA-256 of that list) is in [`FINGERPRINT.txt`](FINGERPRINT.txt) and is regenerated with every release. Run `python scripts/verify.py` to see whether a copy is the original release or has been changed.
