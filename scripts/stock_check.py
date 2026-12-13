#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
"""Rebuild an LCSC / JLCPCB stock-and-price check for the Rev E JLC BOM.

Public, unauthenticated endpoints only. Does not log in or place an order.
Writes outputs/jlcpcb/stock_check_YYYY-MM-DD.csv (default: today).

Sources:
  * JLCPCB SMT search  — assembly stock, Basic/Extended/Preferred, JLC unit price
    POST https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList
  * LCSC product detail — LCSC warehouse stock, lifecycle, LCSC unit price, official alternates
    GET  https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=Cxxxxx

The earlier Rev E helper lived at revE_research/jl.py (and jl.sh)
and only hit the JLC SMT API. This script wraps that same JLC call and adds the LCSC
detail lookup so both stocks can be recorded.

Usage:
  python3 scripts/stock_check.py
  python3 scripts/stock_check.py --bom path/to/BOM.csv --out path/to/out.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOM = ROOT / "outputs" / "jlcpcb" / "xiao-c5-wardriver-carrier-revE_JLCPCB_BOM.csv"
DEFAULT_OUT = ROOT / "outputs" / "jlcpcb" / f"stock_check_{datetime.date.today().isoformat()}.csv"

JLC_SEARCH = (
    "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
)
LCSC_DETAIL = "https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}"

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
BOARDS = 5
SLEEP_S = 0.35
RETRIES = 3

# productCycle values that mean the part should not be used as-is
OBSOLETE_CYCLES = {
    "stop_product",
    "stop-product",
    "obsolete",
    "eol",
    "end_of_life",
    "discontinued",
    "sold_out",
    "sold-out",
}


def _request(url: str, data: bytes | None = None, timeout: int = 30) -> dict:
    headers = {
        "User-Agent": UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    last_err: Exception | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
            last_err = e
            time.sleep(1.2 * attempt)
    raise RuntimeError(f"request failed after {RETRIES} tries: {url}: {last_err}")


def jlc_search(keyword: str, page_size: int = 10) -> list[dict]:
    payload = json.dumps(
        {"keyword": keyword, "currentPage": 1, "pageSize": page_size}
    ).encode()
    d = _request(JLC_SEARCH, data=payload)
    page = ((d.get("data") or {}).get("componentPageInfo") or {})
    return list(page.get("list") or [])


def jlc_by_code(code: str) -> dict | None:
    for row in jlc_search(code, page_size=5):
        if (row.get("componentCode") or "").upper() == code.upper():
            return row
    return None


def lcsc_detail(code: str) -> dict | None:
    d = _request(LCSC_DETAIL.format(code=code.upper()))
    if d.get("code") != 200:
        return None
    res = d.get("result")
    return res if isinstance(res, dict) else None


def price_at_jlc(breaks: list[dict], qty: int) -> float | None:
    if not breaks:
        return None
    for b in sorted(breaks, key=lambda x: int(x.get("startNumber") or 0)):
        start = int(b.get("startNumber") or 0)
        end = int(b.get("endNumber") or -1)
        if qty >= start and (end == -1 or qty <= end):
            p = b.get("productPrice")
            return float(p) if p is not None else None
    p = breaks[0].get("productPrice")
    return float(p) if p is not None else None


def price_at_lcsc(breaks: list[dict], qty: int) -> float | None:
    if not breaks:
        return None
    chosen = None
    for b in sorted(breaks, key=lambda x: int(x.get("ladder") or 0)):
        if qty >= int(b.get("ladder") or 0):
            chosen = b
    if chosen is None:
        chosen = min(breaks, key=lambda x: int(x.get("ladder") or 0))
    p = chosen.get("usdPrice")
    if p is None:
        p = chosen.get("productPrice")
    return float(p) if p is not None else None


def library_label(jlc_row: dict | None) -> str:
    if not jlc_row:
        return "UNKNOWN"
    lib = (jlc_row.get("componentLibraryType") or "").lower()
    pref = bool(jlc_row.get("preferredComponentFlag"))
    if lib == "base":
        return "Basic"
    if pref:
        return "Preferred"
    if lib == "expand":
        return "Extended"
    return lib or "UNKNOWN"


def ext_fee_applies(label: str) -> str:
    # Preferred Extended parts do not add the per-unique-part setup fee.
    return "yes" if label == "Extended" else "no"


def qty_per_board(designators: str) -> int:
    refs = [p.strip() for p in designators.split(",") if p.strip()]
    return len(refs)


def norm_pkg(s: str | None) -> str:
    return re.sub(r"[\s,;]+", "", (s or "").lower())


def same_package(a: str | None, b: str | None) -> bool:
    na, nb = norm_pkg(a), norm_pkg(b)
    if not na or not nb:
        return False
    return na == nb or na in nb or nb in na


def is_obsolete(cycle: str | None) -> bool:
    return (cycle or "").strip().lower() in OBSOLETE_CYCLES


def flags_for(jlc_stock, lcsc_stock, qty5, cycle) -> list[str]:
    flags = []
    if is_obsolete(cycle):
        flags.append("OBSOLETE")
    jlc_n = None if jlc_stock is None else int(jlc_stock)
    lcsc_n = None if lcsc_stock is None else int(lcsc_stock)
    if jlc_n == 0 or lcsc_n == 0:
        flags.append("OUT_OF_STOCK")
    low = False
    if jlc_n is not None and jlc_n < qty5:
        low = True
    if lcsc_n is not None and lcsc_n < qty5:
        low = True
    if low and "OUT_OF_STOCK" not in flags:
        flags.append("LOW_STOCK")
    if jlc_stock is None and lcsc_stock is None:
        flags.append("LOOKUP_FAILED")
    return flags


def summarize_jlc(row: dict) -> dict:
    prices = row.get("componentPrices") or []
    return {
        "code": row.get("componentCode") or "",
        "mpn": row.get("componentModelEn") or "",
        "pkg": row.get("componentSpecificationEn") or "",
        "desc": (row.get("describe") or "")[:160],
        "stock": row.get("stockCount"),
        "lib": library_label(row),
        "prices": prices,
    }


def lcsc_params(detail: dict) -> dict:
    out = {}
    for p in detail.get("paramVOList") or []:
        k = (p.get("paramNameEn") or "").strip()
        v = (p.get("paramValueEn") or "").strip()
        if k:
            out[k] = v
    return out


def pin_compatible_score(orig_jlc: dict | None, orig_lcsc: dict | None, cand_jlc: dict, cand_lcsc: dict | None) -> tuple[int, str]:
    """Rough pin-compatibility score and a short reason. Higher is better."""
    score = 0
    notes = []
    orig_pkg = (orig_jlc or {}).get("componentSpecificationEn") or (
        (orig_lcsc or {}).get("encapStandard") if orig_lcsc else ""
    )
    cand_pkg = cand_jlc.get("componentSpecificationEn") or (
        (cand_lcsc or {}).get("encapStandard") if cand_lcsc else ""
    )
    if same_package(orig_pkg, cand_pkg):
        score += 40
        notes.append(f"same package ({cand_pkg})")
    elif cand_pkg and orig_pkg:
        notes.append(f"package {cand_pkg} vs {orig_pkg}")
    else:
        notes.append(f"package {cand_pkg or '?'}")

    # Prefer through-hole vs SMD to match the original.
    orig_is_smd = bool(re.search(r"\bsmd\b|surface mount", (orig_pkg or "").lower()))
    cand_is_smd = bool(re.search(r"\bsmd\b|surface mount", (cand_pkg or "").lower()))
    if orig_pkg and orig_is_smd == cand_is_smd:
        score += 10
    elif orig_pkg and orig_is_smd != cand_is_smd:
        score -= 50
        notes.append("SMD/TH mismatch")

    op = lcsc_params(orig_lcsc) if orig_lcsc else {}
    cp = lcsc_params(cand_lcsc) if cand_lcsc else {}
    for key in (
        "Pitch",
        "Number of Pins",
        "Holes Structure",
        "Number of Rows",
        "Holes Direction",
        "Insulation Height",
        "Mounting Type",
        "PIN Length",
    ):
        if op.get(key) and cp.get(key):
            if op[key] == cp[key]:
                score += 8
            else:
                score -= 4 if key != "Insulation Height" else 15
                notes.append(f"{key} {cp[key]} vs {op[key]}")

    orig_mpn = ((orig_jlc or {}).get("componentModelEn") or (orig_lcsc or {}).get("productModel") or "")
    cand_mpn = cand_jlc.get("componentModelEn") or (cand_lcsc or {}).get("productModel") or ""
    # Same MPN family (e.g. TPS61236PRWLR vs TPS61236PRWLT) is a strong match.
    core = re.sub(r"[^A-Z0-9]+", "", orig_mpn.upper())
    core_c = re.sub(r"[^A-Z0-9]+", "", cand_mpn.upper())
    if core and core_c and (core.startswith(core_c[:10]) or core_c.startswith(core[:10])):
        score += 20
        notes.append("same MPN family")

    return score, "; ".join(notes)


def pick_alternative(
    code: str,
    mpn: str,
    qty5: int,
    orig_jlc: dict | None,
    orig_lcsc: dict | None,
) -> dict | None:
    """Find a pin-compatible in-stock alternative. Does not change the design."""
    candidates: list[tuple[int, dict, dict | None, str]] = []
    seen = {code.upper()}

    def consider(jlc_row: dict, lcsc_row: dict | None, why: str) -> None:
        c = (jlc_row.get("componentCode") or "").upper()
        if not c or c in seen:
            return
        seen.add(c)
        stock = jlc_row.get("stockCount")
        if stock is None or int(stock) < qty5:
            return
        score, reason = pin_compatible_score(orig_jlc, orig_lcsc, jlc_row, lcsc_row)
        if score < 30:
            return
        candidates.append((score, jlc_row, lcsc_row, f"{why}; {reason}"))

    # Official LCSC cross-references first.
    for alt in (orig_lcsc or {}).get("alternatePartList") or []:
        ac = alt.get("productCode")
        if not ac:
            continue
        time.sleep(SLEEP_S)
        jr = jlc_by_code(ac)
        time.sleep(SLEEP_S)
        lr = lcsc_detail(ac) or alt
        if jr:
            consider(jr, lr if isinstance(lr, dict) else None, "LCSC official alternate")
        time.sleep(SLEEP_S)

    # JLC keyword searches: exact MPN, then a cleaned family token.
    queries = []
    if mpn:
        queries.append(mpn)
        family = re.split(r"[(\s]", mpn)[0].strip()
        if family and family != mpn:
            queries.append(family)
    # Socket-style MPN: also search the 1x7 / 2.54 female header pattern.
    if re.search(r"PM2\.54-1[*x]7", mpn, re.I):
        queries.append("PM2.54-1x7P")
    for q in queries:
        time.sleep(SLEEP_S)
        for row in jlc_search(q, page_size=10):
            # Fetch LCSC params only for promising same-package rows later if needed.
            consider(row, None, f"JLC search {q!r}")

    if not candidates:
        return None

    # Enrich the top few with LCSC detail so height / pin params can break ties.
    candidates.sort(key=lambda t: t[0], reverse=True)
    enriched = []
    for score, jr, lr, why in candidates[:6]:
        if lr is None:
            time.sleep(SLEEP_S)
            try:
                lr = lcsc_detail(jr.get("componentCode"))
            except Exception:
                lr = None
            score, reason = pin_compatible_score(orig_jlc, orig_lcsc, jr, lr)
            why = why.split(";")[0] + "; " + reason
        enriched.append((score, jr, lr, why))
    enriched.sort(key=lambda t: (t[0], int(t[1].get("stockCount") or 0)), reverse=True)
    score, jr, lr, why = enriched[0]
    if score < 30:
        return None
    qty_for_price = qty5
    return {
        "alt_lcsc": jr.get("componentCode") or "",
        "alt_mpn": jr.get("componentModelEn") or (lr or {}).get("productModel") or "",
        "alt_jlc_stock": jr.get("stockCount"),
        "alt_lcsc_stock": (lr or {}).get("stockNumber"),
        "alt_library_type": library_label(jr),
        "alt_unit_price_jlc_usd": price_at_jlc(jr.get("componentPrices") or [], qty_for_price),
        "alt_notes": why,
    }


def parse_bom(path: Path) -> list[dict]:
    rows = []
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise SystemExit(f"empty BOM: {path}")
        # Accept either the JLC export header or close variants.
        def col(*names):
            fields = {n.lower(): n for n in reader.fieldnames}
            for n in names:
                if n.lower() in fields:
                    return fields[n.lower()]
            raise SystemExit(f"BOM missing column {names}; have {reader.fieldnames}")

        c_comment = col("Comment")
        c_des = col("Designator")
        c_fp = col("Footprint")
        c_lcsc = col("LCSC Part #", "LCSC", "LCSC Part")
        for r in reader:
            code = (r.get(c_lcsc) or "").strip()
            if not code:
                continue
            mpn = ""
            comment = r.get(c_comment) or ""
            m = re.search(r"\(([^()]*)\)\s*$", comment)
            if m:
                mpn = m.group(1).strip()
            rows.append(
                {
                    "lcsc": code,
                    "mpn": mpn,
                    "comment": comment,
                    "designators": r.get(c_des) or "",
                    "footprint": r.get(c_fp) or "",
                    "qty": qty_per_board(r.get(c_des) or ""),
                }
            )
    return rows


CSV_FIELDS = [
    "lcsc_part",
    "mpn",
    "comment",
    "designators",
    "footprint",
    "qty_per_board",
    "qty_5_boards",
    "lcsc_stock",
    "jlc_assembly_stock",
    "library_type",
    "unit_price_jlc_usd",
    "unit_price_lcsc_usd",
    "ext_fee",
    "lcsc_lifecycle",
    "flag",
    "line_cost_5_boards_usd",
    "alt_lcsc",
    "alt_mpn",
    "alt_jlc_stock",
    "alt_lcsc_stock",
    "alt_library_type",
    "alt_unit_price_jlc_usd",
    "alt_notes",
    "jlc_query_ok",
    "lcsc_query_ok",
    "checked_at",
]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bom", type=Path, default=DEFAULT_BOM)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--boards", type=int, default=BOARDS)
    args = ap.parse_args()

    bom = parse_bom(args.bom)
    if not bom:
        raise SystemExit(f"no LCSC lines in {args.bom}")

    checked_at = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    out_rows = []
    problem = []

    print(f"Checking {len(bom)} unique parts from {args.bom}", flush=True)
    for i, part in enumerate(bom, 1):
        code = part["lcsc"]
        qty = part["qty"]
        qty5 = qty * args.boards
        print(f"  [{i}/{len(bom)}] {code} {part['mpn']}  qty/board={qty}  qty/{args.boards}={qty5}", flush=True)

        jlc_row = None
        lcsc_row = None
        jlc_ok = lcsc_ok = "no"
        jlc_err = lcsc_err = ""
        try:
            jlc_row = jlc_by_code(code)
            jlc_ok = "yes" if jlc_row else "no"
        except Exception as e:
            jlc_err = str(e)
        time.sleep(SLEEP_S)
        try:
            lcsc_row = lcsc_detail(code)
            lcsc_ok = "yes" if lcsc_row else "no"
        except Exception as e:
            lcsc_err = str(e)
        time.sleep(SLEEP_S)

        jlc_stock = None if not jlc_row else jlc_row.get("stockCount")
        lcsc_stock = None if not lcsc_row else lcsc_row.get("stockNumber")
        lib = library_label(jlc_row)
        cycle = (lcsc_row or {}).get("productCycle") or ""
        price_jlc = price_at_jlc((jlc_row or {}).get("componentPrices") or [], qty5)
        price_lcsc = price_at_lcsc((lcsc_row or {}).get("productPriceList") or [], qty5)
        flag_list = flags_for(jlc_stock, lcsc_stock, qty5, cycle)
        if jlc_err or lcsc_err:
            flag_list.append("LOOKUP_ERROR")
        flag = "|".join(flag_list) if flag_list else "OK"

        alt = {}
        if flag_list and "LOOKUP_ERROR" not in flag_list and "LOOKUP_FAILED" not in flag_list:
            try:
                alt = pick_alternative(code, part["mpn"], qty5, jlc_row, lcsc_row) or {}
            except Exception as e:
                alt = {"alt_notes": f"alternative search failed: {e}"}

        line_cost = ""
        if price_jlc is not None:
            line_cost = round(price_jlc * qty5, 4)

        row = {
            "lcsc_part": code,
            "mpn": part["mpn"] or ((jlc_row or {}).get("componentModelEn") or (lcsc_row or {}).get("productModel") or ""),
            "comment": part["comment"],
            "designators": part["designators"],
            "footprint": part["footprint"],
            "qty_per_board": qty,
            "qty_5_boards": qty5,
            "lcsc_stock": "" if lcsc_stock is None else lcsc_stock,
            "jlc_assembly_stock": "" if jlc_stock is None else jlc_stock,
            "library_type": lib,
            "unit_price_jlc_usd": "" if price_jlc is None else price_jlc,
            "unit_price_lcsc_usd": "" if price_lcsc is None else price_lcsc,
            "ext_fee": ext_fee_applies(lib),
            "lcsc_lifecycle": cycle,
            "flag": flag,
            "line_cost_5_boards_usd": line_cost,
            "alt_lcsc": alt.get("alt_lcsc", ""),
            "alt_mpn": alt.get("alt_mpn", ""),
            "alt_jlc_stock": alt.get("alt_jlc_stock", ""),
            "alt_lcsc_stock": alt.get("alt_lcsc_stock", ""),
            "alt_library_type": alt.get("alt_library_type", ""),
            "alt_unit_price_jlc_usd": alt.get("alt_unit_price_jlc_usd", ""),
            "alt_notes": alt.get("alt_notes", "")
            or ("; ".join(filter(None, [jlc_err, lcsc_err]))),
            "jlc_query_ok": jlc_ok,
            "lcsc_query_ok": lcsc_ok,
            "checked_at": checked_at,
        }
        out_rows.append(row)
        if flag != "OK":
            problem.append(row)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()
        w.writerows(out_rows)

    priced = [r for r in out_rows if r["unit_price_jlc_usd"] != ""]
    parts_cost = sum(float(r["line_cost_5_boards_usd"]) for r in priced if r["line_cost_5_boards_usd"] != "")
    ext_n = sum(1 for r in out_rows if r["ext_fee"] == "yes")
    pref_n = sum(1 for r in out_rows if r["library_type"] == "Preferred")
    basic_n = sum(1 for r in out_rows if r["library_type"] == "Basic")

    print()
    print(f"Wrote {args.out}")
    print(f"Unique parts: {len(out_rows)}  Basic: {basic_n}  Preferred: {pref_n}  Extended (fee): {ext_n}")
    print(f"Parts cost for {args.boards} boards (JLC unit prices, no attrition, no Extended fees): ${parts_cost:.2f}")
    if problem:
        print(f"Problem parts ({len(problem)}):")
        for r in problem:
            print(
                f"  {r['lcsc_part']} {r['mpn']}  flag={r['flag']}  "
                f"JLC={r['jlc_assembly_stock']}  LCSC={r['lcsc_stock']}  "
                f"need {r['qty_5_boards']}  alt={r['alt_lcsc']} {r['alt_mpn']}"
            )
    else:
        print("No out-of-stock, low-stock, or obsolete parts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
