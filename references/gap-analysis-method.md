# Feature-Level Gap Analysis Method

How Claude builds the gap analysis table (Mode A/B section 2.3, Mode C section 1.5; not part of the Industry Activity Report). Work as a systems architect, requirements engineer and academic research analyst: every rating must be defensible in a viva.

## 1. Inputs

| Input | Source |
|---|---|
| Proposed system name and one-line purpose | The student's project facts |
| 5 existing apps (2 minimum for Mode C) | Names from the student (asked in the intake); otherwise well-known real competitors in the same domain from Claude's own knowledge, stated as such |
| 10–15 features (Mode C/D: at least 8) | The DIU sample compares **14 features**. List every user-facing feature the proposed system implements, then add 2–5 parity features (search, cart, payment, reviews: supported by most apps) and 1–2 features the competitors have but the proposed system lacks. Never shrink the table to 4–6 rows. |

Build the feature list by walking through the proposed system screen by screen (browse, product page, cart, checkout, account, admin) and through each competitor's site the same way, so no feature is missed. Each feature needs a one-line evaluation criterion (what counts as "supported"), so ratings are reproducible.

## 2. Allowed ratings (no other value is ever written)

| Rating | Meaning | Cell colour |
|---|---|---|
| `Yes` | Fully present and usable by an ordinary user | Green `#00B050`, white text |
| `Partial` | Limited scope, paid or premium tier only, admin-only, beta, or needs a workaround | Amber `#FFC000`, black text |
| `No` | Absent, unsupported, or out of scope for that product | Red `#FF0000`, white text |

Banned in any cell: `Not verified`, `Unknown`, `N/A`, `TBD`, `-`, `?`, blank. The QA gate rejects them.

## 3. Independent premise verification (do this before the table)

Token rule: verify from the student's information and Claude's own knowledge of each product and its standard workflow. Do not browse competitor websites. Search the web only when the student explicitly asks for verification, at most one short search per app, and set `basis` to say how each app was checked (for example `general product knowledge, July 2026; confirm on the live site`).


For each app, work through its known workflow and architecture:

1. What kind of product it is (marketplace, SaaS, mobile app, open-source tool) and who uses it.
2. For each feature, the evidence: what the student reports, Claude's knowledge of the product, or standard architecture for that product class (a public listing or hands-on check only when the student supplies it).
3. The rating and a short reason. `Partial` must name the restriction (for example "wishlist only after login", "reports on the paid tier").

Write each app's reasoning as one or two sentences in `apps[].notes`, and say where it came from in `apps[].basis` (for example "public website review, July 2026"). These notes become the **Verification and Justification Notes** printed above the table.

## 4. Realism rules (enforced by the QA gate)

* No existing app may be `No` for every feature. If an app legitimately supports something, it gets `Yes` or `Partial`.
* At least one implemented feature must be `No` or `Partial` in at least half of the apps; otherwise the table shows no gap.
* Not every row may be supported by every app.
* The proposed system is `Yes` only for features it really implements. If it lacks a compared feature (the DIU sample marks "Chatting option" as No), keep the honest `No` or `Partial` and give a `justification` (out of scope, planned future work).
* Parity rows (everyone has it) are fine in small numbers; they show the comparison is fair.

## 5. Block syntax

In `report.md` write a fenced `gap` block with `Y` / `N` / `P` letters (example in SKILL.md section 4). The equivalent JSON block, for JSON input:

```json
{"type": "gap_analysis", "id": "gap", "title": "Feature-Level Gap Analysis",
 "apps": [
   {"name": "TechLand BD", "basis": "public website review, July 2026",
    "notes": "Product pages offer wishlist, reviews and a PC builder; there is no like/dislike signal and no FAQ section."}
 ],
 "features": [
   {"name": "Like or dislike products", "criteria": "a per-product like/dislike control",
    "values": ["No", "No", "No", "No", "No"], "proposed": "Yes"},
   {"name": "Chatting option", "values": ["Yes", "Yes", "Yes", "No", "Yes"], "proposed": "No",
    "justification": "live chat is outside the scope of this semester and is listed as future work."}
 ],
 "summary": "Formal one-paragraph summary that cites {tab:gap} ..."}
```

Values follow the order of `apps`. The generator prints: Verification and Justification Notes (bullets), the coloured table with a legend, any `justification` lines for the proposed system, then the **Gap Analysis Summary** paragraph.

## 6. Gap Analysis Summary paragraph

One formal paragraph of 80–160 words, third person, no bullet points:

1. What the comparison covered (number of apps, number of features, basis of evidence) and a `{tab:gap}` reference.
2. The primary gaps: features that are absent or only partial across most existing apps, named concretely.
3. How the proposed system addresses each gap (mechanism, not adjectives).
4. One honest limit: a feature where existing apps remain ahead, if any.

Follow `academic-humanizer-rules.md`: no hype words, no "not just X but Y", no em dashes.

## 7. Chat output when the student asks for the analysis alone

When the student asks only for the gap analysis, reply in this order:

1. **Verification & Justification Notes**: one bullet per app with the reasoning behind its ratings.
2. **Feature-Level Gap Analysis Table**: Markdown table `Features | App 1 | ... | App 5 | Proposed System` using only Yes, No and Partial.
3. **Gap Analysis Summary**: the formal paragraph from section 6.

Then offer to place it into the report JSON as a `gap_analysis` block.
