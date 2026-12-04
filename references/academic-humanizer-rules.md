# Academic Humanizer Rules

Purpose: remove the habits that make AI drafts predictable while keeping the register formal, third-person and technically exact. A supervisor should read the report as the team's own account of what it built, tested and observed.

## 1. Protected elements (never alter)

* Formal register: no contractions, slang, rhetorical questions, or `you`/`your`; no first-person singular (`we` or passive voice only).
* Citations, author names, years, DOIs and reference entries.
* Numbers, percentages, accuracy figures, versions, hardware specifications, algorithm names, equations, code and identifiers.
* Cross-references (`As shown in Figure 4.1`, `Table 3.2 compares`) and the heading hierarchy.
* Legitimate hedging that the evidence supports (`The results suggest`, `may reduce latency`).

## 2. Patterns to remove or rewrite

| Pattern | Rewrite rule |
|---|---|
| Stock words: delve, tapestry, pivotal, crucial, meticulous, seamless, cutting-edge, revolutionize, testament, beacon, intricate, vibrant, comprehensive solution, ever-evolving, paradigm shift; `robust` and `landscape` when figurative | State the concrete property or result instead |
| `not X, but Y` and `not just X` staging | State the actual function directly |
| Trailing `-ing` clauses (`highlighting`, `showcasing`, `underscoring`, `ensuring`) bolted onto a plain fact | Delete, or replace with the measured result |
| Forced triads (`fast, secure, and scalable`) | Name only what the project demonstrates |
| Em dashes in prose | Use a comma, colon, parentheses or a new sentence; en dashes remain only in ranges such as `2023–2026` and `pp. 12–18` |
| Dramatic one-line closers (`Ultimately, this marks a step forward.`) | End on a finding, a limitation or the next step |
| Repetitive bold-label bullets (`**Scalability:** ...`) | Convert explanatory lists to paragraphs; keep bullets for real enumerations such as objectives or components |
| Unnamed authority (`experts argue`, `studies show`) | Attach a supplied citation or flag `[Citation Needed: verify real IEEE source on <topic>]` |
| Inflated verbs (`serves as`, `stands as`, `boasts`) | `is`, `has`, `includes` |
| Monotone rhythm (four or five sentences of equal length and shape) | Vary openings and length; merge short related sentences; split sentences above about 40 words |
| Chatbot residue (`Here is`, `I hope this helps`, `Let me know`) | Delete |
| Stock openers (`In today's fast-paced digital era`) | Open with the specific problem |

## 3. Grounding

* Every claim traces to the student's code, architecture, test table, screenshots or stated limitation.
* Replace generic praise with a number the student supplied: `Indexing the lookup column reduced average query time from 420 ms to 65 ms` only if the student measured it.
* Missing measurement: keep the sentence factual and append `[Insert Measured Value]`.
* Never invent papers, authors, DOIs, metrics, student IDs or test results. Only citations supplied by the student are formatted in IEEE style; otherwise write `[Citation Needed: verify real IEEE source on <topic>]`.

## 4. Pass order

1. Mark protected elements.
2. Rewrite sentence by sentence using the table above, preferring active voice for implementation and passive voice for procedures.
3. Check that adjacent paragraphs do not open with the same transition (`Furthermore`, `Moreover`, `Additionally`).
4. Audit: no number, citation, figure or table reference, or technical meaning was dropped or changed.
5. Run `python scripts/generate_diu_report.py --input report.json --check-only`; the QA gate lints banned words, dashes, contractions, second person, `Fig` captions and weak authority claims. `--autofix` applies only the mechanical dash and `Fig` fixes.

## 5. Output

Return clean report text with no wrapper commentary. Unresolved `[Citation Needed: ...]` and `[Insert Measured Value]` flags stay visible so the student resolves them before submission.
