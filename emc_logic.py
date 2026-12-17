"""EMC Revenue Scorecard - correction and scoring logic.

Reads the raw HIS "ProcedureDetails" report (coded or not coded), corrects it and scores
each doctor like cricket: every patient is a ball.
  Dot = consultation only, 4 = one lab or procedure, 6 = two or more.
  Runs = insurance money after copay, on corrected prices. Cash visits are priced like other insurers, with the copay taken out.
"""
import io
import re
from datetime import datetime

import pandas as pd

# ---------------- Rules (edit here) ----------------
CONSULT = {
    "daman": {"est": (95.0, "99213"), "new": (142.0, "99203")},   # Daman always level 3
    "other": {"est": (56.0, "99212"), "new": (98.0, "99202")},    # all other insurers level 2
}
DAMAN_LEVEL2_DOCTORS = {"Dr. Muhammad Dawood Khan"}   # these doctors' Daman consultations stay level 2 (99212 / 99202)
STD_CONSULT = {"99212": 56.0, "99213": 95.0, "99202": 98.0, "99203": 142.0, "99214": 142.0, "99204": 190.0}
CASH_CONSULT = 36.0         # cash: consultation flat 36 AED
# cash visit = actual price of everything: consultation 36, medicines at the non-Daman insurer price (no discount),
# labs billed at 0 at the Daman price (full, no discount), procedures at the standard price
FOLLOW_UP_BELOW = 30.0      # insurance consult billed under this = free / copay-only follow-up, left as billed
LAB_COPAY = 0.20            # copay used when a zero-priced lab gets priced
SKIP_SCORING = {"36415"}    # blood collection: part of the lab, not a ball
# Full-care targets per day. Consultation base uses real new/established mix from Oct-2026 claims:
# GP: 5 referrals x 75 + 17 Daman x 80.37 + 12 non-Daman x 46.24 = 2,296 + labs/procedures 1,342 = 3,639
# FM: 5 referrals x 75 + 15 Daman x 105.95 + 10 non-Daman x 69.01 = 2,654 + 1,342 = 3,997
TARGETS = {"gp": {"balls": 34, "scoring": 22, "runs": 3639},
           "fm": {"balls": 30, "scoring": 22, "runs": 3997}}
# The team the clinic plans for. A doctor with no patients in the report still shows (0 · 34 short).
# The GP place left by Dr. Mahedi is now filled by Dr. Muhammad Dawood Khan (no vacancy).
TEAM = [("Dr. Sana Ullah Afridi", False), ("Dr. Ershadul Alam", False), ("Dr. Syed Bilal Haider", False),
        ("Dr. Saad Habib", False), ("Dr. Muhammad Dawood Khan", False), ("Dr. Sant Das", True)]
VACANCY = "GP vacancy"
# Team target a day: 5 GP x 34 = 170 GP visits + 30 Family Medicine patients who come as GP referrals = 200
PACE = {"12 PM": 0.25, "4 PM": 0.50, "8 PM": 0.75, "Closing": 1.00}

# Procedure prices billed to insurers (used to price cash visits)
PROC_PRICES = {"96372": 20, "96374": 20, "96360": 71, "96361": 20, "96365": 86, "94640": 32, "93000": 65,
               "51-01": 25, "82948": 11, "10060": 341, "12001": 253, "12002": 253, "11730": 226,
               "69210": 122, "69209": 106, "36415": 0}
# Non-Daman medicine unit prices (per 1 quantity) from EMC Oct-2026 claims, standard insurers only - used for cash
MED_OTHER = {"A54-5631-01796-01": 2.99, "B62-2849-02488-01": 2.6, "F13-3258-03783-01": 3.89, "F67-5477-05016-01": 15.5,
             "F68-5480-05000-01": 1.32, "G05-4021-13346-03": 8.8, "H21-0927-01181-01": 1.2, "H21-4013-04300-01": 36.0,
             "H21-4261-03760-01": 0.9, "H21-4745-02881-01": 4.6, "K57-4621-00881-01": 4.5, "K57-4867-05178-01": 4.5,
             "O62-5653-04308-01": 12.0}
OWN_TARIFF = ("ALMADALLAH",)
PHARMACY_NOT_COVERED = ("Oman Insurance",)   # insurers Excellent Pharmacy has no contract with: left out of pharmacy capture   # payers with their own discounted tariff - not used as the reference price

# Deck lab prices (insurance money, after copay and lab company share) - used for non-Daman labs billed at 0 and cash
DECK_LAB = {"85025": 18.58, "86140": 12.61, "81001": 7.30, "80051": 23.89, "80061": 43.13, "83036": 23.22,
            "80053": 128.06, "80069": 112.14, "80076": 82.28}
DECK_RATIO = 0.6636         # deck price = Daman gross x 0.6636 (used for lab codes not in the deck)
LAB_PRICES = {"80051": 36, "80061": 65, "80069": 169, "81001": 11, "82565": 18, "83036": 35,
              "84520": 14, "84550": 16, "85025": 28, "86140": 19}   # Daman lab gross prices; add X-ray prices when known


def deck_lab(code, lab_price):
    if code in DECK_LAB:
        return DECK_LAB[code]
    g = lab_price.get(code)
    return round(g * DECK_RATIO, 2) if g else None

SHORT = {"99202": "Consultation (new)", "99203": "Consultation (new)", "99204": "Consultation (new)", "99212": "Consultation", "99213": "Consultation", "99214": "Consultation", "85025": "CBC", "80061": "Lipid panel", "83036": "HbA1c", "82565": "Creatinine", "84520": "Urea",
         "81001": "Urinalysis", "80051": "Electrolytes", "80069": "Renal panel", "84550": "Uric acid",
         "86140": "CRP", "80053": "CMP", "80076": "Liver panel", "36415": "Blood collection", "93000": "ECG",
         "96360": "IV drip, first hour", "96361": "IV drip, each extra hour", "96372": "IM / SC injection",
         "96374": "IV push injection", "94640": "Nebulizer", "69209": "Ear wax removal", "69210": "Ear wax removal",
         "71045": "Chest X-ray", "73560": "Knee X-ray", "10060": "Incision and drainage",
         "12002": "Wound repair, small", "16020": "Burn dressing", "11730": "Nail removal",
         "82435": "Chloride", "84132": "Potassium", "84295": "Sodium", "87338": "Rapid antigen test (H. pylori)",
         "82043": "Urine microalbumin", "84450": "AST", "84460": "ALT", "80047": "Basic metabolic panel",
         "82947": "Blood glucose", "84443": "TSH", "87070": "Bacterial culture", "82948": "Glucose strip",
         "51-01": "Wound cleansing", "96365": "IV drip with medicine", "12001": "Wound repair, small",
         "76770": "Renal ultrasound", "76700": "Abdominal ultrasound", "81003": "Urinalysis (automated)",
         "82550": "CK", "84153": "PSA", "84436": "T4 total", "84439": "Free T4", "84481": "Free T3"}
DOC_ALIAS = {"MDERSHADUL ALAM": "Dr. Ershadul Alam", "SYED BILAL HAIDER": "Dr. Syed Bilal Haider",
             "SANA ULLAH AFRIDI": "Dr. Sana Ullah Afridi", "SAAD HABIB": "Dr. Saad Habib", "SANT DAS": "Dr. Sant Das"}
