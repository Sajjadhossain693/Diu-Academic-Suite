#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
inventory.py  (diu-academic-suite)

Scans a student's project (folder or .zip: source code, images, SQL, Arduino sketches) and prints a
SHORT summary so Claude does not have to read every source file:

  * project type (software / hardware), languages, frameworks and libraries with versions
  * classes with fields, methods and inheritance (Java, C#, C++, Python, JS/TS, PHP, Kotlin, Dart)
  * database tables with keys (SQL CREATE TABLE)
  * module dependencies, C functions, Arduino pins and libraries (hardware components)
  * images found (name, size) and git authors (work distribution)
  * an evidence checklist: what the report needs, what is present, what is missing
  * ready-to-paste report.md blocks: class diagram, ERD, module graph, components table

  python inventory.py project.zip                  # summary + checklist (about 2-4 KB)
  python inventory.py project/ --drafts drafts.md  # also write draft diagram/table blocks

Repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "build", "dist", "target", "out", "bin", "obj", "venv", ".venv", "env",
             "__pycache__", ".idea", ".vscode", ".gradle", "vendor", ".next", "coverage", "Pods", ".dart_tool",
             "migrations"}
LANG = {".java": "Java", ".kt": "Kotlin", ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript",
        ".ts": "TypeScript", ".tsx": "TypeScript", ".php": "PHP", ".cs": "C#", ".cpp": "C++", ".cc": "C++",
        ".hpp": "C++", ".h": "C/C++ header", ".c": "C", ".ino": "Arduino C++", ".dart": "Dart", ".go": "Go",
        ".rb": "Ruby", ".swift": "Swift", ".html": "HTML", ".css": "CSS", ".sql": "SQL", ".m": "MATLAB"}
IMG = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
HW_LIBS = {  # header or import -> component name
    "Servo": "Servo motor (SG90)", "DHT": "DHT11/DHT22 temperature-humidity sensor",
    "LiquidCrystal_I2C": "16x2 LCD with I2C module", "LiquidCrystal": "16x2 LCD display",
    "Adafruit_SSD1306": "0.96 in OLED display (SSD1306)", "MFRC522": "RFID reader (RC522)",
    "SoftwareSerial": "Serial module (e.g. Bluetooth HC-05 / GSM SIM800L)", "TinyGPS": "GPS module (NEO-6M)",
    "TinyGPSPlus": "GPS module (NEO-6M)", "Keypad": "4x4 matrix keypad", "HX711": "Load cell with HX711 amplifier",
    "OneWire": "DS18B20 temperature sensor", "DallasTemperature": "DS18B20 temperature sensor",
    "ESP8266WiFi": "ESP8266 Wi-Fi board (NodeMCU)", "WiFi": "ESP32 Wi-Fi board", "BlynkSimpleEsp8266": "Blynk IoT app link",
    "BlynkSimpleEsp32": "Blynk IoT app link", "Stepper": "Stepper motor with driver", "AccelStepper": "Stepper motor with driver",
    "IRremote": "IR receiver and remote", "NewPing": "Ultrasonic sensor (HC-SR04)", "Ultrasonic": "Ultrasonic sensor (HC-SR04)",
    "RTClib": "Real-time clock (DS3231)", "SD": "Micro SD card module", "Adafruit_NeoPixel": "WS2812 RGB LED strip",
    "MPU6050": "MPU6050 accelerometer-gyroscope", "Firebase": "Firebase cloud link", "PubSubClient": "MQTT client",
    "RPi.GPIO": "Raspberry Pi GPIO", "gpiozero": "Raspberry Pi GPIO", "machine": "MicroPython board",
}
HW_WORDS = {"servo": "Servo motor (SG90)", "trig": "Ultrasonic sensor (HC-SR04)", "echo": "Ultrasonic sensor (HC-SR04)", "ldr": "LDR light sensor",
            "pir": "PIR motion sensor", "buzzer": "Buzzer", "relay": "Relay module", "led": "LED", "ir": "IR sensor",
            "soil": "Soil moisture sensor", "gas": "Gas sensor (MQ-2)", "mq": "Gas sensor (MQ series)",
            "flame": "Flame sensor", "pump": "Water pump", "fan": "DC fan", "motor": "DC motor with driver (L298N)",
            "rain": "Rain sensor", "water": "Water level sensor", "button": "Push button", "pot": "Potentiometer"}


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzEEKwjAQQNGrzAWaVATB7oQiuJFC8QBjGs2UJhOSiRDw8GbTjev/eePtAReDi/VkYC4kFr6ARRynATKuKy6Oc0YKp/OxJScS86D1m8SVpzLs9fx36ZFKt5vdbr5os000iaJkTeFjg3CqKtYWJ97qlZOHO4dGepsM4QYH1av+B0yTOYE="
__origin_sha256__ = "ef7b724ddeaf30eb04cc14565f3d5325d567d18f010d0e2aa057ba3b28519183"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e29727f647e65667e696f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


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


