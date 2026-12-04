---
name: diu-academic-suite
description: Generates error-free Daffodil International University (DIU) academic reports for CSE students: FYDP/thesis reports (6 chapters), major lab project reports (6 chapters) and mini lab project reports (5 chapters) as .docx, plus a 12-15 slide defense deck (.pptx) and a Viva Q&A prep sheet. Use whenever a DIU student asks for a project report, FYDP, thesis, lab report, mini project report, declaration or cover page, defense slides, or viva preparation, or uploads project screenshots/diagrams to be placed into a report.
license: MIT
---

# DIU Academic Suite

Turns minimal student input into a submission-ready DIU report, defense deck and viva sheet. Content is drafted by Claude from the student's real project facts; the scripts handle layout, numbering, cross-references and the QA gate.

Files in this skill
* `references/diu-official-formats.md`: chapter-by-chapter specs for the three report modes. Read it before drafting.
* `references/academic-humanizer-rules.md`: prose rules. Read it before drafting.
* `scripts/generate_diu_report.py`: JSON to `.docx`, with the QA gate (`--check-only`, `--autofix`, `--strict`, `--schema`, `--demo DIR --mode A|B|C`).
* `scripts/generate_defense_slides.py`: same JSON to `.pptx` (and `--viva file.docx`).
* `assets/diu-logo.png`: official crest used on covers and slides.

Dependencies: `pip install python-docx python-pptx Pillow`. Optional: LibreOffice and `pdftotext` give exact page numbers in the contents lists (otherwise Word updates them on opening).

## 1. Smart intake

Collect: project idea and tech stack (with versions), report type, course code and title (lab modes), supervisor name and designation, co-supervisor (FYDP only, if any), team names and student IDs exactly as the student writes them, submission date, presentation date (FYDP), and project screenshots or diagrams.

Report type mapping: FYDP, thesis or Phase-1 progress report = Mode A. Lab project with full 6 chapters = Mode B. Mini lab project (CSE222, CSE213 style) = Mode C. If the type is unclear, ask.

If essential metadata is missing (course code, report mode, supervisor designation, presentation date, or which image belongs to which feature), ask at most 3 to 5 short questions in one message, then proceed. Never invent student IDs, metrics, test results, dates or references. Copy names and IDs character for character; never "correct" a spelling the student supplied, but ask when two spellings of one person disagree.

## 2. Analyse the images

Open every uploaded image. For each, record: what it shows, visible text (labels, versions, validation hints such as "min 6 characters", framework names), and the chapter it belongs in using the routing table in `references/diu-official-formats.md` section 5. Architecture, UML, DFD and flow diagrams go to the design section; login, dashboards, outputs and test runs go to Results and Discussion. Keep a short ledger of visible facts and make the prose and test table agree with it. If a screenshot contradicts what the student says (for example password length, framework version), state the screenshot value and ask the student to confirm.

## 3. Draft the content as JSON

Run `python scripts/generate_diu_report.py --schema` for the exact contract. Write one JSON file (`report.json`) with `mode`, `meta`, `front`, `chapters`, `references`, and copy the images beside it. Rules:

* Chapters, section numbers and required tables follow the mode exactly (see the formats reference). Every chapter has a 1-2 sentence `outline`.
* Refer to figures and tables only with `{fig:id}` and `{tab:id}`. The generator assigns `Figure X.Y` / `Table X.Y` numbers, so references can never drift. Introduce each figure in the paragraph before it and describe what is visibly in it.
* Tables carry a `kind` (`literature`, `gap`, `fr`, `nfr`, `test`, `budget`, `team`, `po`) so QA can verify them. EP, K and EA mappings use `check_table` with `checked` codes and one rationale paragraph per checked code starting with the code (for example `EP2 (Range of Conflicting Requirements): ...`). Task allocation uses a `gantt` block with owners.
* Gap table: the last column is the proposed system and shows `Yes` for every feature the project actually implements.
* Test table: real Valid, Invalid and Boundary cases from the student's testing, with real actual outputs and Pass/Fail. If the student has no results, ask for them or record `[Insert Measured Value]`; never fabricate.
* References: only entries the student supplied (formatted as IEEE) or `[Citation Needed: verify real IEEE source on <topic>]`. Never invent authors, titles, venues or DOIs.
* Lab modes: say "lab project", never "Final Year Design Project (FYDP)". Mode A never says "lab project".
* Draft technical chapters first, then Chapter 1, the abstract and the conclusion, so objectives, results and limitations agree.