INS_NAMES = [("DAMAN", "Daman"), ("E CARE", "E Care"), ("ECARE", "E Care"), ("NAS ADMIN", "NAS"), ("INAYAH", "Inayah"), ("FMC", "FMC"),
             ("OMAN", "Oman Insurance"), ("ALMADALLAH", "Almadallah"), ("NEXTCARE", "Nextcare"), ("AAFIYA", "Aafiya"),
             ("ABU DHABI NATIONAL INS", "ADNIC"), ("ADNIC", "ADNIC"), ("MEDNET", "MedNet"), ("GLOBEMED", "GlobeMed"),
             ("NEURON", "Neuron")]


def _clean(x):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return ""
    s = re.sub(r"\s+", " ", str(x)).strip()
    return s[:-2] if re.fullmatch(r"\d+\.0", s) else s


def _num(x):
    try:
        v = float(x)
        return 0.0 if pd.isna(v) else v
    except (TypeError, ValueError):
        return 0.0


def doc_name(d):
    d = _clean(d).upper()
    return DOC_ALIAS.get(d, "Dr. " + d.title() if d else "Unknown doctor")


def ins_name(s):
    s = _clean(s).upper()
    if not s:
        return "Cash"
    for key, name in INS_NAMES:
        if key in s:
            return name
    return " ".join(s.split()[:2]).title()


def item_name(code, name):
    if code in SHORT:
        return SHORT[code]
    name = _clean(name)
    return name if len(name) <= 46 else name[:44] + "…"


# ---------------- Read ----------------
def read_report(file_bytes, filename=""):
    """Return a list of line dicts from a ProcedureDetails .xlsx / .xls file."""
    engine = "xlrd" if filename.lower().endswith(".xls") else None
    raw = pd.read_excel(io.BytesIO(file_bytes), header=None, engine=engine, dtype=object)
    hdr = None
    for i in range(min(len(raw), 30)):
        vals = [_clean(v) for v in raw.iloc[i].tolist()]
        if "Invoice No" in vals and "CPT:Type" in vals:
            hdr = i
            break
    if hdr is None:
        raise ValueError('This is not a ProcedureDetails report: no "Invoice No" and "CPT:Type" columns found.')
    cols = {}
    for j, v in enumerate(raw.iloc[hdr].tolist()):
        v = _clean(v)
        if v and v not in cols:
            cols[v] = j
    for need in ["Invoice No", "Procedure Code", "CPT:Type", "Doctor", "Gross Amount", "Ins: Amount", "Pat share"]:
        if need not in cols:
            raise ValueError(f'Column "{need}" is missing from the report.')

    def g(row, name):
        return row[cols[name]] if name in cols else None

    lines = []
    for _, r in raw.iloc[hdr + 1:].iterrows():
        r = r.tolist()
        if "SL No" in cols and _num(g(r, "SL No")) == 0 and _clean(g(r, "SL No")) in ("", "nan"):
            continue
        inv = _clean(g(r, "Invoice No"))
        if not inv:
            continue
        lines.append({"date": _clean(g(r, "Date")), "inv": inv, "code": _clean(g(r, "Procedure Code")),
                      "name": _clean(g(r, "Procedure Name")), "emr": _clean(g(r, "EMR No")), "qty": _num(g(r, "Quantity")), "ins": _num(g(r, "Ins: Amount")),
                      "pat": _num(g(r, "Pat share")), "gross": _num(g(r, "Gross Amount")),
                      "dept": _clean(g(r, "Department")), "doctor": _clean(g(r, "Doctor")),
                      "type": _clean(g(r, "CPT:Type")).upper(), "insurance": _clean(g(r, "Insurance"))})
    if not lines:
        raise ValueError("The report has no rows.")
    return lines


