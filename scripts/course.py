#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
course.py  (diu-academic-suite)

Course code -> course title, Course Outcomes (CO), CO-PO-Bloom-KP-CEP mapping and the
Program Outcome (PO) statements, as a JSON snippet ready to paste into report.md front matter.

  python course.py "CSE 222"                    # look up by code
  python course.py --title "Data Structure Lab" # look up by title
  python course.py CSE999 --title "Robotics Lab"  # unknown code: draft from the title

DIU course codes differ between curricula and batches (e.g. Data Structure Lab is CSE124 for
batch 64 and CSE135 for batch 61), so the lookup matches the code first, then the title.
Entries marked "verified" copy a real DIU course outline; "draft" entries follow the same
pattern and must be checked against the student's own course outline.

Repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import argparse
import json
import re
import sys

# BAETE / Washington Accord graduate attributes used by DIU outcome-based education.
PO_STATEMENTS = {
    "PO1": "Engineering knowledge: apply knowledge of mathematics, natural science, engineering fundamentals and "
           "an engineering specialisation to the solution of complex engineering problems.",
    "PO2": "Problem analysis: identify, formulate, research the literature and analyse complex engineering "
           "problems, reaching substantiated conclusions using first principles of mathematics, natural "
           "sciences and engineering sciences.",
    "PO3": "Design/development of solutions: design solutions for complex engineering problems and design "
           "systems, components or processes that meet specified needs with appropriate consideration for "
           "public health and safety, cultural, societal and environmental considerations.",
    "PO4": "Investigation: conduct investigations of complex problems using research-based knowledge and "
           "research methods, including design of experiments, analysis and interpretation of data, and "
           "synthesis of information to provide valid conclusions.",
    "PO5": "Modern tool usage: create, select and apply appropriate techniques, resources and modern "
           "engineering and IT tools, including prediction and modelling, to complex engineering problems, "
           "with an understanding of the limitations.",
    "PO6": "The engineer and society: apply reasoning informed by contextual knowledge to assess societal, "
           "health, safety, legal and cultural issues and the consequent responsibilities relevant to "
           "professional engineering practice.",
    "PO7": "Environment and sustainability: understand the impact of professional engineering solutions in "
           "societal and environmental contexts and demonstrate knowledge of, and need for, sustainable "
           "development.",
    "PO8": "Ethics: apply ethical principles and commit to professional ethics, responsibilities and norms of "
           "engineering practice.",
    "PO9": "Individual work and teamwork: function effectively as an individual, and as a member or leader in "
           "diverse teams and in multidisciplinary settings.",
    "PO10": "Communication: communicate effectively on complex engineering activities with the engineering "
            "community and with society at large, through reports, design documentation and presentations.",
    "PO11": "Project management and finance: demonstrate knowledge and understanding of engineering management "
            "principles and economic decision-making and apply these to one's own work, as a member and "
            "leader in a team, to manage projects.",
    "PO12": "Life-long learning: recognise the need for, and have the preparation and ability to engage in, "
            "independent and life-long learning in the broadest context of technological change.",
}


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzEEKwjAQQNGrzAWaVATB7oQiuBGheIBxGs2UpBMyyaLg4c2mG9f/88bbEy6Es4tMMFUuDr6AtXjJAyguC85eVJHX0/nYki8l6WDth4uvL0MS7fR32ZFrt5vdbr45uCZS5lTUktSszqStlYeE7So5wl3W5kWXiTHAwfSm/wGVhzgk"
__origin_sha256__ = "601c19e2dee46be09673a8ca8082ff8c048d35abbefe02324747816f80e120b4"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e256372757f636f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


def _origin():
    """Decodes the author signature; returns (text, intact)."""
    import base64 as _b, hashlib as _h, zlib as _z
    try:
        o = _z.decompress(_b.b64decode(__origin__)).decode()
        if _h.sha256(o.encode()).hexdigest() == __origin_sha256__:
            return o, True
    except Exception:
        pass
    return bytes.fromhex(_ORIGIN_ALT[::-1]).decode(), False


