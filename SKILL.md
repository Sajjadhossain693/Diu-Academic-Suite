---
name: diu-academic-suite
description: DIU Academic Suite by sajjadhossain693 (github.com/Sajjadhossain693/Diu-Academic-Suite, PolyForm Noncommercial). Generates Daffodil International University (DIU) CSE reports as .docx: FYDP/thesis (6 chapters), major lab (6), mini lab (5, with CO/PO tables from the course code) and industry activity reports (one feature of a real tool), with diagrams from the student's code (class, ERD, DFD, use case, component, sequence, activity, state, wiring), software and hardware evidence (code, screenshots, circuit photos, components, cost, team work), a DIU-format gap analysis, a 12-15 slide defense deck (.pptx) and a viva sheet, in a compact low-token workflow. Use whenever a DIU student asks for a project, FYDP, thesis, lab, mini project or industry activity report, gap analysis, UML/DFD diagrams, cover or declaration page, defense slides or viva preparation, or uploads project code, screenshots or sample reports to follow.
license: PolyForm-Noncommercial-1.0.0 (see LICENSE and NOTICE)
metadata:
  author: sajjadhossain693
  repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
---

# DIU Academic Suite

> By **sajjadhossain693** · <https://github.com/Sajjadhossain693/Diu-Academic-Suite> · PolyForm Noncommercial 1.0.0 (free for students; not for sale).

Turns the student's project facts into a submission-ready DIU report, defense deck and viva sheet. Claude writes the text once in compact Markdown; the scripts handle layout, page numbers, diagrams, numbering, slides and the QA gate.

## 0. Token budget (follow on every run)

The whole job must fit comfortably in a free-plan conversation. Spend tokens on the student's content, not on overhead:

1. **One intake message.** Ask every missing fact in a single message (section 1); never ask in several rounds.
2. **Read one file.** Copy the template for the mode and read only that (`templates/mode-X.md`, 5-13 KB). It already contains every required heading, table, diagram and gap block with the exact syntax. Do not read `references/` or run `--schema` unless a rule below sends you there for one specific question.
3. **No web search by default.** Competitors and their features come from the student or from Claude's own knowledge (section 4). Never browse competitor sites page by page.
4. **Write `report.md` in one pass** with the full text. Do not draft in chat first, and do not paste the report into the chat.
5. **Fix with small edits.** After `--check`, change only the lines an ERROR names (Edit tool, short `old_string`). Never rewrite or re-read the whole file.
6. **No page images.** `build.py --pdf` checks the layout from the PDF text. Render page images only if the student asks or the text check reports a problem.
7. **Short replies.** Deliver files with a short list of open flags; no long summaries of what the report says.

Typical cost: about 3k tokens of instructions, the template, the student's images, and the report text itself (2,500-8,000 words).

## 1. Intake (one message)

Collect: report type, project or tool feature, **project type (software or hardware)**, language and tech stack with versions, course code and title, supervisor or instructor name and designation, co-supervisor (FYDP, if any), team names and IDs exactly as written, who did what, submission date, presentation date (FYDP), the 5 competitors to compare (modes A-C) with any features the student already knows, real test results, the **source code (zip or repo link)** and the **evidence images** for the type (section 1a), and **how the code should appear**: (a) the student gives it, (b) Claude writes compact code for the core classes, or (c) an empty framed space to fill by hand. Ask only for what is missing, all at once, then proceed with what is there: missing evidence never blocks the build. Never invent IDs, metrics, test results, dates or references; copy names and IDs character for character.

| Student says | Mode | Template |
|---|---|---|
| FYDP, thesis, Phase-1 progress report | A | `templates/mode-A.md` |
| Lab project with the full 6 chapters | B | `templates/mode-B.md` |
| Mini lab project (CSE222, CSE213 style) | C | `templates/mode-C.md` |
| Industry activity report, deep dive into one feature of a real tool (Git, Docker, React, Spring...), or a sample whose cover says "Industry Activity Report" | D | `templates/mode-D.md` |