# ---------------- Correct ----------------
def correct(lines):
    log = []
    lab_price = dict(LAB_PRICES)
    for l in lines:
        if l["type"] in ("LAB", "RADIOLOGY") and l["gross"] > 0 and l["code"] not in lab_price:
            lab_price[l["code"]] = l["gross"]

    # medicine unit prices for cash: standard non-Daman price (built-in list, then this report), Daman UPP as last resort
    seen, seen_daman = {}, {}
    for l in lines:
        ins = l["insurance"].upper()
        if l["type"] == "MEDICINES" and ins and l["gross"] > 0 and l.get("qty", 0) > 0 and not any(k in ins for k in OWN_TARIFF):
            (seen_daman if "DAMAN" in ins else seen).setdefault(l["code"], []).append(round(l["gross"] / l["qty"], 2))

    def _mode(v):
        return max(set(v), key=lambda x: (v.count(x), x))
    med_unit = dict(MED_OTHER)          # non-Daman insurer price only (Nextcare, NGI, E Care ...), never Daman
    for k, v in seen.items():
        med_unit.setdefault(k, _mode(v))

    # Daman lab prices from this report (gross and insurance share), then the built-in Daman list
    dm_g, dm_i = {}, {}
    for l in lines:
        if l["type"] in ("LAB", "RADIOLOGY") and "DAMAN" in l["insurance"].upper() and l["gross"] > 0:
            dm_g.setdefault(l["code"], []).append(round(l["gross"], 2))
            dm_i.setdefault(l["code"], []).append(round(l["ins"], 2))
    daman_gross = {k: _mode(v) for k, v in dm_g.items()}
    daman_ins = {k: _mode(v) for k, v in dm_i.items()}
    for k, g in LAB_PRICES.items():
        daman_gross.setdefault(k, float(g))
        daman_ins.setdefault(k, round(g * (1 - LAB_COPAY), 2))

    proc_price = dict(PROC_PRICES)
    for l in lines:
        if (l["type"] == "PROCEDURE" and l["insurance"] and l["gross"] > 0 and l["code"] not in proc_price
                and not any(k in l["insurance"].upper() for k in OWN_TARIFF)):
            proc_price[l["code"]] = l["gross"]

    by_inv = {}
    for l in lines:
        by_inv.setdefault(l["inv"], []).append(l)

    visits = []
    for inv, ls in by_inv.items():
        f = ls[0]
        v = {"inv": inv, "emr": f.get("emr", ""), "date": f["date"], "doctor": doc_name(f["doctor"]), "fm": "FAMILY" in f["dept"].upper(),
             "insurance": ins_name(f["insurance"]), "cash": not f["insurance"], "lines": []}
        daman = v["insurance"] == "Daman"

        def note(kind, code, before, after, label=""):
            log.append({"Correction": kind, "Doctor": v["doctor"], "Insurance": v["insurance"], "Invoice": inv,
                        "Item": f"{label} ({code})" if label else code, "Before": before,
                        "After": "removed" if after is None else after})

        cons = [l for l in ls if l["type"] == "CONSULTATION"]
        keep = max(cons, key=lambda l: l["gross"]) if cons else None
        for l in cons:
            if l is not keep:
                note("Extra consultation line removed", l["code"], l["gross"], None)

        for l in ls:
            if l["type"] == "CONSULTATION" and l is not keep:
                continue
            c = dict(l, his=l["gross"])
            if v["cash"]:
                # cash: price like other insurers, patient pays all
                price = None
                if l["type"] == "CONSULTATION" and l["gross"] > 0:
                    price = CASH_CONSULT
                elif l["type"] in ("LAB", "RADIOLOGY"):
                    if l["gross"] == 0:
                        price = daman_gross.get(l["code"])
                        if price is None:
                            note("No price found (left at 0)", l["code"], 0, 0, item_name(l["code"], l["name"]))
                elif l["type"] == "PROCEDURE":
                    price = proc_price.get(l["code"])
                elif l["type"] == "MEDICINES" and l["code"] in med_unit and l.get("qty", 0) > 0:
                    price = round(med_unit[l["code"]] * l["qty"], 2)
                if price is not None and abs(price - l["gross"]) > 0.01:
                    note("Cash priced at actual price", l["code"], l["gross"], price, item_name(l["code"], l["name"]))
                    c.update(gross=price)
                # runs for cash = the actual price of the visit
                c.update(pat=0.0, ins=round(c["gross"], 2))
            elif l["type"] == "CONSULTATION" and l["gross"] >= FOLLOW_UP_BELOW:
                is_new = l["code"].startswith("9920")
                lvl3 = daman and v["doctor"] not in DAMAN_LEVEL2_DOCTORS
                price, code = CONSULT["daman" if lvl3 else "other"]["new" if is_new else "est"]
                # only the LEVEL is corrected; a payer's own tariff (e.g. Almadallah 80%) is kept
                std_old = STD_CONSULT.get(l["code"])
                if l["code"] != code and std_old:
                    price = round(price * l["gross"] / std_old, 2)
                if l["code"] != code:
                    if daman:
                        pat = min(l["pat"] if l["pat"] > 0 else 20.0, price)
                    elif l["gross"] > 0 and abs(l["pat"] / l["gross"] - 0.2) < 0.006:
                        pat = round(price * 0.2, 2)
                    else:
                        pat = min(l["pat"], price)
                    note("Daman consultation set to level 3" if lvl3 else "Daman consultation set to level 2" if daman else "Consultation set to level 2",
                         f'{l["code"]} → {code}', l["gross"], price)
                    c.update(code=code, gross=price, pat=pat, ins=round(price - pat, 2))
            elif l["type"] == "PROCEDURE" and proc_price.get(l["code"]):
                std = float(proc_price[l["code"]])   # same procedure price for every insurer, no copay
                if abs(l["ins"] - std) > 0.01 or abs(l["gross"] - std) > 0.01:
                    note("Procedure set to standard price", l["code"], l["ins"], std, item_name(l["code"], l["name"]))
                    c.update(gross=std, pat=0.0, ins=std)
            elif l["type"] in ("LAB", "RADIOLOGY") and l["gross"] == 0 and not daman:
                dp = daman_ins.get(l["code"])
                if dp:
                    c.update(gross=dp, pat=0.0, ins=dp)
                    note("Non-Daman lab at 0 priced (Daman price)", l["code"], 0, dp, item_name(l["code"], l["name"]))
                else:
                    note("No price found (left at 0)", l["code"], 0, 0, item_name(l["code"], l["name"]))
            elif l["type"] in ("LAB", "RADIOLOGY") and l["gross"] == 0:
                lp = daman_gross.get(l["code"]) or lab_price.get(l["code"])
                if lp:
                    pat = round(lp * LAB_COPAY, 2)
                    c.update(gross=lp, pat=pat, ins=round(lp - pat, 2))
                    note("Daman lab at 0 priced", l["code"], 0, lp, item_name(l["code"], l["name"]))
                else:
                    note("No price found (left at 0)", l["code"], 0, 0, item_name(l["code"], l["name"]))
            v["lines"].append(c)

        v["items"] = [c for c in v["lines"] if c["type"] in ("LAB", "RADIOLOGY", "PROCEDURE")
                      and c["code"] not in SKIP_SCORING]
        n = len(v["items"])
        v["ball"] = 0 if n == 0 else 4 if n == 1 else 6
        v["runs"] = round(sum(c["ins"] for c in v["lines"]), 2)
        v["billed_ins"] = 0.0 if v["cash"] else round(sum(l["ins"] for l in ls), 2)
        visits.append(v)
    dates = sorted({l["date"] for l in lines})
    return visits, pd.DataFrame(log), dates


# ---------------- Score ----------------
# ---------------- Referrals ----------------
def read_referrals(file_bytes, filename=""):
    """Rows of the HIS Referral report: date, referred to, referred by, EMR, notes."""
    engine = "xlrd" if filename.lower().endswith(".xls") else None
    raw = pd.read_excel(io.BytesIO(file_bytes), header=None, engine=engine, dtype=object)
    hdr = None
    for i in range(min(len(raw), 30)):
        vals = [_clean(v).upper() for v in raw.iloc[i].tolist()]
        if "EMRNO" in vals and "REFERRED BY" in vals:
            hdr = i
            break
    if hdr is None:
        raise ValueError('This is not a Referral report: no "EMRNO" and "Referred By" columns found.')
    cols = {}
    for j, v in enumerate(raw.iloc[hdr].tolist()):
        v = _clean(v).upper()
        if v and v not in cols:
            cols[v] = j

    def g(row, name):
        return _clean(row[cols[name]]) if name in cols else ""
    out = []
    for _, r in raw.iloc[hdr + 1:].iterrows():
        r = r.tolist()
        emr = g(r, "EMRNO")
        if not emr:
            continue
        to = g(r, "REFERRED TO")
        out.append({"date": g(r, "REFERRED DATE"), "to": to, "by": doc_name(g(r, "REFERRED BY")), "emr": emr,
                    "dept": g(r, "DEPARTMENT NAME"), "notes": g(r, "NOTES"),
                    "external": "FAMILY MEDICINE" not in to.upper() and "EXCELLENT" not in to.upper()})
    return out


def read_registration(file_bytes, filename=""):
    """Rows of the HIS Registration List: one per registered visit."""
    engine = "xlrd" if filename.lower().endswith(".xls") else None
    raw = pd.read_excel(io.BytesIO(file_bytes), header=None, engine=engine, dtype=object)
    hdr = None
    for i in range(min(len(raw), 30)):
        vals = [_clean(v).upper() for v in raw.iloc[i].tolist()]
        if "EMR NO" in vals and "VISIT TYPE" in vals:
            hdr = i
            break
    if hdr is None:
        raise ValueError('This is not a Registration List: no "EMR No" and "Visit Type" columns found.')
    cols = {}
    for j, v in enumerate(raw.iloc[hdr].tolist()):
        v = _clean(v).upper()
        if v and v not in cols:
            cols[v] = j

    def g(row, name):
        return _clean(row[cols[name]]) if name in cols else ""
    out = []
    for _, r in raw.iloc[hdr + 1:].iterrows():
        r = r.tolist()
        emr = g(r, "EMR NO")
        if not emr:
            continue
        out.append({"emr": emr, "visit_no": g(r, "VISIT NO"), "doctor": doc_name(g(r, "DOCTOR")),
                    "fm": "FAMILY" in g(r, "DEPARTMENT").upper(), "visit_type": g(r, "VISIT TYPE").upper(),
                    "insurance": g(r, "INSURANCE NAME"), "cash": g(r, "BILL TYPE").upper() == "CASH",
                    "date": g(r, "REG:DATE")[:10], "name": g(r, "NAME"), "status": g(r, "STATUS").upper(), "card": g(r, "CARD NO").upper(),
                    "employer": g(r, "EMPLOYER NAME"), "mobile": g(r, "MOBILE")})
    return out


