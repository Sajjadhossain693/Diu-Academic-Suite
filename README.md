# DIU Academic Suite

A Claude Skill for students of Daffodil International University (DIU), Bangladesh. It turns a project idea, team details and screenshots into:

* a formatted report in `.docx`: FYDP / thesis (6 chapters), major lab project (6 chapters) or mini lab project (5 chapters);
* a 12–15 slide defense presentation in `.pptx` with speaker notes;
* a Viva Q&A preparation sheet in `.docx`.

Every report passes a QA gate before it is built: consistent names and IDs, exact university spelling, no report-type leakage, no template leftovers, numbered figures and tables that are cross-referenced, complete EP/K/EA check marks, and no invented citations.

## What to give Claude

1. Project idea and tech stack (with versions).
2. Report type: FYDP/thesis, major lab project or mini lab project.
3. Course code and title (lab projects), supervisor name and designation, co-supervisor if any.
4. Team member names and student IDs exactly as they should print.
5. Screenshots and diagrams (architecture, UML, DFD, UI, outputs).
6. Real test results and any references you want cited. Claude never invents these; missing items appear as `[Citation Needed: ...]` or `[Insert Measured Value]`.

Example prompt: *"Use diu-academic-suite. Mini lab project for CSE222, supervisor Md. Example Name (Lecturer). Team and IDs: ... Project: a Java Swing queue manager. Screenshots attached."*

## Install

### Claude on the web or desktop

1. Download this folder and zip it so the zip contains the `diu-academic-suite` folder with `SKILL.md` inside.
2. Open **Settings → Capabilities → Skills** and upload the zip. Turn on **Code execution and file creation**.
3. Start a chat, attach your screenshots and write your request.

### Claude Code

```bash
mkdir -p ~/.claude/skills
cp -r diu-academic-suite ~/.claude/skills/
pip install python-docx python-pptx Pillow
```

Restart Claude Code and ask for a DIU report. The `.claude-plugin/plugin.json` manifest is included for sharing the folder as a plugin.

## Running the scripts yourself

```bash
cd diu-academic-suite/scripts
python generate_diu_report.py --schema                         # print the JSON contract
python generate_diu_report.py --demo ../demo --mode C          # self-test with fictional data (modes A, B, C)
python generate_diu_report.py -i report.json --check-only      # QA gate only
python generate_diu_report.py -i report.json -o Report.docx    # build
python generate_defense_slides.py -i report.json -o Defense.pptx --viva Viva.docx
```

Page numbers in the contents lists are exact when LibreOffice (`soffice`) and `pdftotext` are installed. Otherwise Word offers to update fields when you open the file; choose **Yes**. After any edit, press `Ctrl+A`, then `F9`.

## Page format produced

A4; margins 1.5 in left and 1.0 in elsewhere; Times New Roman 12 pt, justified, 1.5 spacing; chapter headings 16 pt, sections 14 pt, sub-sections 12 pt, all bold; Roman page numbers for front matter and Arabic from Chapter 1; footer `Daffodil International University` with the page number; figures centered at up to 5.5 in with `Figure X.Y: Title` below; tables with `Table X.Y: Title` above.

## Before you submit

* Resolve every `[Citation Needed: ...]` and `[Insert Measured Value]` with real sources and measurements.
* Check that screenshots match the text (versions, labels, validation rules) and that every member can explain the code they own.
* Collect the required signatures (supervisor, examiners).
* Follow DIU's policy on AI-assisted writing and run the required similarity check.

## License

MIT. Copyright (c) 2026 sajjadhossain693 (https://github.com/sajjadhossain693). See `LICENSE`.