## 4. Academic humanizer pass (formal, not casual)

Before writing the JSON to disk, rewrite all prose under `references/academic-humanizer-rules.md`: formal third person (`we` or passive), no contractions, no `you/your`, no slang; remove "not X, but Y" staging, dramatic closers, forced triads, em and en dashes (en dash only in ranges like `2023–2026`, `pp. 12–18`), trailing `-ing` filler, repetitive bold-label bullets, hype adjectives, vague authority and chatbot residue; avoid the stock words listed in the rules. Vary sentence length. Ground every claim in the student's code, architecture, tests and real limitations. Keep numbers, citations, identifiers and cross-references untouched.

## 5. Zero-Error QA gate (mandatory before delivery)

1. Run `python scripts/generate_diu_report.py --input report.json --check-only`. Fix every ERROR in the JSON (re-run `--autofix` only for dash and `Fig` fixes) until it reports 0 errors. The gate checks:
   * names, IDs, supervisor and exact "Daffodil International University" spelling across all text;
   * report-type leakage; template leftovers and instruction text;
   * required headings, tables, chapter outlines, abstract length (100-300 words, one paragraph);
   * gap-table Yes marks, ✓ cells for every EP/K/EA code with matching rationale, Valid/Invalid/Boundary tests;
   * every figure/table cross-referenced; citations match the reference list; uniform `Figure`/`Table` captions;
   * humanizer lint (stock words, dashes, contractions, second person, weak authority).
2. Do the checks the script cannot: compare screenshot facts (versions, frameworks, validation rules, labels) with the prose and test table from your image ledger; confirm each diagram matches the described design.
3. Build: `python scripts/generate_diu_report.py --input report.json --output <Title>.docx`. Warnings about `[Citation Needed]` and `[Insert Measured Value]` must be listed to the student as items to resolve; use `--strict` to make them blocking.
4. Render the result (LibreOffice to PDF, then view pages) and check the cover fits one page, tables fit the margins, figures sit with their captions, and the contents lists show page numbers. Fix and rebuild if not.

## 6. Defense deck and viva sheet

After the report passes QA, run:

`python scripts/generate_defense_slides.py --input report.json --output <Title>_Defense.pptx --viva <Title>_Viva_Prep.docx`

The deck has 12-15 slides (title and team, outline, problem, objectives, literature and gap, architecture, methodology and design models, tech stack, 1-3 screenshot slides, testing and results, standards and CEP/EA, limitations and future work, conclusion and Q&A) with speaker notes taken from the report. The viva sheet is grounded in the report: overview, architecture and OOP, implementation and testing, limitations, CEP/EA and ethics, and team contribution. Add project-specific questions through `defense.viva` in the JSON (technical, OOP/architecture, limitation, CEP/EA questions an examiner would ask, each with an answer taken from the student's own work). Render the deck to images and check for overflow before delivering.

## 7. Delivery

Give the student the `.docx`, `.pptx` and viva `.docx`, plus a short list of: unresolved flags, facts to verify against the running application, and signatures still needed (supervisor, examiners). Remind the student to follow DIU's rules on AI-assisted writing and similarity checks, and to press F9 (Update Field) in Word after any final edit so the contents lists refresh.

## Hard rules

* Never fabricate IDs, names, metrics, test results, citations or screenshots.
* Never leave placeholder instructions, report-type leakage, or `Error! Bookmark not defined` in any output.
* The skill files carry no third-party credits; copyright and MIT license belong to `sajjadhossain693`.
