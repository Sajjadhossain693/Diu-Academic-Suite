# DIU Official Report Formats

Chapter-by-chapter structure for the four Daffodil International University (DIU) CSE report formats. The student's own department template always overrides this file.

## 1. Global layout (all modes)

| Item | Rule |
|---|---|
| Paper and margins | A4; left 1.5 in (binding), top, right, bottom 1.0 in |
| Font | Times New Roman; Consolas only for code and file paths |
| Body | 12 pt, justified, 1.5 line spacing |
| Headings | Chapter label and title 16 pt bold; section (1.1) 14 pt bold; sub-section (1.1.1) 12 pt bold |
| Tables and captions | 10–11 pt; `Table X.Y: Title` above the table; `Figure X.Y: Title` below the figure |
| Footer | `© Daffodil International University` in italic at left, page number at right, on every page except the cover (override with `meta.footer_text`) |
| Page numbers | Every page except the cover. Lower-case Roman (i, ii, iii) from the first page after the cover until the chapters start; Arabic (1, 2, 3) from Chapter 1 |
| Major headings | Every chapter, front-matter heading (Approval, Declaration, Acknowledgements, Abstract, Course & Program Outcome), Table of Contents, List of Figures, List of Tables and References starts on a new page. `meta.h2_new_page: true` also starts every numbered section on a new page |
| Tables | Never split across pages: rows cannot break and each row is kept with the next, so a table moves whole to the next page. Only a table taller than a page (more than about 26 rows) may break, and its header row repeats. Column widths are computed from the longest word so no word breaks inside a cell |
| Chapter opening | Every chapter starts with a 1–2 sentence outline before section X.1 (not used in Mode D) |
| Citations | IEEE numeric: `[1]`, `[2], [5]`, `[5]–[8]`; reference list ordered by first citation |
| Figures | Centered, maximum width 5.5 in, aspect ratio preserved, cited in prose before they appear |

## 2. Mode A: FYDP / Thesis (6 chapters)

**Front matter**

1. Cover (unnumbered): title; `By` with each student name and ID; `FINAL YEAR DESIGN PROJECT REPORT`; partial-fulfillment statement for the B.Sc. in Computer Science and Engineering; `Supervised by` (name, designation, department, university); `Co-Supervised by` only if a co-supervisor exists; DIU crest; `DAFFODIL INTERNATIONAL UNIVERSITY`, `Dhaka, Bangladesh`, date.
2. Approval (i): acceptance statement with title, student names and presentation date; Board of Examiners grid (Board Chairman, Internal Examiner 1, Internal Examiner 2, External Examiner).
3. Declaration (ii): originality statement; signature blocks for Supervised by, Co-Supervised by (if any), Submitted by.
4. Acknowledgements (iii): Almighty, supervisor, Head of CSE, faculty and staff, course-mates, parents.
5. Abstract (iv): one paragraph, 100–300 words, covering problem, method, results and implication; no citations or figure references.
6. Table of Contents, List of Figures, List of Tables.

**Chapters**

| Ch | Title | Required sections |
|---|---|---|
| 1 | Introduction | 1.1 Introduction · 1.2 Motivation · 1.3 Objectives · 1.4 Methodology · 1.5 Project Outcome · 1.6 Organization of the Report |
| 2 | Background | 2.1 Introduction · 2.2 Literature Review (Table 2.1, at least 10 verified studies: Author(s) \| Year \| Title \| Methodology \| Key Findings) · 2.2.1 Similar Applications (at least 5) · 2.3 Gap Analysis (Table 2.2: Features \| App 1..5 \| Proposed System) · 2.4 Summary |
| 3 | Research Methodology | 3.1 Requirement Analysis & Design Specification (3.1.1 Overview · 3.1.2 System Design with architecture and UML · 3.1.3 Functional and Nonfunctional Requirements, Tables 3.1 and 3.2 · 3.1.4 Data Flow Diagram · 3.1.5 UI Design) · 3.2 Detailed Methodology and Design (alternatives compared, selection justified) · 3.3 Project Plan · 3.4 Task Allocation (weekly Gantt table with owners) · 3.5 Summary |
| 4 | Implementation and Results | 4.1 Environment Setup · 4.2 Testing and Evaluation (Table 4.1: Test ID \| Type \| Input/Action \| Expected Output \| Actual Output \| Result, with Valid, Invalid and Boundary cases) · 4.3 Results and Discussion (one numbered sub-section per screen, each with its screenshot) · 4.4 Summary |
| 5 | Engineering Standards and Design Challenges | 5.1 Compliance with the Standards (5.1.1 Software · 5.1.2 Hardware · 5.1.3 Communication; compare alternatives) · 5.2 Impact on Society, Environment and Sustainability (5.2.1 Life · 5.2.2 Society & Environment · 5.2.3 Ethical Aspects · 5.2.4 Sustainability Plan) · 5.3 Project Management and Financial Analysis (budget, revenue or sustainability model, alternate budget table) · 5.4 Complex Engineering Problem (5.4.1 EP1–EP7 table with ✓ cells, rationale per checked EP, and when EP1 is checked a K1–K8 table mapping among K3, K4, K5, K6, K8 · 5.4.2 EA1–EA5 table with ✓ cells and rationale) · 5.5 Summary |
| 6 | Conclusion | 6.1 Summary · 6.2 Limitation · 6.3 Future Work |
| – | References | IEEE entries |