PENDING_STAGES = ["Waiting", "With nurse", "Doctor to close", "Reception to close"]


def pending_stage(status):
    """HIS Registration status -> pending stage. Nurse/Doctor (Pending) = registered, not called in yet."""
    s = (status or "").upper()
    if "PENDING" in s:
        return "Waiting"
    first = s.split(" ")[0]
    return {"NURSE": "With nurse", "DOCTOR": "Doctor to close", "BILL": "Reception to close"}.get(first, s.title())


def open_files(regs):
    """Registered visits the clinic has not closed yet. HIS Status: Nurse = with nurse, Doctor = doctor to close,
    Bill = reception to bill. Cash / Open / Closed come after billing, so they are done for the clinic."""
    return [r for r in regs if r.get("status", "").split(" ")[0] in ("BILL", "NURSE", "DOCTOR")]


def read_rxmatch(file_bytes, filename=""):
    """Read the pharmacy Rx_Match workbook (Dashboard + Summary sheets) -> dict with totals, by doctor, by insurer, medicines."""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=False)
    if "Dashboard" not in wb.sheetnames:
        raise ValueError('This is not an Rx Match file: no "Dashboard" sheet.')
    ws = wb["Dashboard"]
    grid = [[c for c in row] for row in ws.iter_rows(values_only=True)]

    def find(text):
        for i, row in enumerate(grid):
            for j, v in enumerate(row):
                if isinstance(v, str) and v.strip().upper().startswith(text.upper()):
                    return i, j
        return None, None

    def num(v):
        if isinstance(v, (int, float)):
            return float(v)
        s = re.sub(r"[^0-9.]", "", str(v or ""))
        return float(s) if s else 0.0

    out = {"date": "", "totals": {}, "doctors": [], "insurers": [], "top_presc": [], "top_missed": []}
    i, _ = find("PATIENTS WITH RX")
    if i is not None:
        hdr, val = grid[i], grid[i + 1]
        for j, h in enumerate(hdr):
            if isinstance(h, str):
                out["totals"][h.strip().upper()] = num(val[j]) if j < len(val) else 0.0
    t = out["totals"]
    t.setdefault("PATIENTS WITH RX", 0.0); t.setdefault("FILLED AT PHARMACY", 0.0)
    t.setdefault("MEDICINES PRESCRIBED", 0.0); t.setdefault("MEDICINES GIVEN", 0.0); t.setdefault("MISSED VALUE", 0.0)
    r, c = find("Excellent Pharmacy")
    sub = grid[2][1] if len(grid) > 2 and len(grid[2]) > 1 else ""
    out["date"] = str(sub or "").split("·")[0].strip()

    def table(title, key):
        i, _ = find(title)
        if i is None:
            return []
        hdr = [str(h or "").replace("\n", " ").strip().upper() for h in grid[i + 1]]
        col = {h: j for j, h in enumerate(hdr) if h}
        rows = []
        for row in grid[i + 2:]:
            name = row[col.get(key.upper(), 1)]
            if not name or not isinstance(name, str) or not isinstance(row[col.get("PATIENTS", 4)], (int, float)):
                break
            g = lambda h: num(row[col[h]]) if h in col else 0.0
            rows.append({"name": name.strip(), "patients": g("PATIENTS"), "filled": g("FILLED"),
                         "presc": g("MEDS PRESCRIBED"), "given": g("MEDS GIVEN"), "missed": g("MISSED")})
        return rows
    # money the pharmacy took on EMC prescriptions (Pharmacy Rx sheet: one row per Rx)
    out["emc_value"] = out["emc_payer"] = 0.0
    out["emc_rx"] = 0
    if "Pharmacy Rx" in wb.sheetnames:
        ws2 = wb["Pharmacy Rx"]
        hdr = [str(c.value or "").strip() for c in next(ws2.iter_rows(min_row=1, max_row=1))]
        if "Net AED" in hdr and "Payer share" in hdr and "Rx no" in hdr:
            iv, ip, ir = hdr.index("Net AED"), hdr.index("Payer share"), hdr.index("Rx no")
            for row in ws2.iter_rows(min_row=2, values_only=True):
                if row[ir]:
                    out["emc_rx"] += 1
                    out["emc_value"] += num(row[iv])
                    out["emc_payer"] += num(row[ip])
    out["doctors"] = table("Capture by doctor", "Doctor")
    for d in out["doctors"]:
        d["doctor"] = doc_name(d["name"].upper())
    out["insurers"] = table("Capture by insurer", "Insurer")
    i, j = find("Top 10 prescribed medicines")
    k, m = find("Top 10 missed medicines")
    if i is not None:
        for row in grid[i + 2:i + 12]:
            if row[j]:
                out["top_presc"].append({"name": str(row[j]), "use": str(row[j + 2] or ""), "times": num(row[j + 4]), "given": num(row[j + 5])})
            if m is not None and row[m]:
                out["top_missed"].append({"name": str(row[m]), "use": str(row[m + 2] or ""), "times": num(row[m + 4]),
                                          "aed": num(row[m + 5]) if len(row) > m + 5 else 0.0})
    return out


def company_name(raw):
    """Employer from the Registration List, grouped: TIRHAL EMPLOYMENT L.L.C / LLC -> Tirhal."""
    s = str(raw or "").strip()
    u = s.upper()
    if "TIRHAL" in u:
        return "Tirhal"
    if "PROFESS" in u and "SECUR" in u:
        return "Professional Security Systems"
    return s.title() if s else "No company"


def team_doctor(raw):
    """Pharmacy doctor text like 'MD ERSHADUL ALAM(General Practitioner)' -> EMC team name, or '' if not on the EMC team."""
    s = re.sub(r"\(.*?\)", " ", str(raw or "")).upper()
    s = re.sub(r"[^A-Z ]", " ", s)
    words = [w for w in s.split() if w not in ("DR", "MD", "MR", "MS")]
    key = " ".join(words)
    for name, _ in TEAM:
        if name == VACANCY:
            continue
        tw = [w for w in name.upper().replace("DR.", "").split()]
        if " ".join(tw) == key or (len(tw) >= 2 and all(w in words for w in tw[-2:])):
            return name
    return ""


def is_pharmacy_claims(file_bytes):
    raw = pd.read_excel(io.BytesIO(file_bytes), header=None, nrows=5, dtype=object)
    return any("VISITID" in [_clean(v).upper().replace(" ", "") for v in raw.iloc[i].tolist()] and
               "RXID" in [_clean(v).upper().replace(" ", "") for v in raw.iloc[i].tolist()] for i in range(len(raw)))


