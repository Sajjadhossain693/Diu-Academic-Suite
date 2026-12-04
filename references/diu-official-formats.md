# DIU Official Report Formats

Chapter-by-chapter structure for the three Daffodil International University (DIU) CSE report formats. The student's own department template always overrides this file.

## 1. Global layout (all modes)

| Item | Rule |
|---|---|
| Paper and margins | A4; left 1.5 in (binding), top, right, bottom 1.0 in |
| Font | Times New Roman; Consolas only for code and file paths |
| Body | 12 pt, justified, 1.5 line spacing |
| Headings | Chapter label and title 16 pt bold; section (1.1) 14 pt bold; sub-section (1.1.1) 12 pt bold |
| Tables and captions | 10–11 pt; `Table X.Y: Title` above the table; `Figure X.Y: Title` below the figure |
| Footer | `Daffodil International University` at left, page number at right; none on the cover |
| Page numbers | Lower-case Roman (i, ii, iii) for front matter; Arabic from Chapter 1 |
| Chapter opening | Every chapter starts with a 1–2 sentence outline before section X.1 |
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

## 5. Image routing

| Image content | Placement |
|---|---|
| System architecture, block or circuit diagram | Design section: 3.1.2 (A, B) or 2.1.2 (C) |
| UML class, ER, activity, sequence, flowchart, DFD | 3.1.2 or 3.1.4 (A, B); 2.1.2 (C) |
| UI wireframes | UI Design section |
| Login, dashboards, live output, prototype photos, graphs, confusion matrices, test runs | Results and Discussion: 4.3 (A, B) or 3.3 / 3.1 (C) |

Each image is introduced in the paragraph before it (`As shown in Figure 4.1, ...`) and described from what is visible in it: field labels, values, versions, button names. Text never states a validation rule, version or framework that the screenshot contradicts.

## 6. Defense deck (12–15 slides)

Title and team · Outline · Problem and motivation · Objectives · Literature and gap · System architecture · Methodology and design models · Tech stack · Screenshots (1–3 slides) · Testing and results · Standards, ethics, CEP/EA · Limitations and future work · Conclusion, Thank You and Q&A.

## 7. QA gate summary

Identity consistency (names, IDs, supervisor) · exact university and department spelling · no report-type leakage · no template leftovers or broken TOC fields · screenshot-to-text agreement · Yes marks for the proposed system's own features in the gap table · ✓ cells in EP, K and EA tables matching their rationale · sequential, uniform `Figure X.Y` and `Table X.Y` captions · verified IEEE references or `[Citation Needed: ...]` flags.