def _read(p, limit=400_000):
    try:
        return p.read_text(encoding="utf-8", errors="ignore")[:limit]
    except Exception:  # noqa
        return ""


def files_of(root):
    for p in root.rglob("*"):
        if p.is_file() and not any(part in SKIP_DIRS for part in p.relative_to(root).parts[:-1]):
            yield p


# ---------------------------------------------------------------- classes
CLASS_RE = {
    "java": re.compile(r"(?:public|abstract|final|\s)*\s*(class|interface|enum|record)\s+(\w+)(?:<[^>{]*>)?"
                       r"(?:\s+extends\s+([\w.<>, ]+?))?(?:\s+implements\s+([\w.<>, ]+?))?\s*\{"),
    "py": re.compile(r"^class\s+(\w+)\s*(?:\(([^)]*)\))?\s*:", re.M),
    "js": re.compile(r"class\s+(\w+)(?:\s+extends\s+([\w.]+))?\s*\{"),
    "cpp": re.compile(r"\b(class|struct)\s+(\w+)\s*(?::\s*(?:public|protected|private)?\s*([\w:]+))?\s*\{"),
    "php": re.compile(r"class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([\w, ]+))?\s*\{"),
    "dart": re.compile(r"class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+(?:with|implements)\s+([\w, ]+))?\s*\{"),
}
JAVA_FIELD = re.compile(r"^(private|protected|public)\s+(?:static\s+)?(?:final\s+)?(?:transient\s+|volatile\s+)?"
                        r"([\w<>\[\], ?.]+?)\s+(\w+)\s*(?:=.*)?$", re.S)
JAVA_METHOD = re.compile(r"^(public|protected|private)\s+(?:static\s+)?(?:final\s+)?(?:abstract\s+)?(?:synchronized\s+)?"
                         r"(?:<[^>]+>\s+)?([\w<>\[\], ?.]+?)\s+(\w+)\s*\(([^)]*)\)", re.S)
PY_METHOD = re.compile(r"^\s{4}def\s+(\w+)\s*\(([^)]*)\)", re.M)
PY_FIELD = re.compile(r"self\.(\w+)\s*=")
VIS = {"public": "+", "private": "-", "protected": "#"}


def _class_body(text, start):
    depth, i = 0, text.find("{", start)
    if i < 0:
        return ""
    j = i
    while j < len(text):
        c = text[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1:j]
        j += 1
    return text[i + 1:]


def _top_level(body):
    """Drop nested braces so method bodies do not leak fields."""
    out, depth = [], 0
    for ch in body:
        if ch == "{":
            depth += 1
            out.append(";" if depth == 1 else "")
            continue
        if ch == "}":
            depth -= 1
            continue
        if depth == 0:
            out.append(ch)
    return "".join(out)