EP labels: EP1 Depth of Knowledge, EP2 Range of Conflicting Requirements, EP3 Depth of Analysis, EP4 Familiarity of Issues, EP5 Extent of Applicable Codes, EP6 Extent of Stakeholder Involvement, EP7 Interdependence.
EA labels: EA1 Range of Resources, EA2 Level of Interaction, EA3 Innovation, EA4 Consequences for Society and Environment, EA5 Familiarity.
K labels: K1 Natural Sciences, K2 Mathematics, K3 Engineering Fundamentals, K4 Specialist Knowledge, K5 Engineering Design, K6 Engineering Practice, K7 Comprehension, K8 Research Literature.

## 3. Mode B: Major Lab Project (6 chapters)

Chapters, tables and rules are identical to Mode A. Differences in the front matter:

* Cover: project title; `Submitted By` table (Student Name, Student ID); `LAB PROJECT REPORT`; `This Report is Presented in Partial Fulfillment of the course <Code>: <Title> in the Department of Computer Science and Engineering`; crest; university, city, date.
* No Approval page and no Board of Examiners.
* Declaration (i) uses `Submitted To:` (instructor name, designation, department, university) and a `Submitted by` signature grid. The wording is "lab project", never "Final Year Design Project (FYDP)".
* Order: Declaration (i), Acknowledgements (ii), Abstract (iii), Table of Contents, List of Figures, List of Tables.

## 4. Mode C: Mini Lab Project (5 chapters)

**Front matter:** Cover (as Mode B with `MINI LAB PROJECT REPORT`), Declaration (i), Course & Program Outcome (ii), Table of Contents. No acknowledgements, abstract, or list of figures and tables.