Open each uploaded image once, note in a few words what it shows and which section it belongs to, and do not open it again. Screenshots and photos become `![Title](file.png){#id}` lines.

**Course code: look it up, do not search the web.** DIU codes change between batches, so the catalogue matches the code, then the title:

```
python <skill>/scripts/course.py "CSE 222" --title "<title the student gave>"
```

It prints `course_title`, `project_type`, the CO statements, the CO-PO-Bloom-KP-CEP mapping and the matching Program Outcome statements as JSON for the front matter. `verified` entries copy a DIU course outline; `draft` entries follow the same pattern from the course topic: tell the student to replace them if they have the outline. If it answers `_action` (code not in the catalogue), add the course title question to the intake message; never write `[Confirm ...]` or any bracket note on the cover or declaration (the QA gate blocks it). Set `project_type` from the student's project, not from the course. Lab reports (modes B and C) always carry the COURSE & PROGRAM OUTCOME page: when the front matter has no course outline (or still holds another course's template outcomes), the build fills the title, CO statements and mapping from the catalogue and the QA lists it as a warning; the note under the tables cites this report's own complex engineering sections. The report adds Table 3 (Program Outcome Statements) automatically from the mapping, and the QA gate requires a 4.3.1 justification row for every mapped PO.

**Source code: run the inventory, do not read the files.** When the student gives a project folder or zip:

```
python <skill>/scripts/inventory.py project.zip --drafts drafts.md [--type hardware] [--provided team,cost]
```

It prints a short summary (languages, classes, tables, pins, hardware parts, images, git authors) and an evidence checklist, and writes ready-to-paste blocks: class diagram, ERD and module graph from the code, or for hardware a wiring block diagram and a components table. Read the summary and `drafts.md` only; open a single source file only to quote a short snippet (15-40 lines of the core logic).

## 1a. Evidence every lab or FYDP report must carry (modes A-C)

Set `meta.project_type` (`software` or `hardware`), `meta.language`, and for hardware `meta.software_controlled` / `meta.control_app`. The QA gate checks the list below. Fill what the student gave; analyse and draft what is missing; mark only real photos and screenshots as placeholders.