def read_pharmacy_claims(file_bytes, filename=""):
    """Excellent Pharmacy claims report (one row per dispensed prescription, with the EMC VisitID)."""
    raw = pd.read_excel(io.BytesIO(file_bytes), header=None, dtype=object)
    hdr = None
    for i in range(min(len(raw), 20)):
        vals = [_clean(v).upper().replace(" ", "") for v in raw.iloc[i].tolist()]
        if "RXID" in vals and "VISITID" in vals:
            hdr = i
            break
    if hdr is None:
        raise ValueError('This is not a pharmacy claims report: no "RxId" and "VisitID" columns found.')
    cols = {}
    for j, v in enumerate(raw.iloc[hdr].tolist()):
        k = _clean(v).upper().replace(" ", "")
        if k and k not in cols:
            cols[k] = j

    def g(row, k):
        return row[cols[k]] if k in cols else None
    out = []
    for _, r in raw.iloc[hdr + 1:].iterrows():
        r = r.tolist()
        rxid = _clean(g(r, "RXID"))
        if not rxid:
            continue
        dt = _clean(g(r, "RXDATE"))[:10].replace("/", "-")
        vid = _clean(g(r, "VISITID"))
        out.append({"rx": rxid, "visit_id": "" if vid.lower() == "nan" else vid.split(".")[0], "date": dt,
                    "doctor_raw": _clean(g(r, "DOCTORNAME")), "doctor": team_doctor(g(r, "DOCTORNAME")),
                    "insurance": ins_name(g(r, "INSURANCE")), "patient": _clean(g(r, "PATIENTNAME")),
                    "member": _clean(g(r, "MEMBERSHIPNO")).upper(), "meds": _num(g(r, "NOOFMED")),
                    "pat": _num(g(r, "PATIENTSHARE")), "payer": _num(g(r, "PAYERSHARE"))})
    if not out:
        raise ValueError("The pharmacy report has no rows.")
    return out


def read_pharmacy_any(file_bytes, filename=""):
    """Slot 5 takes either the pharmacy claims report or the older Rx_Match workbook."""
    if is_pharmacy_claims(file_bytes):
        return {"claims": read_pharmacy_claims(file_bytes, filename)}
    return read_rxmatch(file_bytes, filename)


def pharmacy_capture(visits, claims, regs, dates):
    """Match pharmacy claims to EMC visits: VisitID -> Registration List visit -> EMR + date (card no + date as backup).
    Capture = insured EMC patients (on the days the pharmacy file covers) who filled at Excellent Pharmacy. EMC doctors only."""
    _k = lambda d: d[6:10] + d[3:5] + d[:2]
    rx_days = {c["date"] for c in claims}
    days = [d for d in dates if d in rx_days]
    by_vno = {r["visit_no"]: r for r in regs if r.get("visit_no")}
    by_card = {}
    for r in regs:
        if r.get("card"):
            by_card.setdefault(r["card"], []).append(r)
    vis = {(v.get("emr", ""), v["date"]): v for v in visits if not v.get("fu")}
    reg_by_key = {(r["emr"], r["date"]): r for r in regs}
    filled, late, unmatched, not_emc, emc_all = {}, [], [], [], []
    day_set = set(days)
    last = max(days, key=_k) if days else ""
    for c in claims:
        reg = by_vno.get(c["visit_id"]) if c["visit_id"] else None
        if reg is None and c["member"] in by_card:
            cand = [r for r in by_card[c["member"]] if _k(r["date"]) <= _k(c["date"])]
            reg = max(cand, key=lambda r: _k(r["date"])) if cand else None
        sold_now = c["date"] in day_set          # dispensed on the day(s) on screen
        if reg is None:
            if c["doctor"]:
                emc_all.append(c)
                if sold_now:
                    unmatched.append(c)
            elif sold_now:
                not_emc.append(c)
            continue
        c = dict(c, visit_date=reg["date"], visit_doctor=reg["doctor"])
        emc_all.append(c)
        if reg["date"] in day_set:               # capture: any fill (same day or later) for a visit on screen
            filled.setdefault((reg["emr"], reg["date"]), []).append(c)
        if sold_now and reg["date"] not in day_set:
            late.append(c)
    base = [v for v in visits if v["date"] in days and not v.get("fu") and not v.get("cash")
            and v["insurance"] not in PHARMACY_NOT_COVERED]
    sold = [c for c in emc_all if c["date"] in day_set]
    month = [c for c in emc_all if last and c["date"][3:] == last[3:] and _k(c["date"]) <= _k(last)]
    out = {"mode": "claims", "date": ", ".join(sorted(days, key=_k)) or ", ".join(sorted(rx_days, key=_k)),
           "days": days, "doctors": [], "insurers": [], "top_presc": [], "top_missed": [], "lost": [],
           "late": late, "unmatched": unmatched, "not_emc": not_emc,
           "emc_rx": len(sold), "emc_payer": sum(c["payer"] for c in sold),
           "emc_value": sum(c["payer"] + c["pat"] for c in sold),
           "emc_copay": sum(c["pat"] for c in sold),
           "month_payer": sum(c["payer"] for c in month), "month_rx": len(month),
           "month_first": min((c["date"] for c in month), key=_k, default="")}

    def roll(keyf, namef):
        rows = {}
        for v in base:
            k = keyf(v)
            row = rows.setdefault(k, {"name": namef(v), "patients": 0, "filled": 0, "presc": 0, "given": 0, "missed": 0,
                                      "rx": 0, "payer": 0.0, "pat": 0.0})
            row["patients"] += 1
            cs = filled.get((v.get("emr", ""), v["date"]), [])
            if cs:
                row["filled"] += 1
                row["rx"] += len(cs)
                row["given"] += sum(c["meds"] for c in cs)
                row["payer"] += sum(c["payer"] for c in cs)
                row["pat"] += sum(c["pat"] for c in cs)
        return list(rows.values())
    out["doctors"] = roll(lambda v: v["doctor"], lambda v: v["doctor"])
    shown = [v for v in visits if v["date"] in days]
    for d in out["doctors"]:
        d["doctor"] = d["name"]
        d["cash"] = sum(1 for v in shown if v["doctor"] == d["name"] and v.get("cash") and not v.get("fu"))
        d["fu"] = sum(1 for v in shown if v["doctor"] == d["name"] and v.get("fu"))
        d["nc"] = sum(1 for v in shown if v["doctor"] == d["name"] and not v.get("fu") and not v.get("cash")
                      and v["insurance"] in PHARMACY_NOT_COVERED)
    out["visits_n"] = len(shown)
    out["cash_n"] = sum(1 for v in shown if v.get("cash") and not v.get("fu"))
    out["nc_n"] = sum(1 for v in shown if not v.get("fu") and not v.get("cash") and v["insurance"] in PHARMACY_NOT_COVERED)
    out["nc_label"] = " / ".join(PHARMACY_NOT_COVERED)
    out["fu_n"] = sum(1 for v in shown if v.get("fu"))
    out["insurers"] = roll(lambda v: v["insurance"], lambda v: v["insurance"])
    for v in base:
        if (v.get("emr", ""), v["date"]) not in filled:
            r_ = reg_by_key.get((v.get("emr", ""), v["date"]), {})
            meds = [item_name(c["code"], c["name"]) + (f' ×{int(c["qty"])}' if c.get("qty", 1) > 1 else "")
                    for c in v["lines"] if c["type"] == "MEDICINES"]
            serv = [item_name(c["code"], c["name"]) for c in v["lines"] if c["type"] in ("LAB", "RADIOLOGY", "PROCEDURE")
                    and c["code"] not in SKIP_SCORING]
            out["lost"].append({"date": v["date"], "doctor": v["doctor"], "patient": r_.get("name", ""), "emr": v.get("emr", ""),
                                "mobile": r_.get("mobile", ""), "company": (r_.get("employer") or "").strip().title(),
                                "insurance": v["insurance"], "invoice": v["inv"],
                                "medicines": " · ".join(meds) or "none on EMC bill", "services": " · ".join(serv) or "consultation only"})
    t = {"PATIENTS WITH RX": float(len(base)), "FILLED AT PHARMACY": float(sum(1 for v in base if (v.get("emr", ""), v["date"]) in filled)),
         "MEDICINES PRESCRIBED": 0.0, "MEDICINES GIVEN": float(sum(c["meds"] for cs in filled.values() for c in cs)), "MISSED VALUE": 0.0}
    out["totals"] = t
    return out