def parse_classes(path, text):
    ext = path.suffix.lower()
    found = []
    if ext in (".java", ".kt", ".cs"):
        for m in CLASS_RE["java"].finditer(text):
            kind, name = m.group(1), m.group(2)
            body = _top_level(_class_body(text, m.end() - 1))
            stmts = [re.sub(r"@\w+(\([^)]*\))?\s*", "", x).strip() for x in body.split(";")]
            fields, methods, ctor = [], [], False
            for st in stmts:
                mm = JAVA_METHOD.match(st)
                if mm:
                    v, t, n = mm.group(1), mm.group(2).strip(), mm.group(3)
                    if n == name or t == name:
                        ctor = True
                    elif t not in ("new", "return"):
                        methods.append(f"{VIS.get(v, '~')} {n}(): {t}")
                    continue
                fm = JAVA_FIELD.match(st)
                if fm and "(" not in st.split("=")[0]:
                    fields.append(f"{VIS.get(fm.group(1), '~')} {fm.group(3)}: {fm.group(2).strip()}")
            found.append(dict(name=name, kind=kind, extends=(m.group(3) or "").split("<")[0].strip(),
                              implements=[x.strip().split("<")[0] for x in (m.group(4) or "").split(",") if x.strip()],
                              fields=fields, methods=methods, file=str(path), ctor=bool(ctor)))
    elif ext == ".py":
        for m in CLASS_RE["py"].finditer(text):
            name = m.group(1)
            nxt = CLASS_RE["py"].search(text, m.end())
            body = text[m.end(): nxt.start() if nxt else len(text)]
            bases = [b.strip() for b in (m.group(2) or "").split(",") if b.strip() and b.strip() != "object"]
            methods = [f"{'-' if n.startswith('_') and not n.startswith('__') else '+'} {n}()"
                       for n, _ in PY_METHOD.findall(body) if n != "__init__"]
            fields = sorted(set(PY_FIELD.findall(body)))
            found.append(dict(name=name, kind="class", extends=bases[0] if bases else "", implements=bases[1:],
                              fields=[f"{'-' if f.startswith('_') else '+'} {f}" for f in fields], methods=methods,
                              file=str(path)))
    elif ext in (".js", ".jsx", ".ts", ".tsx", ".php", ".dart", ".cpp", ".hpp", ".cc", ".h"):
        key = {"php": "php", "dart": "dart"}.get(ext[1:], "cpp" if ext in (".cpp", ".hpp", ".cc", ".h") else "js")
        for m in CLASS_RE[key].finditer(text):
            g = m.groups()
            name, base = (g[1], g[2]) if key == "cpp" else (g[0], g[1])
            body = _top_level(_class_body(text, m.end() - 1))
            methods = sorted(set(re.findall(r"^\s*(?:public\s+|private\s+|protected\s+|static\s+|async\s+|function\s+|virtual\s+)*"
                                            r"[\w<>:*&]*\s*(\w+)\s*\([^;{)]*\)\s*(?:const\s*)?[;{]?", body, re.M)) -
                             {"if", "for", "while", "switch", "return", "catch", name})
            found.append(dict(name=name, kind="class", extends=(base or "").split("::")[-1], implements=[],
                              fields=[], methods=[f"+ {x}()" for x in methods[:8]], file=str(path)))
    return found