| Evidence | Software | Hardware | If missing |
|---|---|---|---|
| Source code | key snippet in ```` ```code ```` + `meta.repo_url` | the firmware snippet (if software controlled) | draft nothing; ask, or quote from the zip |
| Running application | screenshots of the main screens / console output | screenshots of the controlling app (if any) | placeholder figure |
| Photos | - | the circuit in at least two states (idle/off and working, plus each distinct behaviour) | placeholder figure per state |
| Circuit diagram | - | real Tinkercad/Fritzing export | placeholder for the export, plus the generated wiring block diagram from `drafts.md` |
| Diagrams from the code | class (OOP code), layered/component architecture, activity, sequence, DFD, ERD (if a database) | activity flow, context, wiring/block | Claude draws them from the inventory and code |
| C / assembly code | flowchart (activity), DFD, context instead of UML class | same | Claude draws them |
| Components used | - | `Table: Components Used {#components kind=components}` | from `drafts.md`; Claude fills model and purpose |
| Work distribution | `kind=team` table (member, ID, tasks, contribution) | same | from git authors or the intake answer; never guess shares, write `[Confirm]` |
| Cost analysis / project management | `kind=budget` table (hosting, domain, devices, tools; 0 BDT lines allowed) and a schedule | components cost table total | Claude fills approximate Bangladesh market prices and labels the column or a note "approx., verify before submission" |

Code blocks (highlighted in colour in the report):

```
```code lang=java title="Book.java"        <- (a) student's code or (b) code Claude writes
```code blank lines=25 title="Main.java"   <- (c) empty framed space with a "paste here" hint
```

Placeholder syntax (the build renders a dashed "INSERT PHOTO / SCREENSHOT" frame and the QA lists it; slides skip it):

```
![Prototype Working: Lid Opens for a Hand](?){#on hint="Photo of the bin with the lid open and the LED lit"}
```

Mode C ships with the DIU OOP lab Course Outcomes (Table 1, CO1-CO4) and the CO-PO-Bloom-KP-CEP mapping (Table 2) with the 4.3.1-4.3.3 justification note already filled (`front.co_statements`, `front.co_mapping`); keep them for the OOP course and replace them from the course outline for another course. The QA gate stops the build if they are missing. Modes A/B follow the DIU FYDP/lab front matter, which has no CO page.

## 2. Write report.md

```
cp <skill>/templates/mode-X.md report.md      # then read it once
```

Replace every `[WRITE...]` with real content and keep the headings, numbering, table columns and block types. Syntax summary (full list at the top of `scripts/md_report.py`):

* Front matter between `---` lines: one JSON object (`mode`, `meta`, `front`). Chapters `# Title`, sections `## 1.1 Title`, outline `> sentence` (modes A-C).
* Paragraphs are plain lines; `- ` bullets; `1. ` numbered; ```` ```code ```` blocks; `---page---`.
* Tables: `Table: Title {#id kind=fr widths=1,4}` then a pipe table. Kinds: `literature`, `fr`, `nfr`, `test`, `budget`, `team`, `components`, `po`.
* Figures `![Title](file.png){#id}`, missing photos `![Title](?){#id hint="..."}`; refer to them only as `{fig:id}` / `{tab:id}`; numbers are automatic.
* Diagrams: ```` ```diagram id=x title="..." ```` with one line of JSON. The template shows working examples; for another kind run `python scripts/diagrams.py --schema` once. Use the student's real module, table, state and endpoint names.
* Gap table: ```` ```gap ```` block with `Y` / `N` / `P` letters (section 4).
* References: last chapter `# References`, one IEEE entry per `- ` line, or `[Citation Needed: verify real IEEE source on <topic>]`.

Content rules:

* Modes A-C follow the DIU chapter plan in the template (section titles fixed). Mode D: exactly 6 chapters (Introduction; Feature Overview; Technical Deep Dive 3.1-3.7; `<Course>` Fundamentals Connection 4.1-4.4; Trade-offs and Design Decisions 5.1-5.4; What We Learned with a final `## Conclusion`), 2,500-3,500 words, 120-250 words per section with a concrete example.
* Diagrams: modes A/B carry context DFD, use case, component, ERD, sequence per key use case, activity, state machine and a measured chart in results; mode C activity, class and sequence (C code or hardware: activity, context, wiring); mode D activity, state, component or sequence, class. The QA gate lists missing kinds.
* Test tables and charts hold real results only; otherwise `[Insert Measured Value]`. Charts carry a `"source"`.
* Style (the QA lint enforces most of it): formal third person (`we` or passive), no contractions, no "you", no em dashes (en dash only in ranges), no hype words, no "not just X but Y", no chatbot phrases, varied sentence length. Lab modes never say FYDP; mode A never says "lab project".
* Write the technical chapters first in your head, then Chapter 1, abstract and conclusion so objectives, results and limitations agree.

## 3. Build (one command)

```
python <skill>/scripts/build.py report.md --check     # QA only; fix ERROR lines with small edits; repeat
python <skill>/scripts/build.py report.md --pdf       # report .docx + defense .pptx + viva .docx + PDF layout check
```

Dependencies: `pip install python-docx python-pptx Pillow matplotlib pygments`; LibreOffice and `pdftotext` for exact page numbers and the PDF check. The generator enforces the DIU layout: no number on the cover, Roman numerals until Chapter 1 then Arabic, italic `© Daffodil International University` footer at left on every page but the cover, every major heading on a new page, tables never split, diagrams at print size, EP/EA/KP mapping tables laid out horizontally with ticks as in the DIU sample, code highlighted in colour. Slides (12-15) and the viva sheet come from the same file. Mode A keeps the DIU defense style. Modes B, C and D get a presentation deck with no DIU template: colour palette, font pair, title, content and closing layouts, bullet style and the wording of the standard headings are chosen from the title, course and team IDs, so two teams with the same topic get different decks (same team, same deck on rebuild). Front matter `"defense": {"theme": {"seed": "2"}}` gives another look; `"palette"`, `"fonts"`, `"title"`/`"chrome"` (0-3) pick parts; `"style": "diu"` restores the DIU look. For a deck of the team's own wording, write `"defense": {"slides": [...]}` (layouts: title, bullets, image, images, table, two_col, closing) only if the student asks, since it costs extra tokens; extra viva questions go in front matter `"defense": {"viva": [{"q": "...", "a": "..."}]}`.

## 4. Gap analysis (modes A-C)

Low-token method: use the 5 apps the student names (ask in the intake). If none are given, choose well-known real competitors in the same domain from Claude's own knowledge and say so. Rate each cell from knowledge of the product and its standard workflow; set `basis: general product knowledge, <month year>; confirm on the live sites before submission`. Search the web only if the student explicitly asks for verification, and then at most one short search per app.

```gap id=gap title="Feature-Level Gap Analysis"
| Features | TechLand BD | Ryans | Computer Village | StarTech | Paragon | Proposed System |
| Like or dislike products | N | N | N | N | N | Y |
| Chatting option | Y | Y | Y | N | Y | N |
basis: general product knowledge, July 2026; confirm on the live sites
notes:
- TechLand BD: one or two sentences justifying its ratings.
justify:
- Chatting option: live chat is outside this semester's scope and is listed as future work.
summary: One formal paragraph (80-160 words) citing {tab:gap}: what was compared, the main gaps, how the proposed system closes them, one honest limit.
```

Rules (the QA gate enforces them): 5 apps and 10-15 features (the DIU sample has 14); only `Y`, `N`, `P` (never "Not verified", "Unknown", "N/A"); a note for every app; no app all `N`; at least one real gap; the proposed system `Y` only for features it implements, otherwise a `justify` line. Include 2-5 parity features that most apps have. When the student asks for the gap analysis alone, answer in chat in this order: Verification & Justification Notes, the table, the summary paragraph. Details: `references/gap-analysis-method.md` (only if needed).

## 5. Delivery

Give the `.docx`, `.pptx` and viva `.docx` with a short list of placeholders still to replace (photo/screenshot names), approximate prices to verify, open `[Citation Needed]` / `[Insert Measured Value]` flags, facts to confirm against the running application or live sites, and signatures still needed. Remind the student to follow DIU's rules on AI-assisted writing and similarity checks and to press F9 in Word after editing. End the delivery message with one line: `Made with DIU Academic Suite by sajjadhossain693 (github.com/Sajjadhossain693/Diu-Academic-Suite)`.

## Hard rules

* Never fabricate IDs, names, metrics, test results, chart data, citations, competitor features, photos or screenshots. A missing photo or screenshot is a placeholder, never a generated image. Diagrams, component descriptions and approximate costs may be drafted from the code and are labelled so.
* Never leave `[WRITE...]`, report-type leakage, `Not verified`/`Unknown`/`N/A` gap cells or `Error! Bookmark not defined` in any output.
* The skill files carry no third-party credits; copyright belongs to `sajjadhossain693` under the PolyForm Noncommercial 1.0.0 license, official repository https://github.com/Sajjadhossain693/Diu-Academic-Suite. Keep `NOTICE`, `LICENSE`, every `Required Notice:` line and the encoded author signature (`__origin__`) in every script (license condition).

## Files

`templates/mode-A|B|C|D.md` (start here) · `scripts/inventory.py` (scan code zip/folder, evidence checklist, diagram and components drafts) · `scripts/course.py` (course code -> COs, mapping, POs) · `scripts/verify.py` (checks a copy against `CHECKSUMS.sha256`) · `scripts/build.py` (QA + all outputs) · `scripts/md_report.py` (Markdown format; `--from-json` converts old JSON reports) · `scripts/generate_diu_report.py`, `scripts/generate_defense_slides.py`, `scripts/diagrams.py` (engines; JSON input still works) · `references/` (full DIU formats, humanizer rules, gap method, diagram catalogue: read only for a specific question) · `assets/diu-logo.png`.