def add_free_followups(visits, regs):
    """Registered FOLLOW UP visits with no billed line are free follow-ups: added as dots marked F (0 runs)."""
    have = {(v.get("emr", ""), v["doctor"], v["date"]) for v in visits}
    fm_docs = {v["doctor"] for v in visits if v.get("fm")} | {n for n, fm in TEAM if fm}
    added = 0
    for r in regs:
        if "FOLLOW" not in r["visit_type"] or "CANCEL" in r.get("status", ""):
            continue
        if (r["emr"], r["doctor"], r["date"]) in have:
            continue
        visits.append({"inv": "REG-" + (r["visit_no"] or r["emr"]), "emr": r["emr"], "date": r["date"], "doctor": r["doctor"],
                       "fm": r["fm"] or r["doctor"] in fm_docs, "insurance": "Cash" if r["cash"] else ins_name(r["insurance"]),
                       "cash": r["cash"], "lines": [], "items": [], "ball": 0, "runs": 0.0, "billed_ins": 0.0, "fu": True})
        have.add((r["emr"], r["doctor"], r["date"]))
        added += 1
    return added


def apply_referrals(visits, refs):
    """Mark referred patients on the referring doctor's strip. A referred patient is a dot;
    if the GP also gave a lab or procedure it is flagged (ref_given) so the GP can be told."""
    idx = {}
    for r in refs:
        idx.setdefault((r["emr"], r["date"]), []).append(r)
    matched = 0
    for v in visits:
        if v.get("fm"):            # Family Medicine receives the referral; its own visit is not a referral
            continue
        cand = idx.get((v.get("emr", ""), v["date"]), [])
        hit = next((r for r in cand if r["by"] == v["doctor"]), None)
        if hit:
            v["ref"] = hit
            v["ref_given"] = list(v["items"])
            v["ball"] = 0
            matched += 1
    return matched


def summarize(visits, pace=1.0):
    """Return (doctors_df, by_insurance_df, items_df, strips) for the given pace (0.25 / 0.5 / 0.75 / 1)."""
    docs, ins, items, strips = {}, {}, {}, {}
    for v in visits:
        d = docs.setdefault(v["doctor"], {"Doctor": v["doctor"], "FM": False, "Balls": 0, "Dots": 0, "4s": 0, "6s": 0, "Runs": 0.0, "Referrals": 0, "Follow-ups": 0})
        d["FM"] = d["FM"] or v["fm"]
        # a referred patient is a Referral, not a Dot
        key = "Referrals" if v.get("ref") else "Dots" if v["ball"] == 0 else "4s" if v["ball"] == 4 else "6s"
        d["Balls"] += 1; d[key] += 1; d["Runs"] += v["runs"]
        d["Follow-ups"] += 1 if v.get("fu") else 0          # free follow-ups are dots; also counted here to explain them
        strips.setdefault(v["doctor"], []).append(v["ball"])
        i = ins.setdefault((v["doctor"], v["insurance"]), {"Doctor": v["doctor"], "Insurance": v["insurance"],
                                                           "Balls": 0, "Dots": 0, "Referrals": 0, "Follow-ups": 0, "4s": 0, "6s": 0, "Runs": 0.0})
        i["Balls"] += 1; i[key] += 1; i["Runs"] += v["runs"]
        i["Follow-ups"] += 1 if v.get("fu") else 0
        for c in v["items"]:
            it = items.setdefault((v["doctor"], c["type"], c["code"]), {"Doctor": v["doctor"], "Item": item_name(c["code"], c["name"]),
                                                                          "Type": c["type"].title(), "Code": c["code"], "Count": 0, "Runs": 0.0})
            it["Count"] += 1
            it["Runs"] += c["ins"]

    _ds = sorted({datetime.strptime(v["date"], "%d-%m-%Y") for v in visits}) if visits else []
    ndays = max(1, (_ds[-1] - _ds[0]).days + 1) if _ds else 1      # clinic is open every day: count calendar days
    worked = {}
    for v in visits:
        worked.setdefault(v["doctor"], set()).add(v["date"])
    team_names = {n for n, _ in TEAM}
    for name, fm in TEAM:
        docs.setdefault(name, {"Doctor": name, "FM": fm, "Balls": 0, "Dots": 0, "4s": 0, "6s": 0, "Runs": 0.0, "Referrals": 0, "Follow-ups": 0})

    rows = []
    for name in sorted(docs):
        d = docs[name]
        t0 = TARGETS["fm" if d["FM"] else "gp"]
        # target = days the doctor actually worked (the vacant GP place counts every day of the report)
        nd = ndays if name == VACANCY else len(worked.get(name, ()))
        t = {k: val * nd for k, val in t0.items()}
        scoring = d["4s"] + d["6s"]
        runs_need, score_need = round(t["runs"] * pace), round(t["scoring"] * pace)
        status = ("ON TRACK" if d["Runs"] >= runs_need and scoring >= score_need
                  else "WATCH" if d["Runs"] >= 0.8 * runs_need else "CHECK")
        rows.append({"Doctor": name + (" (FM)" if d["FM"] else ""), "Balls": d["Balls"], "Balls target": t["balls"],
                     "Dots": d["Dots"], "Referrals": d["Referrals"], "Follow-ups": d["Follow-ups"], "4s": d["4s"], "6s": d["6s"], "Scoring": scoring, "Scoring needed": score_need,
                     "Runs": round(d["Runs"]), "Runs needed": runs_need, "Runs target (day)": t["runs"],
                     "% of day": round(d["Runs"] / t["runs"] * 100) if t["runs"] else 0, "Status": status, "Days worked": nd,
                     "Scoring still needed": max(0, score_need - scoring),
                     "Team": name in team_names, "Vacancy": name == VACANCY})
    ddf = pd.DataFrame(rows)
    if len(ddf):
        team = ddf[ddf["Team"]]
        team_pt = sum(TARGETS["fm" if fm else "gp"]["balls"] for _, fm in TEAM) * ndays
        team_rv = sum(TARGETS["fm" if fm else "gp"]["runs"] for _, fm in TEAM) * ndays
        tot = {"Doctor": "Clinic", "Balls": ddf["Balls"].sum(), "Balls target": team_pt, "Days worked": ndays,
               "Referral allowance": TARGETS["fm"]["balls"] * sum(1 for _, fm in TEAM if fm) * ndays, "Days": ndays,
               "GP visits": int(ddf[~ddf["Doctor"].str.endswith("(FM)")]["Balls"].sum()),
               "GP target": TARGETS["gp"]["balls"] * sum(1 for _, fm in TEAM if not fm) * ndays,
               "Doctors with patients": int((ddf["Balls"] > 0).sum()), "Team size": len(TEAM),
               "Dots": ddf["Dots"].sum(), "Referrals": ddf["Referrals"].sum(), "Follow-ups": ddf["Follow-ups"].sum(), "4s": ddf["4s"].sum(), "6s": ddf["6s"].sum(), "Scoring": ddf["Scoring"].sum(),
               "Scoring needed": ddf["Scoring needed"].sum(), "Runs": ddf["Runs"].sum(), "Runs needed": round(team_rv * pace),
               "Runs target (day)": team_rv, "Status": "", "Scoring still needed": None,
               "Team": True, "Vacancy": False}
        tot["% of day"] = round(tot["Runs"] / tot["Runs target (day)"] * 100)
        ddf = pd.concat([ddf, pd.DataFrame([tot])], ignore_index=True)

    idf = pd.DataFrame(list(ins.values()))
    if len(idf):
        idf["Runs"] = idf["Runs"].round()
        idf["Runs per ball"] = (idf["Runs"] / idf["Balls"]).round()
        idf = idf.sort_values(["Doctor", "Balls"], ascending=[True, False]).reset_index(drop=True)
    itdf = pd.DataFrame(list(items.values()))
    if len(itdf):
        itdf["Runs"] = itdf["Runs"].round()
        itdf = itdf.sort_values(["Doctor", "Type", "Count"], ascending=[True, True, False]).reset_index(drop=True)
    return ddf, idf, itdf, strips