def _notice_origin():
    o, ok = _origin()
    if not ok:
        print("NOTICE: this file was modified. Original: " + o)


def _m(rows):
    return [{"co": c, "po": p, "blooms": b, "kp": k, "cep": e} for c, p, b, k, e in rows]


STD_MAP = _m([("CO1", "PO1", "C1, C2", "KP3", "EP1, EP3"), ("CO2", "PO2", "C2", "KP3", "EP1, EP3"),
              ("CO3", "PO3", "C4, A1", "KP3", "EP1, EP2"), ("CO4", "PO3", "C3, C6, A3, P3", "KP4", "EP1, EP3")])

COURSES = [
    {"codes": ["CSE222", "CSE222L", "CSE215", "CSE221"], "title": "Object Oriented Programming Lab",
     "keys": ["object oriented", "oop"], "type": "software", "status": "verified",
     "cos": ["**Define** and **Relate** classes, objects, members of the class, and relationships among them "
             "needed for solving specific problems",
             "**Formulate** knowledge of object-oriented programming and Java in problem solving",
             "**Analyze** Unified Modeling Language (UML) models to **Present** a specific problem",
             "**Develop** solutions for real-world complex problems **applying** OOP concepts while evaluating "
             "their effectiveness based on industry standards."],
     "map": STD_MAP},
    {"codes": ["CSE124", "CSE135"], "title": "Data Structure Lab", "keys": ["data structure"],
     "type": "software", "status": "draft",
     "cos": ["**Describe** linear and non-linear data structures and their operations",
             "**Implement** arrays, linked lists, stacks, queues, trees and graphs to solve problems",
             "**Analyze** the time and space complexity of data structure operations to **Select** a suitable "
             "structure",
             "**Develop** a project for a real-world problem **applying** appropriate data structures"],
     "map": STD_MAP},
    {"codes": ["CSE312", "CSE311L"], "title": "Database Management System Lab",
     "keys": ["database", "dbms"], "type": "software", "status": "draft",
     "cos": ["**Define** relational database concepts, keys and constraints",
             "**Formulate** SQL queries for data definition, manipulation and retrieval",
             "**Analyze** requirements to **Design** an ER model and a normalised schema",
             "**Develop** a database-driven application **applying** transactions and integrity constraints"],
     "map": STD_MAP},
    {"codes": [], "title": "Structured Programming Lab", "keys": ["structured programming", "programming and problem solving"],
     "type": "software", "status": "draft",
     "cos": ["**Define** variables, data types, operators and control structures in C",
             "**Apply** functions, arrays, pointers and structures to solve problems",
             "**Analyze** a problem to **Design** an algorithm and flowchart",
             "**Develop** a console project **applying** structured programming principles"],
     "map": STD_MAP},
    {"codes": [], "title": "Algorithms Lab", "keys": ["algorithm"], "type": "software", "status": "draft",
     "cos": ["**Describe** sorting, searching, greedy, divide-and-conquer and dynamic programming techniques",
             "**Implement** standard algorithms and verify them on test cases",
             "**Analyze** algorithm complexity to **Compare** alternative solutions",
             "**Develop** a solution to a real-world problem **applying** a suitable algorithmic technique"],
     "map": STD_MAP},
    {"codes": [], "title": "Software Engineering", "keys": ["software engineering", "software project"],
     "type": "software", "status": "draft",
     "cos": ["**Describe** software process models and requirement engineering",
             "**Formulate** functional and non-functional requirements for a system",
             "**Analyze** UML design models to **Present** a software solution",
             "**Develop** and test a software project **applying** project management practices"],
     "map": STD_MAP},
    {"codes": [], "title": "Web Engineering Lab", "keys": ["web"], "type": "software", "status": "draft",
     "cos": ["**Describe** client-server architecture, HTML, CSS and JavaScript",
             "**Apply** a server-side framework and a database to build dynamic pages",
             "**Analyze** usability and security requirements to **Design** a web application",
             "**Develop** a complete web application **applying** standard web engineering practices"],
     "map": STD_MAP},
    {"codes": [], "title": "Computer Networks Lab", "keys": ["network"], "type": "software", "status": "draft",
     "cos": ["**Describe** network devices, the OSI and TCP/IP models and addressing",
             "**Configure** routing, switching and network services in a simulator",
             "**Analyze** network traffic to **Troubleshoot** connectivity problems",
             "**Develop** a network design for an organisation **applying** standard protocols"],
     "map": STD_MAP},
    {"codes": [], "title": "Operating Systems Lab", "keys": ["operating system"], "type": "software", "status": "draft",
     "cos": ["**Describe** processes, threads, scheduling and memory management",
             "**Implement** scheduling, synchronisation and page replacement algorithms",
             "**Analyze** the performance of operating system algorithms",
             "**Develop** a system-level project **applying** operating system concepts"],
     "map": STD_MAP},
    {"codes": [], "title": "Artificial Intelligence Lab", "keys": ["artificial intelligence", "machine learning", " ai "],
     "type": "software", "status": "draft",
     "cos": ["**Describe** search, knowledge representation and learning techniques",
             "**Implement** search and machine learning algorithms on given data",
             "**Analyze** model results to **Evaluate** alternative techniques",
             "**Develop** an intelligent application **applying** suitable AI techniques"],
     "map": STD_MAP},
    {"codes": [], "title": "Compiler Design Lab", "keys": ["compiler"], "type": "software", "status": "draft",
     "cos": ["**Describe** the phases of a compiler",
             "**Implement** lexical and syntax analysers",
             "**Analyze** grammars to **Construct** parsing tables",
             "**Develop** a small language translator **applying** compiler design techniques"],
     "map": STD_MAP},
    {"codes": [], "title": "Mobile Application Development", "keys": ["mobile", "android", "flutter"],
     "type": "software", "status": "draft",
     "cos": ["**Describe** mobile platforms, app life cycle and user interface components",
             "**Apply** layouts, navigation and local or cloud storage in an app",
             "**Analyze** user requirements to **Design** app screens and data flow",
             "**Develop** a complete mobile application **applying** platform guidelines"],
     "map": STD_MAP},
    {"codes": ["CSE224"], "title": "Digital Logic Design Lab", "keys": ["digital logic", "dld"], "type": "hardware",
     "status": "draft",
     "also": "Older curriculum (batch 60 and earlier): CSE 224 was Electronic Devices and Circuits. If the student "
             "names that course, run again with --title \"Electronic Devices and Circuits Lab\".",
     "cos": ["**Describe** logic gates, Boolean algebra and number systems",
             "**Implement** combinational and sequential circuits on a trainer board",
             "**Analyze** circuit behaviour with truth tables and timing diagrams",
             "**Develop** a digital system **applying** combinational and sequential logic"],
     "map": STD_MAP},
    {"codes": ["CSE224L"], "title": "Electronic Devices and Circuits Lab",
     "keys": ["electronic devices", "electronic circuit", "edc"], "type": "hardware", "status": "draft",
     "cos": ["**Describe** the characteristics of diodes, transistors and operational amplifiers",
             "**Construct** rectifier, amplifier and switching circuits on a breadboard",
             "**Analyze** measured voltages and waveforms to **Verify** circuit behaviour",
             "**Develop** an electronic circuit project **applying** device characteristics"],
     "map": STD_MAP},
    {"codes": [], "title": "Microprocessor and Interfacing Lab", "keys": ["microprocessor", "interfacing", "assembly"],
     "type": "hardware", "status": "draft",
     "cos": ["**Describe** microprocessor architecture and instruction sets",
             "**Write** assembly programs for arithmetic, logic and I/O operations",
             "**Analyze** interfacing requirements to **Connect** peripherals",
             "**Develop** a microcontroller-based system **applying** interfacing techniques"],
     "map": STD_MAP},
    {"codes": [], "title": "Embedded Systems and IoT Lab", "keys": ["embedded", "iot", "internet of things", "arduino"],
     "type": "hardware", "status": "draft",
     "cos": ["**Describe** microcontrollers, sensors, actuators and communication modules",
             "**Program** a microcontroller to read sensors and drive actuators",
             "**Analyze** system requirements to **Design** a circuit and its control logic",
             "**Develop** an embedded or IoT prototype **applying** hardware and software integration"],
     "map": STD_MAP},
]


