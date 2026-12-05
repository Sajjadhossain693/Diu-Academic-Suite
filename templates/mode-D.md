<!-- TEMPLATE (Industry Activity Report): replace every [WRITE...]. Keep chapter titles and section
numbers. Target 2,500-3,500 words; each numbered section 120-250 words with a concrete example.
Diagram blocks show the syntax: redraw them for the studied feature. -->
---
{"mode":"D","meta":{"title":"[WRITE: Tool Feature: A Deep Dive into ...]","report_label":"Industry Activity Report","date":"[WRITE: dd/mm/yyyy]","course_code":"[WRITE: course code]","course_title":"[WRITE: course title, e.g. Object Oriented Programming]","supervisor":{"name":"[WRITE: instructor name]","designation":"[WRITE: designation]"},"team":[{"name":"[WRITE: name as written by the student]","id":"[WRITE: ID]"}]},"front":{}}
---

# Introduction

[WRITE: what the tool is and what it is used for, in plain words; 3-4 sentences]

[WRITE: the one feature studied ("For this report we did not study all of X...") and why the team chose it; what the team expected and what it actually found]

# Feature Overview

[WRITE: the feature from the user's or developer's side, introducing a small worked example]

```code
[WRITE: the example: commands, code or input the user sees]
```

[WRITE: what happens with that example and which problem the feature solves]

The visible, step-by-step experience looks like this:

- [WRITE: step 1]
- [WRITE: step 2]
- [WRITE: step 3]
- [WRITE: step 4]

[WRITE: **The key idea:** one or two sentences that sum up the feature]

# Technical Deep Dive

## 3.1 [WRITE: The Core Mechanism, e.g. The Three-Way Merge]

[WRITE: how the feature works underneath, with the example from chapter 2]

## 3.2 [WRITE: Why the Situation Happens]

[WRITE: the rule that triggers the feature, with the cases as bullets]

- [WRITE: case 1]
- [WRITE: case 2]

## 3.3 Step-by-Step: What Happens Internally

[WRITE: introduce {fig:flow}]

```diagram id=flow title="[WRITE: Activity Diagram of ...]"
{"kind":"activity","nodes":[{"id":"s","type":"start"},{"id":"a1","label":"[WRITE: step]"},{"id":"d1","type":"decision","label":"[WRITE: question?]"},{"id":"a2","label":"[WRITE: yes path]"},{"id":"a3","label":"[WRITE: no path]"},{"id":"e","type":"end"}],"edges":[{"from":"s","to":"a1"},{"from":"a1","to":"d1"},{"from":"d1","to":"a2","label":"Yes"},{"from":"d1","to":"a3","label":"No"},{"from":"a2","to":"e"},{"from":"a3","to":"e"}]}
```

[WRITE: explain the important steps of the figure]

## 3.4 [WRITE: Internal Representation, e.g. Conflict Markers or Cache Keys]

[WRITE: what the data looks like inside; add a code block, or a state diagram if the entity has a life cycle]

## 3.5 Data Structures and Algorithms Involved

[WRITE: one sentence]

- [WRITE: structure or algorithm 1 and its role]
- [WRITE: structure or algorithm 2 and its role]
- [WRITE: structure or algorithm 3 and its role]

## 3.6 System Interactions

[WRITE: the other parts the feature touches; introduce {fig:parts}]

```diagram id=parts title="[WRITE: Component Diagram of ...]"
{"kind":"component","layers":["Layer 1","Layer 2"],"nodes":[{"id":"a","label":"[WRITE]","layer":"Layer 1"},{"id":"b","label":"[WRITE]","layer":"Layer 2"}],"edges":[{"from":"a","to":"b","label":"[WRITE]"}]}
```

## 3.7 [WRITE: Commands and Flow]

[WRITE: the commands or calls used, then the resolution flow]

```code
[WRITE: commands]
```

# OOP Fundamentals Connection

[WRITE: one paragraph: the language the tool is written in and why OOP ideas still apply]

## 4.1 Abstraction

[WRITE: definition in one sentence, how the feature shows it, why it matters]

## 4.2 Encapsulation

[WRITE]

## 4.3 Object Relationships

[WRITE: the objects and how they link; introduce {fig:classes}]

```diagram id=classes title="[WRITE: Class Diagram of ...]"
{"kind":"class","classes":[{"name":"ClassA","attributes":["- field: Type"],"methods":["+ method(): Type"]},{"name":"ClassB","attributes":[],"methods":[]}],"relationships":[{"from":"ClassA","to":"ClassB","type":"association","from_mult":"1","to_mult":"0..*"}]}
```

## 4.4 [WRITE: Polymorphism or Strategy-Based Behaviour]

[WRITE]

[WRITE: one honest closing paragraph on how far the OOP view applies]

# Trade-offs and Design Decisions

## 5.1 [WRITE: The Main Design Decision]

[WRITE: the decision in one or two sentences]

- [WRITE: **Benefit:** ...]
- [WRITE: **Cost:** ...]

## 5.2 Limitations

[WRITE]

## 5.3 What Happens at Large Scale

[WRITE: what changes if the team or the load grows ten times]

## 5.4 [WRITE: Ways to Reduce ...]

- [WRITE]
- [WRITE]
- [WRITE]

# What We Learned

[WRITE: what surprised the team most]

[WRITE: the concept understood far better afterwards]

[WRITE: what the team would explore next]

## Conclusion

[WRITE: one formal paragraph]

# References

- [WRITE: official documentation in IEEE format with [Accessed: date], or [Citation Needed: verify real IEEE source on topic]]