def strip_text(balls):
    return " ".join("·" if b == 0 else str(b) for b in balls)


# ---------------- Outputs ----------------
def to_excel(ddf, idf, itdf, logdf, meta):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame({"": [f"EMC Revenue Scorecard - {meta}"]}).to_excel(xw, sheet_name="Scorecard", index=False, header=False)
        ddf.to_excel(xw, sheet_name="Scorecard", index=False, startrow=2)
        idf.to_excel(xw, sheet_name="By insurance", index=False)
        itdf.to_excel(xw, sheet_name="Labs and procedures", index=False)
        (logdf if len(logdf) else pd.DataFrame({"Correction": ["None"]})).to_excel(xw, sheet_name="Corrections", index=False)
        for ws in xw.book.worksheets:
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 45)
    return buf.getvalue()


STATUS_COLORS = {"ON TRACK": ("#E2F3E8", "#1E7A45"), "WATCH": ("#FBF0D9", "#9A6200"), "CHECK": ("#FBE4E1", "#B3261E")}


def _table(df, cols, money=()):
    th = "".join(f'<th style="padding:6px 10px;background:#EDF1EC;border:1px solid #DDE3DC;font-size:12px;text-align:{"left" if i == 0 else "right"}">{c}</th>'
                 for i, c in enumerate(cols))
    body = ""
    for _, r in df.iterrows():
        last = str(r[cols[0]]) in ("Clinic", "Total")
        tds = ""
        for i, c in enumerate(cols):
            val = r[c]
            if c in money and val not in ("", None) and not pd.isna(val):
                val = f"{val:,.0f}"
            elif val is None or (isinstance(val, float) and pd.isna(val)):
                val = "–"
            style = f'padding:6px 10px;border:1px solid #DDE3DC;font-size:13px;text-align:{"left" if i == 0 else "right"};'
            if last:
                style += "font-weight:bold;background:#F5F6F2;"
            if c == "Status" and val in STATUS_COLORS:
                bg, fg = STATUS_COLORS[val]
                val = f'<span style="background:{bg};color:{fg};padding:2px 8px;border-radius:10px;font-weight:bold;font-size:11px">{val}</span>'
            tds += f'<td style="{style}">{val}</td>'
        body += f"<tr>{tds}</tr>"
    return f'<table style="border-collapse:collapse;margin:6px 0 18px">{"<tr>" + th + "</tr>"}{body}</table>'


def email_html(ddf, idf, itdf, logdf, meta, check):
    clinic = ddf[ddf["Doctor"] == "Clinic"].iloc[0] if len(ddf) else None
    head = ""
    if clinic is not None:
        head = (f'<p style="font-size:15px"><b>Clinic:</b> {int(clinic["Balls"])} patients · '
                f'{int(clinic["Scoring"])} scoring balls of {int(clinic["Scoring needed"])} needed · '
                f'<b>{clinic["Runs"]:,.0f} runs</b> of {clinic["Runs needed"]:,.0f} needed by {check} '
                f'({clinic["% of day"]}% of the day target)</p>')
    cols = ["Doctor", "Balls", "Dots", "4s", "6s", "Scoring", "Scoring needed", "Runs", "Runs needed", "% of day", "Status"]
    html = (f'<div style="font-family:Segoe UI,Arial,sans-serif;color:#18211C">'
            f'<h2 style="margin:0 0 4px">EMC Revenue Scorecard - {check} check</h2>'
            f'<p style="color:#5D6A62;margin:0 0 12px">{meta}</p>{head}'
            f'<h3 style="margin:14px 0 4px">Doctor scorecard</h3>{_table(ddf, cols, money=("Runs", "Runs needed"))}'
            f'<p style="font-size:12px;color:#5D6A62">Dot = consultation only · 4 = one lab or procedure · 6 = two or more. '
            f'Runs = insurance money after copay on corrected prices (Daman level 3, other insurers level 2, medicine as billed). Cash visits priced as other insurers.</p>')
    if len(idf):
        html += '<h3 style="margin:14px 0 4px">Each doctor by insurance</h3>'
        html += _table(idf, ["Doctor", "Insurance", "Balls", "Dots", "4s", "6s", "Runs", "Runs per ball"], money=("Runs", "Runs per ball"))
    if len(itdf):
        html += '<h3 style="margin:14px 0 4px">Labs and procedures</h3>'
        html += _table(itdf, ["Doctor", "Item", "Type", "Code", "Count", "Runs"], money=("Runs",))
    html += (f'<p style="font-size:12px;color:#5D6A62">{len(logdf)} corrections applied - details in the attached Excel file.</p>'
             f'<p style="font-size:12px;color:#5D6A62">Sent from the EMC Revenue Scorecard, {datetime.now():%d-%m-%Y %H:%M}.</p></div>')
    return html


