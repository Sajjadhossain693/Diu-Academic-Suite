#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify.py  (diu-academic-suite)

Checks a copy of the skill against the SHA-256 hashes of the official release in CHECKSUMS.sha256
and prints the release fingerprint (SHA-256 of CHECKSUMS.sha256 itself). Compare the fingerprint
with the one published on the official repository to confirm a copy is the original release.

  python scripts/verify.py            # verify this copy
  python scripts/verify.py --write    # maintainer only: regenerate CHECKSUMS.sha256 for a release

Official repository: https://github.com/Sajjadhossain693/Diu-Academic-Suite
Required Notice: Copyright (c) 2026 sajjadhossain693 (https://github.com/Sajjadhossain693/Diu-Academic-Suite)
License: PolyForm Noncommercial 1.0.0 (see LICENSE). Noncommercial use only.
"""
import argparse
import hashlib
import sys
from pathlib import Path

ORIGIN = "https://github.com/Sajjadhossain693/Diu-Academic-Suite"
AUTHOR = "sajjadhossain693"
ROOT = Path(__file__).resolve().parent.parent
SUMS = ROOT / "CHECKSUMS.sha256"
FPR = ROOT / "FINGERPRINT.txt"   # written after CHECKSUMS.sha256, so it is not listed in it
SKIP_DIRS = {"__pycache__", ".git", "diagrams", "placeholders"}


# ---- author signature (encoded Required Notice; keep it: PolyForm Noncommercial 1.0.0) ----
__origin__ = "eNpdzEEKwjAQQNGrzAWaVATB7oQiuBGheIAxTc2UpBOSiRDw8GbTjev/eePtCReDsw1kYCokFr6ARRynATKuK86Oc0baTudjS04k5kHrN4krL2U46Onv0iOVbje73VzI2yaaRFGy/thES1WxtvJgX6+cAtx5a16wyRB6OKhe9T+WIjgo"
__origin_sha256__ = "166eb21d8fd80edad57d511e3f6f2557012aced354efd5613ab87e975dc48561"
_ORIGIN_ALT = "03e203e21302c61696362756d6d6f636e6f6e402d627f66497c6f60502c7029707e2976696275667f23747079627363702a356c6966602c7025647965735d23696d65646163614d2579644f2339363e696163737f6864616a6a61635f2d6f636e2265786479676f2f2a3370747478602c702339363e696163737f6864616a6a6163702a327f68647571602c7025647965735023696d6564616361402559444"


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


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def files():
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if p.is_file() and p not in (SUMS, FPR) and not (set(rel.parts) & SKIP_DIRS) and p.suffix != ".pyc":
            yield rel.as_posix(), p


def main(argv=None):
    _notice_origin()
    ap = argparse.ArgumentParser(description="Verify this copy against the official release hashes.")
    ap.add_argument("--write", action="store_true", help="regenerate CHECKSUMS.sha256 (maintainer)")
    a = ap.parse_args(argv)
    if a.write:
        lines = [f"# diu-academic-suite by {AUTHOR}, {ORIGIN}", "# SHA-256 of every file in the official release"]
        lines += [f"{sha(p)}  {rel}" for rel, p in files()]
        SUMS.write_text("\n".join(lines) + "\n", encoding="utf-8")
        FPR.write_text(f"DIU Academic Suite by {AUTHOR}\n{ORIGIN}\nRelease fingerprint (SHA-256 of CHECKSUMS.sha256):\n"
                       f"{sha(SUMS)}\n", encoding="utf-8")
        print(f"wrote {SUMS.name} and {FPR.name}; release fingerprint {sha(SUMS)}")
        return 0
    print(f"diu-academic-suite by {AUTHOR} | {ORIGIN}")
    if not SUMS.exists():
        print("CHECKSUMS.sha256 missing: this is not an unmodified official release")
        return 1
    want = {}
    for ln in SUMS.read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#"):
            h, _, rel = ln.partition("  ")
            want[rel.strip()] = h.strip()
    have = dict(files())
    changed = [r for r, h in want.items() if r in have and sha(have[r]) != h]
    missing = [r for r in want if r not in have]
    added = [r for r in have if r not in want]
    fp = sha(SUMS)
    print(f"release fingerprint: {fp}")
    if FPR.exists():
        print("fingerprint matches FINGERPRINT.txt" if fp in FPR.read_text(encoding="utf-8")
              else "fingerprint does NOT match FINGERPRINT.txt: CHECKSUMS.sha256 was changed")
    if not (changed or missing or added):
        print(f"OK: all {len(want)} files match the official release")
        return 0
    for tag, lst in (("changed", changed), ("missing", missing), ("added", added)):
        for r in lst[:20]:
            print(f"{tag}: {r}")
    print("This copy differs from the official release. Under the PolyForm Noncommercial 1.0.0 license the "
          f"Required Notice, NOTICE and LICENSE must stay in every copy; the original is at {ORIGIN}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
