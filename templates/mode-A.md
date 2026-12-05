<!-- TEMPLATE: replace every [WRITE...]. Keep the headings, numbering, table columns and block types. Diagram and gap blocks show demo content: rewrite them with the student's real names. Demo tables (check_table, gantt) are kept as JSON blocks: edit codes, owners and weeks. -->
---
{"mode":"A","meta":{"title":"[WRITE: title]","date":"[WRITE: date]","team":[{"name":"[WRITE: name exactly as the student writes it]","id":"[WRITE: student ID]"}],"supervisor":{"name":"[WRITE: supervisor name]","designation":"[WRITE: supervisor designation]"},"co_supervisor":{"name":"[WRITE: co_supervisor name]","designation":"[WRITE: co_supervisor designation]"},"project_type":"software","language":"[WRITE: main language, e.g. Java]","repo_url":"[WRITE: GitHub link or remove this key]","course_code":"[WRITE: course_code]","course_title":"[WRITE: course_title]","presentation_date":"[WRITE: presentation_date]","field":"[WRITE: field]"},"front":{"abstract":"[WRITE: one paragraph, 100-300 words]","keywords":["attendance","Java","Swing","layered architecture"]}}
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

## 1.4 Methodology

[WRITE]

## 1.5 Project Outcome

[WRITE]

## 1.6 Organization of the Report

[WRITE]

# Background
> [WRITE: 1-2 sentence chapter outline]

## 2.1 Introduction

[WRITE]

## 2.2 Literature Review

[WRITE]