# ---------------------------------------------------------------- SQL
def parse_sql(text):
    tables = []
    for m in re.finditer(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?(\w+)[`\"\]]?\s*\((.*?)\)\s*(?:ENGINE|;|\Z)",
                         text, re.I | re.S):
        name, body = m.group(1), m.group(2)
        cols, pks, fks = [], set(), {}
        for line in re.split(r",\s*\n|,(?![^()]*\))", body):
            line = line.strip()
            if not line:
                continue
            up = line.upper()
            pk = re.search(r"PRIMARY\s+KEY\s*\(([^)]+)\)", line, re.I)
            if pk:
                pks |= {c.strip(" `\"[]") for c in pk.group(1).split(",")}
                continue
            fk = re.search(r"FOREIGN\s+KEY\s*\(([^)]+)\)\s*REFERENCES\s+[`\"\[]?(\w+)", line, re.I)
            if fk:
                fks[fk.group(1).strip(" `\"[]")] = fk.group(2)
                continue
            if up.startswith(("KEY ", "INDEX ", "UNIQUE ", "CONSTRAINT ", "CHECK ")):
                continue
            c = re.match(r"[`\"\[]?(\w+)[`\"\]]?\s+\w+", line)
            if c:
                cols.append(c.group(1))
                if "PRIMARY KEY" in up:
                    pks.add(c.group(1))
                r = re.search(r"REFERENCES\s+[`\"\[]?(\w+)", line, re.I)
                if r:
                    fks[c.group(1)] = r.group(1)
        tables.append(dict(name=name, cols=cols, pks=pks, fks=fks))
    return tables