def norm_code(c):
    return re.sub(r"[^A-Z0-9]", "", (c or "").upper())


def find(code=None, title=None):
    t = f" {(title or '').lower()} "
    if t.strip():  # the title the student gave wins: codes differ between batches
        for c in COURSES:
            if any(k in t for k in c["keys"]):
                return c, "title"
    nc = norm_code(code)
    if nc:
        for c in COURSES:
            if nc in [norm_code(x) for x in c["codes"]]:
                return c, "code"
    return None, None


def generic(title):
    return {"codes": [], "title": title or "[WRITE: course title]", "type": "software", "status": "draft",
            "cos": [f"**Define** the core concepts of {title or 'the course'}",
                    f"**Apply** the methods of {title or 'the course'} to solve given problems",
                    "**Analyze** a problem to **Design** a suitable solution",
                    "**Develop** a project for a real-world complex problem **applying** the course concepts"],
            "map": STD_MAP}


def snippet(c, code, how):
    cos = [{"co": f"CO{i + 1}", "statement": s} for i, s in enumerate(c["cos"])]
    pos = sorted({m["po"] for m in c["map"]}, key=lambda x: int(x[2:]))
    note = ("verified: copied from a DIU course outline" if c["status"] == "verified"
            else "draft: written from the course topic; replace with the course outline if the student has it")
    out = {
        "_lookup": f"matched by {how}" if how else "no catalogue entry: drafted from the title",
        "_status": note,
        "meta": {"course_code": code or (c["codes"][0] if c["codes"] else "[WRITE: course code]"),
                 "course_title": c["title"], "project_type": c["type"]},
        "front": {"co_statements": cos, "co_mapping": c["map"],
                  "po_statements": [{"po": p, "statement": PO_STATEMENTS[p]} for p in pos]},
    }
    if c.get("also"):
        out["_also"] = c["also"]
    return out


def main(argv=None):
    _notice_origin()
    ap = argparse.ArgumentParser(description="DIU course code -> COs, CO-PO mapping and PO statements.")
    ap.add_argument("code", nargs="?", help="course code, e.g. CSE222")
    ap.add_argument("--title", help="course title (used when the code is unknown)")
    ap.add_argument("--list", action="store_true", help="list the catalogue")
    ap.add_argument("--po", action="store_true", help="print the 12 program outcome statements")
    a = ap.parse_args(argv)
    if a.list:
        for c in COURSES:
            print(f"{', '.join(c['codes']) or '-':28} {c['title']} ({c['type']}, {c['status']})")
        return 0
    if a.po:
        for k, v in PO_STATEMENTS.items():
            print(f"{k}: {v}")
        return 0
    c, how = find(a.code, a.title)
    if c is None and not a.title:
        print(json.dumps({"_action": f"course code {a.code or '?'} is not in the catalogue: ask the student for the "
                          "exact course title (add it to the one intake message), then run again with --title. "
                          "Never print a bracket note such as [Confirm ...] on the cover."}, indent=1))
        return 2
    if c is None:
        c, how = generic(a.title), None
    print(json.dumps(snippet(c, a.code, how), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