Course & Program Outcome holds Table 1 (Course Outcome Statements: CO's \| Statements) and Table 2 (Mapping of CO, PO, Blooms, KP and CEP), followed by a note that the justification is in Sections 4.3.1–4.3.3.

| Ch | Title | Required sections |
|---|---|---|
| 1 | Introduction | 1.1 Introduction · 1.2 Motivation · 1.3 Objectives · 1.4 Feasibility Study · 1.5 Gap Analysis · 1.6 Project Outcome |
| 2 | Proposed Methodology/Architecture | 2.1 Requirement Analysis & Design Specification (2.1.1 Overview · 2.1.2 Proposed Methodology/System Design with layered architecture, activity, class and sequence diagrams · 2.1.3 UI Design with key screenshots) · 2.2 Overall Project Plan (phases and Table 2.1: Team Member \| Module Owned \| Key Files) |
| 3 | Implementation and Results | 3.1 Implementation · 3.2 Performance Analysis · 3.3 Results and Discussion |
| 4 | Engineering Standards and Mapping | 4.1 Impact on Society, Environment and Sustainability (4.1.1–4.1.4) · 4.2 Project Management and Team Work (BDT resource table, Git branching, pull-request and review workflow, member roles) · 4.3 Complex Engineering Problem (4.3.1 PO1–PO3 justification table · 4.3.2 EP1–EP7 table and rationale · 4.3.3 EA1–EA5 table and rationale) |
| 5 | Conclusion | 5.1 Summary · 5.2 Limitation · 5.3 Future Work |
| – | References | IEEE entries |

## 5. Mode D: Industry Activity Report (6 chapters)

For the industry activity of a course (for example Object Oriented Programming): the team studies **one feature of a real industry tool** (Git merge conflict resolution, the Docker build cache, React reconciliation, Spring dependency injection) and explains how it works, how it connects to the course concepts and what trade-offs it makes. Modelled on the DIU sample report.

**Cover (no page number):** title (tool and feature, for example `Git Merge Conflict Resolution: A Deep Dive into Collaborative Code Integration`); `Industry Activity Report`; the line `This report represents the industry activity of <Course Title> Course instructed by **<Instructor>**, <Designation>, Department of Computer Science and Engineering` (or `meta.statement` verbatim); table `Collaborators Name | Student ID`; crest; `DAFFODIL INTERNATIONAL UNIVERSITY`, `Dhaka, Bangladesh`; `Submitted on: <date>`.

**Front matter (Roman numerals):** optional Acknowledgements and Abstract, then Table of Contents and List of Figures / Tables.

**Chapters (Arabic numerals), exactly six:**

| Ch | Title | Sections | Content |
|---|---|---|---|
| 1 | Introduction | none (2–3 paragraphs) | What the tool is; the one feature studied ("we did not study all of X"); why the team chose it; what the team expected and what it found |
| 2 | Feature Overview | none (paragraphs, example, bullets) | The feature from the user's or developer's side; a small worked example (code block); a bulleted step-by-step of the visible experience; a bold **key idea** sentence |
| 3 | Technical Deep Dive | 3.1–3.5 required, 3.6–3.7 recommended | 3.1 core mechanism · 3.2 why the situation happens · 3.3 step-by-step internal flow (activity diagram) · 3.4 internal representation (markers, keys, states; state machine) · 3.5 data structures and algorithms involved · 3.6 system interactions (component and sequence diagrams) · 3.7 commands and flow (code block) |
| 4 | `<Course>` Fundamentals Connection | 4.1–4.3 required, 4.4 recommended | For OOP: 4.1 Abstraction · 4.2 Encapsulation · 4.3 Object Relationships (class diagram) · 4.4 Polymorphism or Strategy-based behaviour; then one honest paragraph (for example "the tool is written in C, yet its design behaves like an object-oriented system") |
| 5 | Trade-offs and Design Decisions | 5.1–5.4 required | 5.1 the main design decision with **Benefit** and **Cost** bullets · 5.2 Limitations · 5.3 What Happens at Large Scale (10× team or load) · 5.4 Ways to Reduce or Mitigate (bullets) |
| 6 | What We Learned | unnumbered `Conclusion` heading at the end | What surprised the team; the concept understood better; what it will explore next; then **Conclusion**: one formal paragraph |
| – | References | – | At least 3 official sources (documentation, books) in IEEE format with `[Accessed: <date>]` |

**Depth:** about 2,500–3,500 words of body text (the DIU sample has about 2,600); every numbered section at least 60 words, usually 120–250. The QA gate warns below 2,000 words, on thin sections and on fewer than 3 references, and errors when the chapter count, a required section or the final Conclusion heading is missing.

**Diagrams that fit:** activity (3.3 and 3.7 flows, instead of ASCII arrows), state machine (3.4), component and sequence (3.6), class (4.3). No gap analysis, test table or CEP mapping is required. No FYDP or lab-project wording.

## 6. Gap analysis table (all modes)

Use the `gap_analysis` block (see `gap-analysis-method.md`). Layout follows the DIU sample: header row `Features | App 1 ... App 5 | Proposed system`, feature names in the first column, cells coloured green `Yes`, red `No`, amber `Partial`, a one-line legend below, verification notes above, and the Gap Analysis Summary paragraph after the table.

## 7. Diagrams

Generate design models with `diagram` blocks (see `diagram-catalog.md`): research foundation, context DFD, DFD level 1, use case, component, module graph, class, ERD, sequence, activity/workflow, state machine, validation gate, flowchart and data/analytics charts.

## 8. Image routing

| Image content | Placement |
|---|---|
| System architecture, block or circuit diagram | Design section: 3.1.2 (A, B), 2.1.2 (C), design chapter (D) |
| UML class, ER, activity, sequence, flowchart, DFD | 3.1.2 or 3.1.4 (A, B); 2.1.2 (C) |
| UI wireframes | UI Design section |
| Login, dashboards, live output, prototype photos, graphs, confusion matrices, test runs | Results and Discussion: 4.3 (A, B) or 3.3 / 3.1 (C) |

Each image is introduced in the paragraph before it (`As shown in Figure 4.1, ...`) and described from what is visible in it: field labels, values, versions, button names. Text never states a validation rule, version or framework that the screenshot contradicts.

## 9. Defense deck (12–15 slides)

Title and team · Outline · Problem and motivation · Objectives · Literature and gap · System architecture · Methodology and design models · Tech stack · Screenshots (1–3 slides) · Testing and results · Standards, ethics, CEP/EA · Limitations and future work · Conclusion, Thank You and Q&A.

## 10. QA gate summary

Identity consistency (names, IDs, supervisor) · exact university and department spelling · no report-type leakage · no template leftovers or broken TOC fields · screenshot-to-text agreement · gap table uses only Yes/No/Partial, every app has verification notes, no competitor is all No, at least one real gap, summary paragraph present · ✓ cells in EP, K and EA tables matching their rationale · sequential, uniform `Figure X.Y` and `Table X.Y` captions · diagrams render without error and the recommended diagram kinds are present · charts state their data source · verified IEEE references or `[Citation Needed: ...]` flags.