# ---------------------------------------------------------------- scan
def scan(root):
    info = dict(langs=Counter(), loc=Counter(), classes=[], tables=[], images=[], manifests={}, deps=[],
                imports=defaultdict(set), packages={}, c_funcs=[], pins=[], hw=set(), hw_libs=set(), files=0)
    for p in files_of(root):
        ext = p.suffix.lower()
        rel = p.relative_to(root)
        info["files"] += 1
        if ext in IMG:
            try:
                from PIL import Image
                with Image.open(p) as im:
                    size = f"{im.width}x{im.height}"
            except Exception:  # noqa
                size = "?"
            info["images"].append((str(rel), size))
            continue
        name = p.name.lower()
        if name in ("package.json", "pom.xml", "build.gradle", "build.gradle.kts", "requirements.txt", "composer.json",
                    "pubspec.yaml", "platformio.ini", "pyproject.toml", "go.mod", "gemfile", "cargo.toml"):
            info["manifests"][name] = _read(p, 20000)
            continue
        if ext not in LANG:
            continue
        text = _read(p)
        lang = LANG[ext]
        info["langs"][lang] += 1
        info["loc"][lang] += text.count("\n") + 1
        if ext == ".sql":
            info["tables"] += parse_sql(text)
            continue
        info["classes"] += parse_classes(rel, text)
        # dependencies between modules / packages
        if ext == ".java":
            pk = re.search(r"^\s*package\s+([\w.]+);", text, re.M)
            if pk:
                info["packages"][str(rel)] = pk.group(1)
                for imp in re.findall(r"^\s*import\s+(?:static\s+)?([\w.]+)\.\w+;", text, re.M):
                    info["imports"][pk.group(1)].add(imp)
            for imp in re.findall(r"^\s*import\s+([\w.]+)", text, re.M):
                if imp.startswith(("javax.swing", "java.sql", "javafx", "org.springframework", "jakarta")):
                    info["deps"].append(imp.split(".")[0] + "." + imp.split(".")[1])
        elif ext == ".py":
            mod = rel.with_suffix("").as_posix().replace("/", ".")
            for imp in re.findall(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", text, re.M):
                info["imports"][mod].add(imp[0] or imp[1])
                top = (imp[0] or imp[1]).split(".")[0]
                if top in HW_LIBS:
                    info["hw_libs"].add(HW_LIBS[top])
        elif ext in (".js", ".jsx", ".ts", ".tsx"):
            mod = rel.with_suffix("").as_posix()
            for imp in re.findall(r"(?:from\s+|require\()\s*['\"]([^'\"]+)['\"]", text):
                info["imports"][mod].add(imp)
        if ext in (".c", ".cpp", ".ino", ".h", ".cc"):
            for inc in re.findall(r"#include\s*[<\"]([\w./]+)\.h[>\"]", text):
                info["imports"][str(rel)].add(inc)
                if inc in HW_LIBS:
                    info["hw_libs"].add(HW_LIBS[inc])
            if ext in (".c", ".ino", ".cpp"):
                info["c_funcs"] += [f"{n}()" for n in re.findall(r"^\s*(?:static\s+)?(?:unsigned\s+)?[\w*]+\s+\**(\w+)\s*\([^;)]*\)\s*\{",
                                                                 text, re.M) if n not in ("if", "while", "for", "switch")]
            if ext == ".ino" or "Arduino.h" in text or "pinMode" in text:
                info["hw"].add("Arduino-compatible board")
                for nm, pin in re.findall(r"#define\s+(\w+)\s+(A?\d+)\b", text) + \
                        re.findall(r"(?:const\s+)?(?:int|byte|uint8_t)\s+(\w+)\s*=\s*(A?\d+)\s*;", text):
                    info["pins"].append((nm, pin))
                for mode_ in re.findall(r"pinMode\(\s*(\w+)\s*,\s*(INPUT|OUTPUT|INPUT_PULLUP)", text):
                    info["pins"].append(mode_)
                for obj, pin in re.findall(r"(\w+)\.attach\(\s*(\d+)", text):   # Servo objects
                    info["pins"].append(("servo_" + obj, pin))
    for nm, _ in info["pins"]:
        low = nm.lower()
        for w, comp in HW_WORDS.items():
            if re.search(rf"(^|_){w}(\d|_|$)", low) or low.startswith(w):
                info["hw"].add(comp)
    info["hw"] |= info["hw_libs"]
    # framework hints from manifests
    fw = []
    pj = info["manifests"].get("package.json")
    if pj:
        try:
            d = json.loads(pj)
            deps = {**d.get("dependencies", {}), **d.get("devDependencies", {})}
            fw += [f"{k} {v}" for k, v in deps.items() if k in ("react", "next", "vue", "express", "@angular/core",
                                                                   "mongoose", "mysql2", "firebase", "react-native",
                                                                   "tailwindcss", "vite", "socket.io", "prisma", "electron")]
        except json.JSONDecodeError:
            pass
    pom = info["manifests"].get("pom.xml", "")
    fw += [f"{a} {v}" for a, v in re.findall(r"<artifactId>([\w.\-]+)</artifactId>\s*<version>([\w.\-]+)</version>", pom)][:8]
    rq = info["manifests"].get("requirements.txt", "")
    fw += [l.strip() for l in rq.splitlines() if l.strip() and not l.startswith("#")][:10]
    pio = info["manifests"].get("platformio.ini", "")
    if pio:
        info["hw"].add("Board: " + ",".join(re.findall(r"board\s*=\s*(\S+)", pio)))
    fw += sorted(set(info["deps"]))
    info["frameworks"] = fw
    return info


def git_authors(root):
    if not (root / ".git").exists():
        return []
    try:
        out = subprocess.run(["git", "-C", str(root), "shortlog", "-sne", "HEAD"], capture_output=True, text=True,
                             timeout=20).stdout
        return [l.strip() for l in out.splitlines() if l.strip()][:10]
    except Exception:  # noqa
        return []


# ---------------------------------------------------------------- drafts
def class_diagram(classes, limit=10):
    names = {c["name"] for c in classes}
    # keep the most connected classes
    score = Counter()
    for c in classes:
        score[c["name"]] += len(c["fields"]) + len(c["methods"]) + 1
        if c["extends"] in names:
            score[c["extends"]] += 3
        for i in c["implements"]:
            if i in names:
                score[i] += 2
    keep = {n for n, _ in score.most_common(limit)}
    cl, rel = [], []
    for c in classes:
        if c["name"] not in keep or any(x["name"] == c["name"] for x in cl):
            continue
        item = {"name": c["name"], "attributes": c["fields"][:5], "methods": c["methods"][:5]}
        if c["kind"] in ("interface",):
            item["stereotype"] = "interface"
        cl.append(item)
        if c["extends"] in keep:
            rel.append({"from": c["name"], "to": c["extends"], "type": "inheritance"})
        for i in c["implements"]:
            if i in keep:
                rel.append({"from": c["name"], "to": i, "type": "realization"})
        for f in c["fields"]:
            t = f.split(":")[-1]
            for other in keep:
                if other != c["name"] and re.search(rf"\b{other}\b", t) and \
                        not any(r_["from"] == other and r_["to"] == c["name"] for r_ in rel):
                    many = bool(re.search(r"List|Set|Map|\[\]|Collection", t))
                    rel.append({"from": c["name"], "to": other, "type": "association",
                                "from_mult": "1", "to_mult": "0..*" if many else "1"})
    return {"kind": "class", "classes": cl, "relationships": rel}


def erd(tables, limit=8):
    ents, rels = [], []
    names = {t["name"].lower(): t["name"] for t in tables}
    for t in tables[:limit]:
        attrs = []
        for c in t["cols"][:7]:
            tag = "PK " if c in t["pks"] else ("FK " if c in t["fks"] else "")
            attrs.append(tag + c)
        ents.append({"name": t["name"], "attributes": attrs})
        for col, ref in t["fks"].items():
            if ref.lower() in names:
                rels.append({"from": names[ref.lower()], "to": t["name"], "card": "1:N", "label": "has"})
    return {"kind": "erd", "entities": ents, "relationships": rels}


def module_graph(info, limit=12):
    pk = sorted(set(info["packages"].values()))
    if len(pk) >= 2:
        short = {p: p.split(".")[-1] for p in pk}
        nodes = [{"id": f"m{i}", "label": short[p]} for i, p in enumerate(pk[:limit])]
        ids = {p: f"m{i}" for i, p in enumerate(pk[:limit])}
        edges = []
        for src, imps in info["imports"].items():
            for imp in imps:
                if src in ids and imp in ids and src != imp:
                    edges.append({"from": ids[src], "to": ids[imp]})
        return {"kind": "module", "nodes": nodes, "edges": edges}
    return None


OUTPUT_WORDS = ("servo", "buzzer", "led", "lcd", "oled", "display", "relay", "motor", "pump", "fan", "strip", "stepper")


def wiring_diagram(info):
    """Block (wiring) diagram: inputs -> controller -> outputs, edges labelled with the pins found in the code."""
    comps = sorted(c for c in info["hw"] if not c.startswith("Board:") and c != "Arduino-compatible board"
                   and "app link" not in c and "cloud" not in c.lower() and "client" not in c.lower())
    board = next((c[7:] for c in info["hw"] if c.startswith("Board:")), "Microcontroller (Arduino)")
    pins = {}
    for n, v in info["pins"]:
        if re.match(r"^A?\d+$", v):
            pins[n.lower()] = v
    nodes = [{"id": "mcu", "label": board, "layer": "Controller"}]
    edges, k = [], 0
    for c in comps:
        k += 1
        cid = f"c{k}"
        out = any(w in c.lower() for w in OUTPUT_WORDS)
        nodes.append({"id": cid, "label": c.split(" (")[0] if len(c) > 28 else c, "layer": "Output" if out else "Input and Power"})
        keys = [w for w, comp in HW_WORDS.items() if comp == c] or [c.split()[0].lower()]
        pin = ", ".join(sorted({f"{'D' if not v.startswith('A') else ''}{v}" for n, v in pins.items()
                                if any(kk in n for kk in keys)}))
        if not pin and "I2C" in c:
            pin = "SDA A4, SCL A5"
        e = {"from": "mcu", "to": cid} if out else {"from": cid, "to": "mcu"}
        if pin:
            e["label"] = pin
        edges.append(e)
    nodes.append({"id": "pwr", "label": "Power supply", "layer": "Input and Power"})
    edges.append({"from": "pwr", "to": "mcu", "label": "5 V / GND"})
    return {"kind": "component", "layers": ["Input and Power", "Controller", "Output"], "nodes": nodes, "edges": edges}


def components_table(info):
    comps = sorted(c for c in info["hw"] if not c.startswith("Board:"))
    board = [c for c in info["hw"] if c.startswith("Board:")]
    rows = []
    if board or "Arduino-compatible board" in comps:
        rows.append(["Microcontroller board", (board[0][7:] if board else "[WRITE: e.g. Arduino Uno R3]"), "1",
                     "Runs the control program", "[WRITE]", "[WRITE]"])
    for c in comps:
        if c == "Arduino-compatible board":
            continue
        rows.append([c, "[WRITE: model]", "[WRITE]", "[WRITE: purpose]", "[WRITE]", "[WRITE]"])
    rows += [["Breadboard and jumper wires", "-", "1 set", "Connections", "[WRITE]", "[WRITE]"],
             ["Power supply", "[WRITE: e.g. 9 V battery / 5 V adapter]", "1", "Powers the circuit", "[WRITE]", "[WRITE]"]]
    head = "Table: Components Used {#components kind=components}\n| Component | Model/Specification | Qty | Purpose | Unit Price (BDT) | Total (BDT) |\n|---|---|---|---|---|---|"
    return head + "\n" + "\n".join("| " + " | ".join(r) + " |" for r in rows)


# ---------------------------------------------------------------- report
def checklist(info, ptype, provided):
    imgs = [n.lower() for n, _ in info["images"]]
    has = lambda *ws: any(any(w in n for w in ws) for n in imgs)
    code = sum(info["langs"].values()) > 0
    if ptype == "hardware":
        items = [
            ("Photos of the hardware in different states (off / working / each condition)",
             len([n for n in imgs if not re.search(r"circuit|schematic|screen|app", n)]) >= 2, "student must photograph (placeholder frames until then)"),
            ("Circuit diagram (Fritzing / Tinkercad / Proteus)", has("circuit", "schematic", "fritzing", "wiring"),
             "student exports it; Claude adds a generated wiring block diagram meanwhile"),
            ("Controlling code", code, "student uploads the sketch or firmware"),
            ("Screenshots of the control app (if any)", has("app", "screen", "blynk"), "only if the project has an app"),
            ("Components used", bool(info["hw"]), "drafted from the code; student confirms models and quantities"),
            ("Cost analysis", "cost" in provided, "Claude fills approximate BDT prices marked 'approx.'; student confirms"),
            ("Work distribution", bool(git_authors_cache) or "team" in provided, "ask who did what"),
        ]
    else:
        items = [
            ("Source code", code, "student uploads the project folder or zip"),
            ("Screenshots of the running application", bool(info["images"]), "student takes screenshots (placeholder frames until then)"),
            ("UML class diagram", bool(info["classes"]), "generated from the code" if info["classes"] else
             "not applicable (procedural code): use flowchart/activity and DFD"),
            ("Layered architecture / component diagram", code, "drafted by Claude from the folder structure"),
            ("Activity and sequence diagrams", code, "drafted by Claude from the main use cases in the code"),
            ("DFD (context / level 1)", code, "drafted by Claude from inputs, outputs and stores"),
            ("ERD", bool(info["tables"]) or bool(info["classes"]), "from SQL tables" if info["tables"] else
             "from entity classes (no SQL found)"),
            ("Work distribution", bool(git_authors_cache) or "team" in provided, "ask who built which module"),
            ("Cost analysis / project management", "cost" in provided, "Claude drafts it (hosting, tools, hours) marked 'approx.'"),
        ]
    return items


git_authors_cache = []


def main(argv=None):
    _notice_origin()
    global git_authors_cache
    ap = argparse.ArgumentParser(description="Short inventory of a student project for the DIU report.")
    ap.add_argument("path", help="project folder or .zip")
    ap.add_argument("--type", choices=["software", "hardware"], help="override the detected project type")
    ap.add_argument("--provided", default="", help="comma list of facts already given in chat, e.g. team,cost")
    ap.add_argument("--drafts", metavar="OUT.md", help="write ready-to-paste report.md blocks")
    a = ap.parse_args(argv)
    src = Path(a.path)
    tmp = None
    if src.suffix.lower() == ".zip":
        tmp = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(src) as z:
            for m in z.infolist():
                if ".." in Path(m.filename).parts or m.filename.startswith("/"):
                    continue
                z.extract(m, tmp.name)
        src = Path(tmp.name)
    info = scan(src)
    git_authors_cache = git_authors(src)
    ptype = a.type or ("hardware" if info["hw"] else "software")
    provided = {x.strip() for x in a.provided.split(",") if x.strip()}
    P = print
    P(f"PROJECT TYPE: {ptype}   files scanned: {info['files']}")
    P("LANGUAGES: " + (", ".join(f"{l} ({n} files, {info['loc'][l]} lines)" for l, n in info["langs"].most_common()) or "none"))
    if info["frameworks"]:
        P("FRAMEWORKS/LIBRARIES: " + ", ".join(info["frameworks"][:14]))
    if info["classes"]:
        P(f"CLASSES ({len(info['classes'])}): " + "; ".join(
            c["name"] + (f" extends {c['extends']}" if c["extends"] else "") +
            (f" [{len(c['fields'])}f/{len(c['methods'])}m]") for c in info["classes"][:25]))
    if info["tables"]:
        P("DB TABLES: " + "; ".join(f"{t['name']}({', '.join(t['cols'][:6])})" for t in info["tables"][:12]))
    if info["c_funcs"] and not info["classes"]:
        P("FUNCTIONS: " + ", ".join(sorted(set(info["c_funcs"]))[:25]))
    if info["pins"]:
        pins = {}
        for n, v in info["pins"]:
            pins.setdefault(n, []).append(v)
        P("PINS: " + ", ".join(f"{n}={'/'.join(v)}" for n, v in list(pins.items())[:20]))
    if info["hw"]:
        P("HARDWARE (detected): " + "; ".join(sorted(info["hw"])))
    if info["images"]:
        P(f"IMAGES ({len(info['images'])}): " + ", ".join(f"{n} [{s}]" for n, s in info["images"][:20]))
    if git_authors_cache:
        P("GIT AUTHORS: " + "; ".join(git_authors_cache))
    P("")
    P("EVIDENCE CHECKLIST")
    for name, ok, how in checklist(info, ptype, provided):
        P(f"  [{'x' if ok else ' '}] {name}" + ("" if ok else f"  -> {how}"))
    if a.drafts:
        out = [f"<!-- drafts generated by inventory.py from {Path(a.path).name}; check names before use -->"]
        if info["classes"]:
            out += ['```diagram id=class title="Class Diagram"', json.dumps(class_diagram(info["classes"]), separators=(",", ":")), "```"]
        if info["tables"]:
            out += ['```diagram id=erd title="Entity-Relationship Diagram"', json.dumps(erd(info["tables"]), separators=(",", ":")), "```"]
        mg = module_graph(info)
        if mg:
            out += ['```diagram id=modules title="Module Graph"', json.dumps(mg, separators=(",", ":")), "```"]
        if ptype == "hardware":
            out += ['```diagram id=wiring title="Block Diagram of the Circuit Connections"',
                    json.dumps(wiring_diagram(info), separators=(",", ":")), "```", "", components_table(info)]
        Path(a.drafts).write_text("\n".join(out) + "\n", encoding="utf-8")
        P(f"\ndrafts written to {a.drafts} ({len(out) - 1} blocks)")
    if tmp:
        tmp.cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
