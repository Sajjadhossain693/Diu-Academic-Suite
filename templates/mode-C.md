<!-- TEMPLATE: replace every [WRITE...]. Keep the headings, numbering, table columns and block types. Diagram and gap blocks show demo content: rewrite them with the student's real names. Demo tables (check_table, gantt) are kept as JSON blocks: edit codes, owners and weeks. The CO/PO tables in the front matter are the DIU OOP lab (Java) outcomes; replace them for another course. -->
---
{"mode":"C","meta":{"title":"[WRITE: title]","date":"[WRITE: date]","team":[{"name":"[WRITE: name exactly as the student writes it]","id":"[WRITE: student ID]"}],"supervisor":{"name":"[WRITE: supervisor name]","designation":"[WRITE: supervisor designation]"},"co_supervisor":null,"project_type":"software","language":"[WRITE: main language, e.g. Java]","repo_url":"[WRITE: GitHub link or remove this key]","course_code":"[WRITE: course_code]","course_title":"[WRITE: course_title]","presentation_date":"[WRITE: presentation_date]","field":"[WRITE: field]"},"front":{"co_statements":[{"co":"CO1","statement":"**Define** and **Relate** classes, objects, members of the class, and relationships among them needed for solving specific problems"},{"co":"CO2","statement":"**Formulate** knowledge of object-oriented programming and Java in problem solving"},{"co":"CO3","statement":"**Analyze** Unified Modeling Language (UML) models to **Present** a specific problem"},{"co":"CO4","statement":"**Develop** solutions for real-world complex problems **applying** OOP concepts while evaluating their effectiveness based on industry standards."}],"co_mapping":[{"co":"CO1","po":"PO1","blooms":"C1, C2","kp":"KP3","cep":"EP1, EP3"},{"co":"CO2","po":"PO2","blooms":"C2","kp":"KP3","cep":"EP1, EP3"},{"co":"CO3","po":"PO3","blooms":"C4, A1","kp":"KP3","cep":"EP1, EP2"},{"co":"CO4","po":"PO3","blooms":"C3, C6, A3, P3","kp":"KP4","cep":"EP1, EP3"}]}}
---

# Introduction
> [WRITE: 1-2 sentence chapter outline]

## 1.1 Introduction

[WRITE]

## 1.2 Motivation

[WRITE]

## 1.3 Objectives

- [WRITE]
- [WRITE]

## 1.4 Feasibility Study

[WRITE]

## 1.5 Gap Analysis

[WRITE]

## 1.6 Project Outcome

[WRITE]

# Proposed Methodology/Architecture
> [WRITE: 1-2 sentence chapter outline]

## 2.1 Requirement Analysis & Design Specification

### 2.1.1 Overview

[WRITE]

### 2.1.2 Proposed Methodology/System Design

[WRITE]

```diagram id=arch title="Component Diagram of the Layered Architecture"
{"kind":"component","layers":["Client","Application Server","Persistence"],"nodes":[{"id":"br","label":"Web Browser","layer":"Client","type":"external"},{"id":"ctl","label":"Request Controller","layer":"Application Server","stereotype":"controller"},{"id":"match","label":"Donor Matcher","layer":"Application Server","stereotype":"service"},{"id":"notif","label":"Notification Service","layer":"Application Server","stereotype":"service"},{"id":"dao","label":"JDBC DAO","layer":"Persistence"},{"id":"db","label":"MySQL","layer":"Persistence","type":"database"}],"edges":[{"from":"br","to":"ctl","label":"HTTPS / JSON"},{"from":"ctl","to":"match"},{"from":"match","to":"notif","style":"async","label":"event"},{"from":"match","to":"dao"},{"from":"dao","to":"db","label":"SQL"}]}
```

[WRITE]

```diagram id=class title="Class Diagram"
{"kind":"class","classes":[{"name":"User","stereotype":"abstract","attributes":["# id: int","# name: String"],"methods":["+ login(): boolean"]},{"name":"Donor","attributes":["- bloodGroup: String"],"methods":["+ respond(r: Request)"]},{"name":"Admin","attributes":[],"methods":["+ updateStock(n: int)"]},{"name":"Request","attributes":["- units: int","- status: Status"],"methods":["+ approve()"]}],"relationships":[{"from":"Donor","to":"User","type":"inheritance"},{"from":"Admin","to":"User","type":"inheritance"},{"from":"Donor","to":"Request","type":"association","from_mult":"1","to_mult":"0..*"}]}
```