def send_email(smtp_cfg, to_list, subject, html, attachment=None, attachment_name="EMC_Scorecard.xlsx", cc_list=None):
    """smtp_cfg keys: host, port, user, password, sender (optional). Port 465 uses SSL, others STARTTLS."""
    import smtplib
    import ssl
    from email.message import EmailMessage
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_cfg.get("sender") or smtp_cfg["user"]
    msg["To"] = ", ".join(to_list)
    if cc_list:
        msg["Cc"] = ", ".join(cc_list)
    msg.set_content("Please view this email in HTML.")
    msg.add_alternative(html, subtype="html")
    if attachment:
        msg.add_attachment(attachment, maintype="application",
                           subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet", filename=attachment_name)
    port = int(smtp_cfg.get("port") or 465)
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(smtp_cfg["host"], port, context=ctx, timeout=30) as s:
            s.login(smtp_cfg["user"], smtp_cfg["password"])
            s.send_message(msg)
    else:
        with smtplib.SMTP(smtp_cfg["host"], port, timeout=30) as s:
            s.starttls(context=ctx)
            s.login(smtp_cfg["user"], smtp_cfg["password"])
            s.send_message(msg)


# ---------------------------------------------------------------- month to date (accumulation + forecast)
def month_to_date(visits):
    """Daily patients and revenue per doctor for a 1st-to-today report, with targets, balance, forecast and rankings.
    The clinic is open every day: the month target uses all calendar days. A doctor's target counts only the days they worked."""
    import calendar
    from datetime import datetime as _dt, timedelta as _td
    if not visits:
        return None
    pd_ = lambda s: _dt.strptime(s, "%d-%m-%Y")
    days = sorted({pd_(v["date"]) for v in visits})
    first, last = days[0], days[-1]
    all_days = [first + _td(n) for n in range((last - first).days + 1)]
    month_days = calendar.monthrange(last.year, last.month)[1]
    remaining = month_days - last.day
    fm_of = {n: fm for n, fm in TEAM}
    docs = {}
    for v in visits:
        d = docs.setdefault(v["doctor"], {"fm": v.get("fm") or fm_of.get(v["doctor"], False), "pts": {}, "rev": {}})
        k = pd_(v["date"])
        d["pts"][k] = d["pts"].get(k, 0) + 1
        d["rev"][k] = d["rev"].get(k, 0.0) + v["runs"]
    for n, fm in TEAM:
        if n != VACANCY:
            docs.setdefault(n, {"fm": fm, "pts": {}, "rev": {}})

    # Monday-Sunday weeks
    weeks = []
    for dday in all_days:
        wk = dday - _td(dday.weekday())
        if not weeks or weeks[-1]["start"] != wk:
            weeks.append({"start": wk, "days": []})
        weeks[-1]["days"].append(dday)
    for i, w in enumerate(weeks, 1):
        w["label"] = f"Week {i} ({w['days'][0]:%d}-{w['days'][-1]:%d %b})"
    this_week = weeks[-1]["days"]

    rows = []
    for name, d in docs.items():
        t = TARGETS["fm" if d["fm"] else "gp"]
        worked = sorted(d["pts"])
        n_w = len(worked)
        pts, rev = sum(d["pts"].values()), sum(d["rev"].values())
        pt_target, rv_target = t["balls"] * n_w, t["runs"] * n_w
        avg_p = pts / n_w if n_w else 0
        avg_r = rev / n_w if n_w else 0
        month_rv_target = t["runs"] * (n_w + remaining)
        month_pt_target = t["balls"] * (n_w + remaining)
        fc_r, fc_p = rev + avg_r * remaining, pts + avg_p * remaining
        need_r = (month_rv_target - rev) / remaining if remaining else 0
        need_p = (month_pt_target - pts) / remaining if remaining else 0
        last7 = [x for x in worked if x > last - _td(7)]
        prev7 = [x for x in worked if last - _td(14) < x <= last - _td(7)]
        a7 = sum(d["rev"][x] for x in last7) / len(last7) if last7 else 0
        p7 = sum(d["rev"][x] for x in prev7) / len(prev7) if prev7 else 0
        trend = "" if not (last7 and prev7) else ("↑" if a7 > p7 * 1.03 else "↓" if a7 < p7 * 0.97 else "→")
        wk_worked = [x for x in this_week if x in d["pts"]]
        rows.append({"doctor": name, "fm": d["fm"], "daily_pts": d["pts"], "daily_rev": d["rev"], "days_worked": n_w,
                     "pts": pts, "pt_target": pt_target, "pt_bal": pts - pt_target,
                     "rev": rev, "rv_target": rv_target, "rv_bal": rev - rv_target,
                     "pt_pct": pts / pt_target if pt_target else 0, "rv_pct": rev / rv_target if rv_target else 0,
                     "fc_rev": fc_r, "fc_pts": fc_p, "month_rv_target": month_rv_target, "month_pt_target": month_pt_target,
                     "need_rev": need_r, "need_pts": need_p, "trend": trend,
                     "wk_pts": sum(d["pts"][x] for x in wk_worked), "wk_rev": sum(d["rev"][x] for x in wk_worked),
                     "wk_pt_target": t["balls"] * len(wk_worked), "wk_rv_target": t["runs"] * len(wk_worked),
                     "daily_rv_target": t["runs"], "daily_pt_target": t["balls"]})
    rows.sort(key=lambda r: -r["rv_pct"])

    team_rv = sum(TARGETS["fm" if fm else "gp"]["runs"] for _, fm in TEAM)
    team_pt = sum(TARGETS["fm" if fm else "gp"]["balls"] for _, fm in TEAM)
    elapsed = len(all_days)
    c_pts = {dd: sum(r["daily_pts"].get(dd, 0) for r in rows) for dd in all_days}
    c_rev = {dd: sum(r["daily_rev"].get(dd, 0.0) for r in rows) for dd in all_days}
    tot_p, tot_r = sum(c_pts.values()), sum(c_rev.values())
    gp_t = TARGETS["gp"]
    # the vacant GP place is empty on days when no GP outside the planned team (e.g. the doctor who left) saw patients
    team_names = {n for n, _ in TEAM}
    extra_gp = [r for r in rows if r["doctor"] not in team_names and not r["fm"]]
    vac_days = 0
    if VACANCY in team_names:
        vac_days = sum(1 for dd in all_days if not any(dd in r["daily_pts"] for r in extra_gp))
    clinic = {"pts": tot_p, "rev": tot_r, "pt_target": team_pt * elapsed, "rv_target": team_rv * elapsed,
              "month_pt_target": team_pt * month_days, "month_rv_target": team_rv * month_days,
              "fc_pts": tot_p / elapsed * month_days, "fc_rev": tot_r / elapsed * month_days,
              "need_rev": (team_rv * month_days - tot_r) / remaining if remaining else 0,
              "need_pts": (team_pt * month_days - tot_p) / remaining if remaining else 0,
              "daily_pts": c_pts, "daily_rev": c_rev, "team_rv": team_rv, "team_pt": team_pt,
              "vacancy_pts": gp_t["balls"] * vac_days, "vacancy_rev": gp_t["runs"] * vac_days, "vacancy_days": vac_days}

    def best_worst(keys, field):
        ks = [k for k in keys if k in c_pts]
        if not ks:
            return None
        src = c_pts if field == "pts" else c_rev
        return max(ks, key=lambda k: src[k]), min(ks, key=lambda k: src[k])

    def rank(field_done, field_target, scope):
        out = []
        for r in rows:
            if scope == "month":
                done, tgt = r[field_done], r[field_target]
            else:
                done, tgt = r["wk_" + field_done], r["wk_" + field_target]
            if tgt:
                out.append((r["doctor"], done, done / tgt))
        if not out:
            return None
        out.sort(key=lambda x: -x[2])
        return out[0], out[-1]

    return {"days": all_days, "first": first, "last": last, "month_days": month_days, "remaining": remaining,
            "elapsed": elapsed, "weeks": weeks, "this_week": this_week, "rows": rows, "clinic": clinic,
            "rank": {"month": {"pts": rank("pts", "pt_target", "month"), "rev": rank("rev", "rv_target", "month")},
                     "week": {"pts": rank("pts", "pt_target", "week"), "rev": rank("rev", "rv_target", "week")}},
            "best_day": {"month": {"pts": best_worst(all_days, "pts"), "rev": best_worst(all_days, "rev")},
                         "week": {"pts": best_worst(this_week, "pts"), "rev": best_worst(this_week, "rev")}}}