Table: Summary of Literature Reviewed {#lit kind=literature widths=3,1,3,3,3}
| Author(s) | Year | Title | Methodology | Key Findings |
|---|---|---|---|---|
| [WRITE] | [WRITE] | [WRITE] | [WRITE] | [WRITE] |

### 2.2.1 Similar Applications

- [WRITE]
- [WRITE]

[WRITE]

```diagram id=research title="Research Foundation of the Proposed System"
{"kind":"research","tiers":[{"label":"Theoretical Foundations","items":["Relational data modelling","Role-based access control","Event notification"]},{"label":"Literature Evidence","items":["Donor shortages in emergencies","Manual registers delay matching"]},{"label":"Identified Gaps","items":["No live stock view","No donor response loop","No audit trail"]},{"label":"Objectives","items":["Real-time stock","Automated donor matching"]},{"label":"Proposed System","items":["Blood Bank System with matching, stock and reports"]}]}
```

## 2.3 Gap Analysis

[WRITE]

```gap id=gap title="Feature-Level Gap Analysis"
| Features | App 1 | App 2 | App 3 | App 4 | App 5 | Proposed System |
| Per-session attendance | Y | P | Y | Y | P | Y |
| Class and course setup | Y | P | Y | Y | Y | Y |
| Attendance percentage report | N | P | P | N | N | Y |
| Student self-service view | N | N | Y | N | Y | Y |
| Low-attendance alerts | N | N | P | N | N | Y |
| Offline use | Y | Y | N | Y | N | Y |
| Edit history of changes | N | N | Y | N | P | Y |
| Export to CSV or PDF | P | Y | Y | Y | P | Y |
| Search and filter records | P | Y | Y | N | Y | Y |
| Role-based login | P | N | Y | N | Y | Y |
| Monthly summary chart | N | P | Y | N | N | Y |
| Backup and restore | N | P | Y | P | Y | Y |
| Multi-teacher access | N | N | Y | N | Y | N |
| Free to use | Y | Y | N | Y | P | Y |
basis: demo
notes:
- App 1: [WRITE: why these ratings]
- App 2: [WRITE: why these ratings]
- App 3: [WRITE: why these ratings]
- App 4: [WRITE: why these ratings]
- App 5: [WRITE: why these ratings]
justify:
- Multi-teacher access: [WRITE]
summary: [WRITE: one formal paragraph, 80-160 words, cites {tab:gap}]
```

## 2.4 Summary

[WRITE]

# Research Methodology
> [WRITE: 1-2 sentence chapter outline]

## 3.1 Requirement Analysis & Design Specification

### 3.1.1 Overview

[WRITE]

### 3.1.2 System Design

[WRITE]

```diagram id=arch title="Component Diagram of the Layered Architecture"
{"kind":"component","layers":["Client","Application Server","Persistence"],"nodes":[{"id":"br","label":"Web Browser","layer":"Client","type":"external"},{"id":"ctl","label":"Request Controller","layer":"Application Server","stereotype":"controller"},{"id":"match","label":"Donor Matcher","layer":"Application Server","stereotype":"service"},{"id":"notif","label":"Notification Service","layer":"Application Server","stereotype":"service"},{"id":"dao","label":"JDBC DAO","layer":"Persistence"},{"id":"db","label":"MySQL","layer":"Persistence","type":"database"}],"edges":[{"from":"br","to":"ctl","label":"HTTPS / JSON"},{"from":"ctl","to":"match"},{"from":"match","to":"notif","style":"async","label":"event"},{"from":"match","to":"dao"},{"from":"dao","to":"db","label":"SQL"}]}
```

### 3.1.3 Functional and Nonfunctional Requirements

[WRITE]

Table: Functional Requirements {#fr kind=fr}
| ID | Functional Requirement |
|---|---|
| [WRITE] | [WRITE] |

Table: Non-Functional Requirements {#nfr kind=nfr}
| ID | Non-Functional Requirement |
|---|---|
| [WRITE] | [WRITE] |

[WRITE]

```diagram id=usecase title="Use Case Diagram"
{"kind":"usecase","system":"Blood Bank System","actors":[{"id":"r","label":"Requester"},{"id":"d","label":"Donor"},{"id":"a","label":"Admin","side":"right"}],"usecases":[{"id":"u1","label":"Request blood"},{"id":"u2","label":"Track request"},{"id":"u3","label":"Respond to request"},{"id":"u4","label":"Update stock"},{"id":"u5","label":"Log in"}],"links":[{"actor":"r","usecase":"u1"},{"actor":"r","usecase":"u2"},{"actor":"d","usecase":"u3"},{"actor":"a","usecase":"u4"}],"relations":[{"from":"u1","to":"u5","type":"include"},{"from":"u4","to":"u5","type":"include"}]}
```

```diagram id=sequence title="Sequence Diagram of Attendance Submission"
{"kind":"sequence","participants":[{"id":"r","label":"Requester","kind":"actor"},{"id":"ui","label":"Web UI"},{"id":"api","label":"Request Controller"},{"id":"db","label":"MySQL","kind":"database"}],"messages":[{"from":"r","to":"ui","text":"submit blood request"},{"from":"ui","to":"api","text":"POST /requests"},{"from":"api","to":"api","text":"validate fields","type":"self"},{"from":"api","to":"db","text":"SELECT stock"},{"from":"db","to":"api","text":"units available","type":"return"},{"from":"api","to":"ui","text":"201 Created","type":"return"},{"from":"api","to":"ui","text":"409 Out of stock","type":"return"},{"from":"ui","to":"r","text":"show request status","type":"return"}],"fragments":[{"kind":"alt","label":"[units >= requested]","start":6,"end":7,"else":{"at":7,"label":"[insufficient stock]"}}]}
```

[WRITE]

```diagram id=activity title="Activity Diagram with Swimlanes"
{"kind":"activity","lanes":["Requester","System","Donor"],"nodes":[{"id":"s","type":"start","lane":"Requester"},{"id":"a1","label":"Submit request","lane":"Requester"},{"id":"a2","label":"Validate request","lane":"System"},{"id":"d1","type":"decision","label":"Stock available?","lane":"System"},{"id":"a3","label":"Reserve units","lane":"System"},{"id":"a4","label":"Notify matching donors","lane":"System"},{"id":"a5","label":"Accept or reject","lane":"Donor"},{"id":"a6","label":"Send status","lane":"System"},{"id":"e","type":"end","lane":"Requester"}],"edges":[{"from":"s","to":"a1"},{"from":"a1","to":"a2"},{"from":"a2","to":"d1"},{"from":"d1","to":"a3","label":"Yes"},{"from":"d1","to":"a4","label":"No"},{"from":"a4","to":"a5"},{"from":"a5","to":"a6"},{"from":"a3","to":"a6"},{"from":"a6","to":"e"}]}
```

```diagram id=state title="State Machine of a Record"
{"kind":"state","nodes":[{"id":"i","type":"initial"},{"id":"p","label":"Pending"},{"id":"m","label":"Matching"},{"id":"a","label":"Approved"},{"id":"f","label":"Fulfilled"},{"id":"c","label":"Cancelled"},{"id":"x","type":"final"}],"edges":[{"from":"i","to":"p","event":"submit"},{"from":"p","to":"m","event":"validate","guard":"fields ok"},{"from":"m","to":"a","event":"donor accepts"},{"from":"m","to":"p","event":"timeout"},{"from":"a","to":"f","event":"units issued"},{"from":"p","to":"c","event":"cancel"},{"from":"f","to":"x"},{"from":"c","to":"x"}]}
```

[WRITE]

```diagram id=erd title="Entity-Relationship Diagram"
{"kind":"erd","entities":[{"name":"BloodGroup","attributes":["PK group_id","label"]},{"name":"Donor","attributes":["PK donor_id","name","phone","FK group_id","last_donation"]},{"name":"Request","attributes":["PK request_id","FK requester_id","FK group_id","units","status"]},{"name":"Requester","attributes":["PK requester_id","name","hospital"]}],"relationships":[{"from":"BloodGroup","to":"Donor","card":"1:N","label":"has"},{"from":"BloodGroup","to":"Request","card":"1:N","label":"for"},{"from":"Requester","to":"Request","card":"1:N","label":"places"}]}
```

```diagram id=module title="Module Dependency Graph"
{"kind":"module","layers":["Presentation","Service","Data Access"],"nodes":[{"id":"web","label":"web-ui","layer":"Presentation"},{"id":"adm","label":"admin-panel","layer":"Presentation"},{"id":"auth","label":"auth-service","layer":"Service"},{"id":"req","label":"request-service","layer":"Service"},{"id":"stock","label":"stock-service","layer":"Service"},{"id":"repo","label":"repository","layer":"Data Access"},{"id":"db","label":"MySQL 8.0","layer":"Data Access","type":"database"}],"edges":[{"from":"web","to":"auth"},{"from":"web","to":"req"},{"from":"adm","to":"stock"},{"from":"adm","to":"auth"},{"from":"req","to":"stock","style":"uses"},{"from":"auth","to":"repo"},{"from":"req","to":"repo"},{"from":"stock","to":"repo"},{"from":"repo","to":"db"}]}
```

### 3.1.4 Data Flow Diagram

[WRITE]

```diagram id=context title="Context Diagram (DFD Level 0)"
{"kind":"context","process":"Blood Bank System","entities":[{"id":"req","label":"Requester","side":"left"},{"id":"don","label":"Donor","side":"left"},{"id":"adm","label":"Admin","side":"right"}],"stores":[{"id":"db","label":"MySQL Database","tag":"D1"}],"flows":[{"from":"req","to":"P","label":"blood request"},{"from":"P","to":"req","label":"request status"},{"from":"P","to":"don","label":"matching requests"},{"from":"don","to":"P","label":"accept / reject"},{"from":"adm","to":"P","label":"update stock"},{"from":"P","to":"adm","label":"reports"},{"from":"P","to":"db","label":"read / write"}]}
```

### 3.1.5 UI Design

[WRITE]

## 3.2 Detailed Methodology and Design

[WRITE]

## 3.3 Project Plan

[WRITE]

## 3.4 Task Allocation

[WRITE]

```json
{"type":"gantt","id":"plan","title":"Task Allocation and Project Timeline","total_weeks":16,"tasks":[{"name":"Requirement analysis","owner":"Demo Student One","weeks":[1,4]},{"name":"Implementation","owner":"Demo Student Two","weeks":[5,12]},{"name":"Testing and report","owner":"Demo Student One","weeks":[11,16]}]}
```

## 3.5 Summary

[WRITE]

# Implementation and Results
> [WRITE: 1-2 sentence chapter outline]

## 4.1 Environment Setup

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


## 4.2 Testing and Evaluation

[WRITE]

Table: Test Cases {#test kind=test widths=1,1.2,3,3,3,1}
| Test ID | Type | Input/Action | Expected Output | Actual Output | Result |
|---|---|---|---|---|---|
| [WRITE] | [WRITE] | [WRITE] | [WRITE] | [WRITE] | [WRITE] |

## 4.3 Results and Discussion

[WRITE]

![Login Screen](?){#login hint="Screenshot of the login screen"}

[WRITE]

```diagram id=chart title="Average Response Time Before and After Indexing"
{"kind":"chart","chart":"grouped_bar","categories":["Login","Search","Request","Report"],"series":[{"name":"Before indexing","values":[420,380,510,900]},{"name":"After indexing","values":[65,90,120,210]}],"ylabel":"Average response time (ms)","source":"synthetic self-test values generated by the demo; replace with measured data"}
```

## 4.4 Summary

[WRITE]

# Engineering Standards and Design Challenges
> [WRITE: 1-2 sentence chapter outline]

## 5.1 Compliance with the Standards

### 5.1.1 Software Standards

[WRITE]

### 5.1.2 Hardware Standards

[WRITE]

### 5.1.3 Communication Standards

[WRITE]

## 5.2 Impact on Society, Environment and Sustainability

### 5.2.1 Impact on Life

[WRITE]

### 5.2.2 Impact on Society & Environment

[WRITE]

### 5.2.3 Ethical Aspects

[WRITE]

### 5.2.4 Sustainability Plan

[WRITE]

## 5.3 Project Management and Financial Analysis

[WRITE]

Table: Alternate Budget Options {#budget kind=budget}
| Cost Item | Option A: Local | Option B: Cloud |
|---|---|---|
| [WRITE] | [WRITE] | [WRITE] |

## 5.4 Complex Engineering Problem

### 5.4.1 Complex Problem Solving

[WRITE]

```json
{"type":"check_table","id":"ep","kind":"ep","title":"Mapping with Complex Engineering Problem","checked":["EP1","EP2"]}
```

[WRITE]

[WRITE]

```json
{"type":"check_table","id":"kp","kind":"kp","title":"Mapping with Knowledge Profile","checked":["K3","K4"]}
```

[WRITE]

[WRITE]

### 5.4.2 Engineering Activities

[WRITE]

```json
{"type":"check_table","id":"ea","kind":"ea","title":"Mapping with Complex Engineering Activities","checked":["EA1"]}
```

[WRITE]

## 5.5 Summary

[WRITE]

# Conclusion
> [WRITE: 1-2 sentence chapter outline]

## 6.1 Summary

[WRITE]

## 6.2 Limitation

[WRITE]

## 6.3 Future Work

[WRITE]

# References
- [WRITE: IEEE reference supplied by the student, or [Citation Needed: verify real IEEE source on <topic>]]