```diagram id=activity title="Activity Diagram"
{"kind":"activity","lanes":["Requester","System","Donor"],"nodes":[{"id":"s","type":"start","lane":"Requester"},{"id":"a1","label":"Submit request","lane":"Requester"},{"id":"a2","label":"Validate request","lane":"System"},{"id":"d1","type":"decision","label":"Stock available?","lane":"System"},{"id":"a3","label":"Reserve units","lane":"System"},{"id":"a4","label":"Notify matching donors","lane":"System"},{"id":"a5","label":"Accept or reject","lane":"Donor"},{"id":"a6","label":"Send status","lane":"System"},{"id":"e","type":"end","lane":"Requester"}],"edges":[{"from":"s","to":"a1"},{"from":"a1","to":"a2"},{"from":"a2","to":"d1"},{"from":"d1","to":"a3","label":"Yes"},{"from":"d1","to":"a4","label":"No"},{"from":"a4","to":"a5"},{"from":"a5","to":"a6"},{"from":"a3","to":"a6"},{"from":"a6","to":"e"}]}
```

[WRITE]

```diagram id=sequence title="Sequence Diagram"
{"kind":"sequence","participants":[{"id":"r","label":"Requester","kind":"actor"},{"id":"ui","label":"Web UI"},{"id":"api","label":"Request Controller"},{"id":"db","label":"MySQL","kind":"database"}],"messages":[{"from":"r","to":"ui","text":"submit blood request"},{"from":"ui","to":"api","text":"POST /requests"},{"from":"api","to":"api","text":"validate fields","type":"self"},{"from":"api","to":"db","text":"SELECT stock"},{"from":"db","to":"api","text":"units available","type":"return"},{"from":"api","to":"ui","text":"201 Created","type":"return"},{"from":"api","to":"ui","text":"409 Out of stock","type":"return"},{"from":"ui","to":"r","text":"show request status","type":"return"}],"fragments":[{"kind":"alt","label":"[units >= requested]","start":6,"end":7,"else":{"at":7,"label":"[insufficient stock]"}}]}
```

### 2.1.3 UI Design

[WRITE]

![Login Screen](?){#login hint="Screenshot of the login screen"}

## 2.2 Overall Project Plan

[WRITE]

Table: Division of Implementation Work {#team kind=team}
| Team Member | Module Owned | Key Files |
|---|---|---|
| [WRITE] | [WRITE] | [WRITE] |

# Implementation and Results
> [WRITE: 1-2 sentence chapter outline]

## 3.1 Implementation

[WRITE]

<!-- EVIDENCE (section 1a of SKILL.md). Software: key code snippet + running-app screenshots.
Hardware: set meta.project_type "hardware", paste the wiring diagram and components table from
inventory.py --drafts, the firmware snippet, the circuit diagram and one photo per state.
A missing photo or screenshot stays as a (?) placeholder with a hint. -->

<!-- CODE: the intake asks how the student wants the code. (a) given: paste it with lang= and the file name.
(b) Claude writes it: compact, compiling code for the core classes. (c) by hand: keep "blank" and set lines=.
The build highlights keywords, strings and comments in colour. -->
```code lang="[WRITE: java, python, c, cpp, js, php...]" title="[WRITE: file name, e.g. Book.java]"
[WRITE: 15-40 lines of the core logic]
```

[WRITE: explain the snippet in two or three sentences and refer to {fig:run_main}]

![Main Screen of the Running Application](?){#run_main hint="Screenshot of the main screen while the program runs"}


## 3.2 Performance Analysis

[WRITE]

## 3.3 Results and Discussion

[WRITE]

# Engineering Standards and Mapping
> [WRITE: 1-2 sentence chapter outline]

## 4.1 Impact on Society, Environment and Sustainability

### 4.1.1 Impact on Life

[WRITE]

### 4.1.2 Impact on Society & Environment

[WRITE]

### 4.1.3 Ethical Aspects

[WRITE]

### 4.1.4 Sustainability Plan

[WRITE]

## 4.2 Project Management and Team Work

[WRITE]

Table: Resource Cost in BDT {#budget kind=budget}
| Resource | Estimated Cost (BDT) | Description |
|---|---|---|
| [WRITE] | [WRITE] | [WRITE] |

## 4.3 Complex Engineering Problem

### 4.3.1 Mapping of Program Outcome

[WRITE]

Table: Justification of Program Outcomes {#po kind=po}
| PO's | Justification |
|---|---|
| PO1 | [WRITE: how CO1 (classes, objects, relationships) is applied in this project] |
| PO2 | [WRITE: how the problem was formulated and analysed with OOP and Java] |
| PO3 | [WRITE: how the UML models and the developed solution meet the stated needs] |

### 4.3.2 Complex Problem Solving

[WRITE]

```json
{"type":"check_table","id":"ep","kind":"ep","title":"Mapping with Complex Problem Solving","checked":["EP1","EP2"]}
```

[WRITE]

[WRITE]

### 4.3.3 Engineering Activities

[WRITE]

```json
{"type":"check_table","id":"ea","kind":"ea","title":"Mapping with Complex Engineering Activities","checked":["EA1"]}
```

[WRITE]

# Conclusion
> [WRITE: 1-2 sentence chapter outline]

## 5.1 Summary

[WRITE]

## 5.2 Limitation

[WRITE]

## 5.3 Future Work

[WRITE]

# References
- [WRITE: IEEE reference supplied by the student, or [Citation Needed: verify real IEEE source on <topic>]]
