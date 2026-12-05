# Diagram Catalogue

Every diagram is generated from JSON by `scripts/diagrams.py` (matplotlib, no Graphviz needed) and placed in the report as a numbered figure. Add a block to any chapter:

```json
{"type": "diagram", "id": "seq_login", "title": "Sequence Diagram of Login",
 "diagram": {"kind": "sequence", "participants": [...], "messages": [...]}}
```

Introduce it in the paragraph before (`The calls made during login are shown in {fig:seq_login}.`). The image is written to `diagrams/<id>.png` beside the JSON and printed at its natural size (up to the 5.7 in text width), so every label keeps a readable 7–9 pt size. Run `python scripts/diagrams.py --schema` for each kind's fields and `--examples DIR` to see one of each.

## Which diagrams to include

| Kind | Name in the report | Shows | Mode A/B section | Mode C | Mode D |
|---|---|---|---|---|---|
| `research` | Research Foundation Diagram | Theories, literature evidence, gaps, objectives, proposed system, as stacked tiers | 2.2 or 2.4 | optional | optional |
| `context` | Context Diagram (DFD Level 0) | One process, external entities, data stores, labelled two-way flows | 3.1.4 | 2.1.2 | 2 Feature Overview (optional) |
| `dfd` | Data Flow Diagram (Level 1) | Numbered sub-processes, entities and stores | 3.1.4 | 2.1.2 | 3.6 (optional) |
| `usecase` | Use Case Diagram | Actors, system boundary, use cases, include/extend | 3.1.1 or 3.1.2 | 2.1.1 | 2 Feature Overview (optional) |
| `component` | Component Diagram | Components grouped by layer with interfaces and protocols | 3.1.2 | 2.1.2 | 3.6 System Interactions |
| `module` | Module Graph | Package or module dependencies, banded by layer | 3.1.2 or 3.2 | 2.1.2 | 3.6 (optional) |
| `class` | Class Diagram | Classes, attributes, methods, inheritance, composition | 3.1.2 | 2.1.2 | 4.3 Object Relationships |
| `erd` | Entity-Relationship Diagram | Entities, PK/FK attributes, crow's-foot cardinality | 3.1.2 | 2.1.2 | 3.4 (if the feature stores data) |
| `sequence` | Sequence Diagram (one per key use case) | Lifelines, activations, sync/async/return messages, alt/opt/loop fragments | 3.1.2 | 2.1.2 | 3.6 System Interactions |
| `activity` | Activity / Workflow Diagram | Start, actions, decisions, fork/join, end, optional swimlanes | 3.1.2 or 3.2 | 2.1.2 | 3.3 and 3.7 flows |
| `state` | State Machine Diagram | Life cycle of one entity: states, guarded transitions | 3.1.2 | 2.1.2 | 3.4 Internal representation |
| `gate` | Validation Gate (for example a PoA validity gate) | Ordered checks G1..Gn, each with its rejection path, ending in acceptance | 3.2 | 2.1.2 | 3.2 or 3.3 (if the feature validates input) |
| `flow` | Flowchart | Any process with mixed shapes | anywhere | anywhere | anywhere |
| `chart` | Data & Analytics Graph | Bar, grouped/stacked bar, line, pie/donut, scatter, histogram of measured results | 4.2 or 4.3 | 3.2 or 3.3 | 5.3 (measured experiments only) |

A strong FYDP usually carries: research foundation, context DFD, use case, component, ERD, one sequence diagram per major use case, an activity diagram, a state machine for the main entity, and at least one results chart. The QA gate lists the recommended kinds that are missing.

## Rules

* Diagrams must describe the student's real design: actual module names, tables, endpoints and states. Never invent components the code does not have.
* `sequence`: one diagram per important use case (login, main transaction, admin action). Message numbers are added automatically.
* `gate`: use for any ordered validation (document validity, payment verification, PoA validity, eligibility). Each check names its rejection outcome.
* `chart`: values must be the team's measured data, with a `"source"` field stating how and when they were measured (for example `"JMeter, 50 users, 12 July 2026"`). The QA gate warns when the source is missing and blocks data marked as illustrative under `--strict`.
* Keep labels short (under about 40 characters); long labels wrap automatically.
* Student-drawn diagrams (draw.io, Lucidchart) can still be added as ordinary `figure` blocks.
