"""EMC Revenue Scorecard - Streamlit page.

Page of the exclusive-report-dashboard app (emc_logic.py sits in the repo root).
Upload the raw HIS ProcedureDetails report; it is corrected, scored ball by ball and can be emailed to management.
"""
import hmac
import html as _h
import os
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[1]):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import emc_logic as L  # noqa: E402
import importlib as _il  # noqa: E402
# Streamlit keeps imported modules in memory; reload emc_logic when the file on GitHub has changed
try:
    _lm_mtime = Path(L.__file__).stat().st_mtime
    if getattr(L, "_loaded_mtime", None) != _lm_mtime:
        L = _il.reload(L)
        L._loaded_mtime = _lm_mtime
except Exception:  # noqa: BLE001
    pass

st.set_page_config(page_title="EMC Revenue Scorecard", page_icon="🏏", layout="wide")


# ---------------------------------------------------------------- password
def _require_password():
    """Stop the page until the SCORECARD_PASSWORD from the app's Secrets is entered.

    The password is never kept in the code. If it is missing from Secrets the page stays locked.
    """
    if st.session_state.get("_scorecard_ok"):
        return
    try:
        expected = str(st.secrets.get("SCORECARD_PASSWORD", "")).strip()
    except Exception:  # noqa: BLE001  no secrets file
        expected = ""
    st.title("EMC Revenue Scorecard")
    if not expected:
        st.error("This page is locked. Add SCORECARD_PASSWORD in the app's Settings > Secrets to open it.")
        st.stop()
    with st.form("scorecard_login"):
        entered = st.text_input("Password", type="password", autocomplete="current-password")
        submitted = st.form_submit_button("Open", type="primary")
    if submitted:
        if hmac.compare_digest(entered.strip().encode(), expected.encode()):
            st.session_state["_scorecard_ok"] = True
            st.rerun()
        time.sleep(2)  # slow down guessing
        st.error("Wrong password. Please try again.")
    st.stop()


_require_password()

# ---------------------------------------------------------------- style
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@500;600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
:root{
  --ink:#18211C; --muted:#5D6A62; --line:#E1E6E0; --soft:#F2F5F1; --card:#FFFFFF;
  --pitch:#1E6A49; --pitch-soft:#E3F1E9; --four:#2F5FC9; --dot:#C3CCC5;
  --ok:#1E7A45; --ok-bg:#E2F3E8; --warn:#9A6200; --warn-bg:#FBF0D9; --bad:#B3261E; --bad-bg:#FBE4E1;
}
html, body, [class*="css"], .stMarkdown, .stText, p, li, label, input, button, textarea {font-family:'IBM Plex Sans', system-ui, sans-serif;}
.block-container{padding-top:3.8rem; max-width:1280px;}
h1,h2,h3{font-family:'Barlow Semi Condensed', 'Arial Narrow', sans-serif !important; letter-spacing:.01em;}

/* hero */
.hero{background:linear-gradient(135deg,#123F2C 0%,#1E6A49 70%,#2A7F59 100%); color:#fff; border-radius:16px;
      padding:26px 30px; display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:16px; margin-bottom:18px;}
.hero h1{color:#fff !important; font-size:38px; margin:0; line-height:1.05; padding:0;}
.hero p{color:#CFE6D9; margin:6px 0 0; font-size:14px;}
.hero .chips{display:flex; gap:8px; flex-wrap:wrap;}
.chip{background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.22); color:#fff; padding:5px 12px;
      border-radius:999px; font-size:12.5px; font-weight:500; white-space:nowrap;}

/* KPI tiles */
.kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:14px; margin:6px 0 18px;}
.kpi{background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px 18px;}
.kpi .lbl{font-size:11px; text-transform:uppercase; letter-spacing:.09em; color:var(--muted); font-weight:600;}
.kpi .val{font-family:'Barlow Semi Condensed',sans-serif; font-size:36px; font-weight:700; color:var(--ink); line-height:1.1; margin-top:4px;}
.kpi .val small{font-size:17px; color:var(--muted); font-weight:500;}
.kpi .sub{font-size:12.5px; color:var(--muted); margin-top:2px;}
.bar{height:6px; background:var(--soft); border-radius:4px; margin-top:10px; overflow:hidden;}
.bar i{display:block; height:100%; border-radius:4px; background:var(--pitch);}

/* doctor cards */
.docs{display:grid; grid-template-columns:repeat(auto-fill,minmax(360px,1fr)); gap:16px; margin-top:4px;}
.doc{background:var(--card); border:1px solid var(--line); border-radius:16px; padding:18px 20px; box-shadow:0 1px 2px rgba(24,33,28,.04);}
.doc .top{display:flex; justify-content:space-between; align-items:flex-start; gap:10px;}
.doc .name{font-family:'Barlow Semi Condensed',sans-serif; font-size:21px; font-weight:700; color:var(--ink); line-height:1.15;}
.doc .role{font-size:12px; color:var(--muted);}
.pill{display:inline-block; font-size:11px; font-weight:700; letter-spacing:.07em; padding:4px 10px; border-radius:999px; white-space:nowrap;}
.p-ON{background:var(--ok-bg); color:var(--ok);} .p-WATCH{background:var(--warn-bg); color:var(--warn);} .p-CHECK{background:var(--bad-bg); color:var(--bad);}
.score{display:flex; align-items:baseline; gap:8px; margin:12px 0 2px;}
.score .runs{font-family:'Barlow Semi Condensed',sans-serif; font-size:40px; font-weight:700; color:var(--ink); line-height:1;}
.score .of{font-size:13px; color:var(--muted);}
.stats{display:grid; grid-template-columns:repeat(6,1fr); gap:6px; margin:14px 0 10px;}
.stat{background:var(--soft); border-radius:10px; padding:8px 6px; text-align:center;}
.stat b{display:block; font-family:'Barlow Semi Condensed',sans-serif; font-size:19px; white-space:nowrap; color:var(--ink); line-height:1.1;}
.stat span{font-size:9.5px; color:var(--muted); text-transform:uppercase; letter-spacing:.06em;}
.stat{position:relative;}
.rsub{position:absolute; top:6px; right:6px; font-style:normal; font-size:10.5px; font-weight:700; color:#fff;
      background:#7D8A83; border-radius:999px; padding:1px 6px;}
.stat.r b{color:#7D8A83;}
.gaps{display:grid; grid-template-columns:1fr 1fr; gap:6px; margin:-4px 0 10px;}
.gaps .stat{display:flex; align-items:center; justify-content:center; gap:10px; padding:9px 6px;}
.p-VAC,.p-OFF{background:#EEF1EF; color:#5D6A62;} .doc.st-VAC,.doc.st-OFF{border-left:5px solid #9AA79F; background:#FAFBFA;}
.doc.hire{border:1.5px dashed #E0A93B; border-left:5px solid #E0A93B; background:#FFFBF2;}
.hico{display:inline-flex; align-items:center; justify-content:center; width:30px; height:30px; border-radius:50%; background:#E0A93B; color:#fff; font-weight:700; margin-right:10px; vertical-align:middle;}
.p-HIRE{background:#FBEBC8; color:#8A5A00;}
.hrow{display:grid; grid-template-columns:1fr 1fr; gap:8px; margin:16px 0 10px;}
.hbox{background:#fff; border:1px solid #F1D9A4; border-radius:12px; padding:12px 14px;}
.hbox span{display:block; font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:#8A5A00; font-weight:600; margin-bottom:4px;}
.hbox b{display:block; font-family:'Barlow Semi Condensed',sans-serif; font-size:20px; color:#18211C; line-height:1.25;}
.hbox.big{background:#FBEBC8; border-color:#E0A93B;} .hbox.big b{color:#8A5A00; font-size:22px;}
.hnote{font-size:12.5px; color:#8A5A00;}
.kpi .hl{background:#E3F1E9; color:#17553A; font-weight:700; padding:1px 7px; border-radius:6px;}
.kpi .hl.warn{background:#FBE4E1; color:#8E1F18;}
.mtdwrap{overflow-x:auto; margin-bottom:18px; border:1px solid var(--line); border-radius:12px;}
.mtd{border-collapse:separate; border-spacing:0; font-size:12.5px; background:var(--card); min-width:100%;}
.mtd th{background:var(--soft); color:var(--muted); font-size:10.5px; text-transform:uppercase; letter-spacing:.05em; padding:7px 8px;
        text-align:right; border-bottom:1px solid var(--line); white-space:nowrap; position:sticky; top:0;}
.mtd td{padding:6px 8px; text-align:right; border-bottom:1px solid var(--line); white-space:nowrap; font-variant-numeric:tabular-nums;}
.mtd th:first-child,.mtd td:first-child{text-align:left; position:sticky; left:0; background:var(--card); z-index:1; font-weight:600;}
.mtd th:first-child{background:var(--soft);}
.mtd td.ok{background:#E2F3E8; color:#17553A;} .mtd td.bad{background:#FBE4E1; color:#8E1F18;} .mtd td.off{color:#B5BDB8;}
.mtd td.wk,.mtd th.wk{background:#EEF3FB; font-weight:700;} .mtd td.big{font-weight:700;}
.mtd td.pos{color:#1E7A45; font-weight:700;} .mtd td.neg{color:#B3261E; font-weight:700;}
.mtd tr.tot td{background:var(--soft); font-weight:700;}
.rk{display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin:6px 0 16px;}
.rk .c{background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px 12px;}
.rk .c .h{font-size:10.5px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); font-weight:600; margin-bottom:6px;}
.rk .c .t{font-size:13px; padding:2px 0;} .rk .c .t b{font-weight:700;}
.mbox{display:grid; grid-template-columns:1.6fr 1fr; gap:14px; margin:-6px 0 18px;}
.kpi.month{border:1.5px solid #1E6A49; background:#FBFDFB;}
.mrow{display:flex; gap:28px; flex-wrap:wrap;} .warnmiss{color:#9A6200 !important; font-weight:600;}
.monthline{margin:6px 0 2px; font-size:12.5px; color:var(--muted);}
.rxbox{display:grid; grid-template-columns:1.3fr 1fr 1fr; gap:6px; margin:10px 0 4px;}
.rxbox div{border-radius:10px; padding:8px 10px; background:var(--soft);}
.rxbox div.amt{background:#E3F1E9; border:1px solid #BFE0CE;}
.rxbox b{display:block; font-family:'Barlow Semi Condensed',sans-serif; font-size:22px; line-height:1.1; color:var(--ink); white-space:nowrap;}
.rxbox div.amt b{color:#17553A; font-size:24px;}
.rxbox div.bad b{color:#B3261E;} .rxbox div.ok b{color:#1E7A45;}
.rxbox span{font-size:9.5px; color:var(--muted); text-transform:uppercase; letter-spacing:.06em;}
.kpi .amtbox{background:#E3F1E9; border:1px solid #BFE0CE; border-radius:10px; padding:8px 10px; margin-top:6px;}
.kpi .amtbox .big{font-family:'Barlow Semi Condensed',sans-serif; font-size:34px; font-weight:700; color:#17553A; line-height:1.05;}
.kpi .amtbox .big small{font-size:15px; font-weight:600;}
.kpi .amtbox .sm{font-size:12px; color:#2E5E45;}
.mx{display:flex; gap:10px; flex-wrap:wrap; margin-top:12px;}
.mx > div{background:#fff; border:1px solid var(--line); border-radius:10px; padding:8px 12px; min-width:150px;}
.mx .t{font-size:10px; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); font-weight:600;}
.mx .t2{font-size:11px; color:var(--muted);}
.mx .v{font-family:'Barlow Semi Condensed',sans-serif; font-weight:700; font-size:22px; line-height:1.15; color:var(--ink);} .mx .v.g{color:#17553A;}
.cpbox{margin-top:8px; border:1px solid var(--line); border-radius:12px; padding:10px 14px; background:#FCFDFC;}
.cpbox .row{display:grid; grid-template-columns:1fr 1fr; gap:8px;}
.cpbox .t{font-size:10px; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); font-weight:600;}
.cpbox .v{font-family:'Barlow Semi Condensed',sans-serif; font-weight:700; font-size:24px; line-height:1.1; margin-top:2px; color:var(--ink);}
.cpbox .v.g{color:#17553A;} .cpbox .foot{font-size:11.5px; color:var(--muted); margin-top:4px;}
.nc{display:inline-block; font-weight:700; padding:0 6px; border-radius:6px; background:#EEF1EF; color:var(--ink); white-space:nowrap;}
.nc.g{background:#E3F1E9; color:#17553A;} .nc.r{background:#FBE4E1; color:#8E1F18;} .nc.b{background:#E6EEFB; color:#1F4E9C;}
.rxline{margin:8px 0 2px; padding:7px 10px; border-radius:10px; font-size:12.5px;}
.rxline.rxbad{background:#FBE4E1; color:#8E1F18;} .rxline.rxok{background:#E2F3E8; color:#17553A;}
.empty b{display:inline !important; font:inherit !important; font-weight:700 !important; color:#18211C !important;}
.empty{background:#F2F5F1; border:1px dashed #C9D2CB; border-radius:10px; padding:10px 12px; font-size:13px; color:#5D6A62; margin:4px 0 8px;}
.stat.gb{background:#FBE4E1; border:1px solid #F1B8B1;} .stat.gb b{color:#B3261E; font-size:16px;} .stat.gb span{color:#B3261E;}
.stat.gg{background:#E2F3E8; border:1px solid #A9D8B9;} .stat.gg b{color:#1E7A45; font-size:16px;} .stat.gg span{color:#1E7A45;}
.kpi .gapline{display:inline-block; margin-top:6px; padding:3px 10px; border-radius:999px; font-size:12.5px; font-weight:700;}
.kpi .gapline.gb{background:#FBE4E1; color:#B3261E;} .kpi .gapline.gg{background:#E2F3E8; color:#1E7A45;}
.tbl td.cr{color:#7D8A83; font-weight:700;}
.stat .mini{display:block; height:4px; background:#E4E9E6; border-radius:4px; margin:5px 8px 3px; overflow:hidden;}
.stat .mini i{display:block; height:100%; background:#2F5FC9; border-radius:4px;}
.stat b small{font-size:13px; color:var(--muted); font-weight:600;}
.doc.st-ON{border-left:5px solid #1E6A49;} .doc.st-WATCH{border-left:5px solid #C98A12;} .doc.st-CHECK{border-left:5px solid #B3261E;}
.rank{display:inline-flex; align-items:center; justify-content:center; width:30px; height:30px; border-radius:50%;
      background:var(--soft); color:var(--ink); font:700 14px 'Barlow Semi Condensed',sans-serif; margin-right:10px; vertical-align:middle;}
.rank.r1{background:#E9C46A; color:#4A3A07;} .rank.r2{background:#CFD6DA; color:#33413A;} .rank.r3{background:#D9A47A; color:#4A2A10;}
.made.chips-row{display:flex; flex-wrap:wrap; gap:6px;}
.chip-i b{font-weight:700; margin-left:3px; opacity:.7;}
.board{display:flex; gap:12px; flex-wrap:wrap; margin:4px 0 16px;}
.board .b{flex:1; min-width:200px; background:var(--card); border:1px solid #E4E9E6; border-radius:14px; padding:12px 16px; display:flex; align-items:center; gap:12px;}
.board .b .nm{font-weight:700; color:var(--ink);} .board .b .sm{font-size:12.5px; color:var(--muted);}
.stat.f b{color:var(--four);} .stat.s b{color:var(--pitch);}
.strip{display:flex; flex-wrap:wrap; gap:3px; margin-top:6px;}
.ball{width:15px; height:15px; border-radius:50%; font:700 8.5px/15px 'IBM Plex Sans',sans-serif; text-align:center; color:#fff; box-sizing:border-box;}
.b0{border:1.5px solid var(--dot);} .b4{background:var(--four);} .b6{background:var(--pitch);}
.need{font-size:12.5px; color:var(--muted); margin-top:10px;}
.need b{color:var(--ink);}
.made{font-size:12.5px; color:var(--muted); margin-top:10px; line-height:1.6;}
.made b{color:var(--ink); font-weight:600;}
.ball{cursor:default;}
.tag4{color:var(--four); font-weight:700;} .tag6{color:var(--pitch); font-weight:700;}
.sl{display:grid; gap:8px; padding:4px 0 6px;}
.bP{background:#FFFFFF; color:#9A6200; border:1.5px dashed #E0A526;}
.stats.s7{grid-template-columns:repeat(7,1fr);}
.stat.pend{background:#FFF3D6; box-shadow:inset 0 0 0 2px #E0A526;} .stat.pend b,.stat.pend span{color:#9A6200;} .stat.pend span{font-weight:700;}
.pline{background:#FFF8E6; border:1px solid #F1D79A; border-radius:10px; padding:8px 12px; font-size:12.5px; color:#6B4A00; margin-top:10px; line-height:1.9;}
.pline b{color:#9A6200;} .pchip{display:inline-block; background:#fff; border:1px solid #F1D79A; border-radius:6px; padding:0 7px; margin:0 2px; font-weight:700; white-space:nowrap;}
.pgap{display:inline-block; background:#FFF3D6; color:#9A6200; border-radius:6px; padding:0 7px; font-size:12px; font-weight:700; margin-left:4px;}
.bF{background:#FFFFFF; color:#9AA79F; border:1.5px dashed #C3CCC5;}
.bR{background:#7D8A83; color:#fff;} .bX{background:#E07B39; color:#fff;}
.ball.warn{box-shadow:0 0 0 2px #fff, 0 0 0 4px #D62D20;}
.bb.bR{background:#7D8A83;} .bb.bX{background:#E07B39;}
.chip-i.ref{background:#FDEBDD; color:#9A4A14;}
.sr{display:grid; grid-template-columns:34px 150px 1fr 70px; gap:14px; align-items:center; background:var(--card);
    border:1px solid var(--line); border-radius:12px; padding:10px 14px;}
.bb{width:30px; height:30px; border-radius:50%; color:#fff; font:700 14px/30px 'Barlow Semi Condensed',sans-serif; text-align:center;}
.bb.b4{background:var(--four);} .bb.b6{background:var(--pitch);}
.sr-id b{display:block; font-size:13.5px; color:var(--ink); font-variant-numeric:tabular-nums;}
.sr-id span{font-size:12px; color:var(--muted);}
.sr-items{display:flex; flex-wrap:wrap; gap:6px;}
.chip-i{font-size:12.5px; padding:4px 10px; border-radius:999px; font-weight:500; white-space:nowrap;}
.chip-i em{font-style:normal; font-weight:700; margin-left:4px; opacity:.85;}
.chip-i.lab{background:#E8EEFB; color:#2546A0;} .chip-i.proc{background:var(--pitch-soft); color:#17553A;}
.sr-runs{text-align:right; font-family:'Barlow Semi Condensed',sans-serif; font-size:20px; font-weight:700; color:var(--ink); line-height:1;}
.sr-runs span{display:block; font-family:'IBM Plex Sans',sans-serif; font-size:10.5px; font-weight:500; color:var(--muted); text-transform:uppercase; letter-spacing:.06em;}
.tbl td.nm,.tbl th.nm{text-align:left; color:var(--muted); font-size:12.5px; white-space:normal; min-width:180px;}
.tbl.ins td.nm{color:#33413A; min-width:220px;}

/* tables */
.tbl{width:100%; border-collapse:separate; border-spacing:0; background:var(--card); border:1px solid var(--line); border-radius:12px; overflow:hidden; font-size:13.5px; margin-bottom:18px;}
.tbl th{background:var(--soft); color:var(--muted); font-size:11px; text-transform:uppercase; letter-spacing:.07em; font-weight:600; padding:9px 12px; text-align:right; border-bottom:1px solid var(--line);}
.tbl td{padding:9px 12px; text-align:right; border-bottom:1px solid var(--line); color:var(--ink); font-variant-numeric:tabular-nums;}
.tbl th:first-child,.tbl td:first-child{text-align:left;}
.tbl tr:last-child td{border-bottom:0;}
.tbl tr.tot td{font-weight:600; background:var(--soft);}
.tbl .c4{color:var(--four); font-weight:600;} .tbl .c6{color:var(--pitch); font-weight:600;}
.sec{font-family:'Barlow Semi Condensed',sans-serif; font-size:19px; font-weight:700; color:var(--ink); margin:14px 0 8px;}
.legend{display:flex; gap:16px; flex-wrap:wrap; font-size:12.5px; color:var(--muted); align-items:center; margin:2px 0 12px;}
.legend span{display:inline-flex; gap:6px; align-items:center;}
.note{font-size:12.5px; color:var(--muted);}
.empty{background:var(--card); border:1.5px dashed var(--line); border-radius:16px; padding:34px; text-align:center; color:var(--muted);}
.empty b{display:block; font-family:'Barlow Semi Condensed',sans-serif; font-size:22px; color:var(--ink); margin-bottom:6px;}
div[data-testid="stTabs"] button p{font-weight:600;}
</style>
""", unsafe_allow_html=True)

E = _h.escape


def fmt(n):
    return f"{n:,.0f}"


def table(df, cols, money=(), four="4s", six="6s", total_key=None):
    th = "".join(f"<th>{E(c)}</th>" for c in cols)
    body = ""
    for _, r in df.iterrows():
        tot = total_key is not None and str(r[cols[0]]) == total_key
        tds = ""
        for c in cols:
            v = r[c]
            if v is None or (isinstance(v, float) and pd.isna(v)):
                v = "–"
            elif c in money:
                v = fmt(v)
            cls = ' class="c4"' if c == four else ' class="c6"' if c == six else ""
            tds += f"<td{cls}>{E(str(v))}</td>"
        body += f'<tr{" class=tot" if tot else ""}>{tds}</tr>'
    return f'<table class="tbl"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


# ---------------------------------------------------------------- header + controls
def _secret(name, default=""):
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:  # no secrets file
        pass
    return os.environ.get(name, default)


# ---------------------------------------------------------------- keep the last report (S3, else a local file)
import hashlib  # noqa: E402
import json  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402

UAE = timezone(timedelta(hours=4))
S3_PREFIX = (_secret("S3_BASE_PREFIX").strip("/") + "/" if _secret("S3_BASE_PREFIX") else "") + "emc_scorecard/"
LOCAL_DIR = Path(__file__).resolve().parent / ".emc_last_report"


def _s3():
    bucket = _secret("S3_BUCKET_NAME")
    if not bucket:
        return None, None
    try:
        import boto3
        kw = {"region_name": _secret("AWS_REGION") or None}
        if _secret("AWS_ACCESS_KEY_ID"):
            kw.update(aws_access_key_id=_secret("AWS_ACCESS_KEY_ID"), aws_secret_access_key=_secret("AWS_SECRET_ACCESS_KEY"))
        return boto3.client("s3", **kw), bucket
    except Exception:  # noqa: BLE001
        return None, None


def _slot_dir(slot):
    return LOCAL_DIR if slot == "latest" else LOCAL_DIR / "months" / slot


def _put(slot, name, data):
    s3, bucket = _s3()
    if s3:
        s3.put_object(Bucket=bucket, Key=f"{S3_PREFIX}{'latest' if slot == 'latest' else 'months/' + slot}/{name}", Body=data)
    else:
        d = _slot_dir(slot)
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_bytes(data)


def _get(slot, name):
    s3, bucket = _s3()
    if s3:
        try:
            return s3.get_object(Bucket=bucket, Key=f"{S3_PREFIX}{'latest' if slot == 'latest' else 'months/' + slot}/{name}")["Body"].read()
        except Exception:  # noqa: BLE001
            pass
    f = _slot_dir(slot) / name
    return f.read_bytes() if f.exists() else None


def saved_months():
    """Months kept in the archive (YYYY-MM), newest first."""
    out = set()
    s3, bucket = _s3()
    if s3:
        try:
            r = s3.list_objects_v2(Bucket=bucket, Prefix=S3_PREFIX + "months/", Delimiter="/")
            out |= {c["Prefix"].rstrip("/").split("/")[-1] for c in r.get("CommonPrefixes", [])}
        except Exception:  # noqa: BLE001
            pass
    d = LOCAL_DIR / "months"
    if d.exists():
        out |= {x.name for x in d.iterdir() if x.is_dir()}
    return sorted(out, reverse=True)


def _report_month(proc, name):
    try:
        ds = sorted({l["date"] for l in L.read_report(proc, name)}, key=lambda d: d[6:10] + d[3:5] + d[:2])
        return f"{ds[-1][6:10]}-{ds[-1][3:5]}" if ds else ""
    except Exception:  # noqa: BLE001
        return ""


def latest_month():
    try:
        m = json.loads(_get("latest", "meta.json") or b"{}")
    except Exception:  # noqa: BLE001
        return ""
    if m.get("ym"):
        return m["ym"]
    rb = _get("latest", "report.xlsx")
    return _report_month(rb, m.get("name", "report.xlsx")) if rb else ""


def archive_latest_once():
    """First run after this update: copy the current reports into their month archive so the month shows in the list."""
    if st.session_state.get("_archived_once"):
        return
    st.session_state["_archived_once"] = True
    ym = latest_month()
    if not ym or ym in saved_months():
        return
    try:
        for n in ("report.xlsx", "registration.xlsx", "rxmatch.xlsx", "referral_0.xlsx", "referral_1.xlsx"):
            d = _get("latest", n)
            if d is not None:
                _put(ym, n, d)
        m = json.loads(_get("latest", "meta.json") or b"{}")
        m["ym"] = ym
        _put(ym, "meta.json", json.dumps(m).encode())
    except Exception:  # noqa: BLE001
        pass


def save_bundle(proc, proc_name, refs, reg=None, rx=None, copay=None):
    """Save the reports in the month archive (months/YYYY-MM) and, when it is the newest month, as the page's current data."""
    now = datetime.now(UAE)
    ym = _report_month(proc, proc_name)
    meta = {"name": proc_name, "uploaded_at": now.strftime("%d-%m-%Y %I:%M %p"), "ym": ym,
            "refs": [n for _, n in refs], "reg": reg[1] if reg else "", "rx": rx[1] if rx else "", "copay": copay}
    _lm = latest_month()
    slots = ([ym] if ym else []) + (["latest"] if (not ym or not _lm or ym >= _lm) else [])
    where = "S3" if _s3()[0] else "server"
    try:
        for slot in slots:
            _put(slot, "report.xlsx", proc)
            for i, (data, _) in enumerate(refs):
                _put(slot, f"referral_{i}.xlsx", data)
            if rx:
                _put(slot, "rxmatch.xlsx", rx[0])
            if reg:
                _put(slot, "registration.xlsx", reg[0])
            _put(slot, "meta.json", json.dumps(meta).encode())
    except Exception as e:  # noqa: BLE001
        st.warning(f"Could not save ({e}).")
    return where, meta, ("latest" in slots), ym


def _copay_key(ym):
    return f"{S3_PREFIX}copay/{ym}.json"


def load_copays(ym):
    """Copay collected, typed in per day: {"YYYY-MM-DD": {"emc": x, "pharmacy": y}}."""
    s3, bucket = _s3()
    if s3:
        try:
            return json.loads(s3.get_object(Bucket=bucket, Key=_copay_key(ym))["Body"].read())
        except Exception:  # noqa: BLE001
            pass
    f = LOCAL_DIR / f"copay_{ym}.json"
    try:
        return json.loads(f.read_text()) if f.exists() else {}
    except Exception:  # noqa: BLE001
        return {}


def save_copays(ym, data):
    body = json.dumps(data, sort_keys=True)
    s3, bucket = _s3()
    if s3:
        try:
            s3.put_object(Bucket=bucket, Key=_copay_key(ym), Body=body.encode())
            return
        except Exception:  # noqa: BLE001
            pass
    LOCAL_DIR.mkdir(exist_ok=True)
    (LOCAL_DIR / f"copay_{ym}.json").write_text(body)


def copay_sum(day_list, kind):
    """Sum of typed-in copay for the given dd-mm-yyyy days; None if nothing was entered for any of them."""
    vals, cache = [], {}
    for d_ in day_list:
        dd = datetime.strptime(d_, "%d-%m-%Y")
        ym = f"{dd:%Y-%m}"
        if ym not in cache:
            cache[ym] = load_copays(ym)
        store = cache[ym]
        v = store.get(f"{dd:%Y-%m-%d}", {}).get(kind)
        if v is not None:
            vals.append(v)
    return sum(vals) if vals else None


def load_bundle(slot="latest"):
    try:
        meta = json.loads(_get(slot, "meta.json") or b"null")
        proc = _get(slot, "report.xlsx")
        if not meta or proc is None:
            return None, None, [], None, None
        refs = [(_get(slot, f"referral_{i}.xlsx"), n) for i, n in enumerate(meta.get("refs", []))]
        refs = [(d, n) for d, n in refs if d is not None]
        reg = (_get(slot, "registration.xlsx"), meta["reg"]) if meta.get("reg") else None
        rx = (_get(slot, "rxmatch.xlsx"), meta["rx"]) if meta.get("rx") else None
        return proc, meta, refs, reg, rx
    except Exception:  # noqa: BLE001
        return None, None, [], None, None


archive_latest_once()
_months_saved = saved_months()
_lm_now = latest_month()
_mopts = ["Latest upload"] + [m for m in _months_saved if m != _lm_now]
_view = st.selectbox("Month", _mopts, index=_mopts.index(st.session_state.get("view_month", "Latest upload"))
                     if st.session_state.get("view_month", "Latest upload") in _mopts else 0,
                     format_func=lambda m: ((datetime.strptime(_lm_now, "%Y-%m").strftime("%B %Y") + " · latest upload") if (m == "Latest upload" and _lm_now)
                                           else m if m == "Latest upload" else datetime.strptime(m, "%Y-%m").strftime("%B %Y") + " (saved)"),
                     help="Every month you upload is kept. Pick a past month to see its full scorecard again.")
if st.session_state.get("view_loaded") != _view:
    st.session_state["bundle"] = load_bundle("latest" if _view == "Latest upload" else _view)
    st.session_state["view_loaded"] = _view
    st.session_state["view_month"] = _view
if "bundle" not in st.session_state or len(st.session_state["bundle"]) != 5:
    st.session_state["bundle"] = load_bundle()
report_bytes, report_meta, ref_files, reg_file, rx_file = st.session_state["bundle"]

# ---------------------------------------------------------------- upload (hidden once processed) + check time
up_col, chk_col = st.columns([3, 2], vertical_alignment="top")
with up_col:
    with st.expander("Upload reports" if report_bytes is None else "Upload new reports",
                     expanded=report_bytes is None):
        with st.form("upload_form", clear_on_submit=True, border=False):
            f_proc = st.file_uploader("1 · HIS ProcedureDetails report", type=["xlsx", "xls"],
                                      help="Coded or not coded. The file is corrected automatically.")
            f_ref_in = st.file_uploader("2 · Referral report: Family Medicine (optional)", type=["xlsx", "xls"],
                                        help="HIS Referral report for referrals to Family Medicine.")
            f_ref_out = st.file_uploader("3 · Referral report: outside hospitals (optional)", type=["xlsx", "xls"],
                                         help="HIS Referral report for referrals to Lifecare and other hospitals.")
            f_reg = st.file_uploader("4 · Registration List (optional)", type=["xlsx", "xls"],
                                     help="HIS Registration List. Adds free follow-up visits (no bill) as F balls so the patient count matches reception.")
            f_rx = st.file_uploader("5 · Pharmacy claims report (optional)", type=["xlsx", "xls"],
                                    help="Excellent Pharmacy claims report (RxId, VisitID …) or the older Rx_Match Excel. Matched to EMC patients by VisitID.")
            st.markdown("**Copay collected (optional)** · typed in per day, kept for the whole month")
            _now = datetime.now(UAE)
            c1_, c2_, c3_ = st.columns([1.1, 1, 1])
            f_cp_day = c1_.date_input("Day", value=(_now - timedelta(days=1)).date() if _now.hour < 6 else _now.date(), format="DD-MM-YYYY")
            f_cp_emc = c2_.number_input("EMC copay (AED)", min_value=0.0, step=50.0, format="%.2f", value=None,
                                        help="Copay collected at Excellent Medical Center reception on this day.")
            f_copay = c3_.number_input("Pharmacy copay (AED)", min_value=0.0, step=50.0, format="%.2f", value=None,
                                       help="Copay collected at Excellent Pharmacy on this day (cash closing).")
            go = st.form_submit_button("Process reports", type="primary")
        if go:
            if not f_proc and report_bytes is None:
                st.error("Add the ProcedureDetails report first.")
            elif not any((f_proc, f_ref_in, f_ref_out, f_reg, f_rx)) and f_copay is None and f_cp_emc is None:
                st.info("No new file added. The saved reports are already showing.")
            else:
                try:
                    if f_proc:
                        L.read_report(f_proc.getvalue(), f_proc.name)
                    for f in (f_ref_in, f_ref_out):
                        if f:
                            L.read_referrals(f.getvalue(), f.name)
                    if f_reg:
                        L.read_registration(f_reg.getvalue(), f_reg.name)
                    if f_rx:
                        L.read_pharmacy_any(f_rx.getvalue(), f_rx.name)
                except Exception as e:  # noqa: BLE001
                    st.error(f"Could not read the files. {e}")
                else:
                    # Only the files added now are replaced; everything else stays as saved.
                    # A new ProcedureDetails report starts a new day, so the old extra files are dropped
                    # unless they are uploaded again together with it.
                    new_day = f_proc is not None
                    old_refs = {} if new_day else {n.split("::", 1)[0]: (d, n) for d, n in (ref_files or [])}
                    if f_ref_in:
                        old_refs["in"] = (f_ref_in.getvalue(), "in::" + f_ref_in.name)
                    if f_ref_out:
                        old_refs["out"] = (f_ref_out.getvalue(), "out::" + f_ref_out.name)
                    refs_in = [old_refs[k] for k in ("in", "out") if k in old_refs] + \
                              [v for k, v in old_refs.items() if k not in ("in", "out")]
                    reg_in = (f_reg.getvalue(), f_reg.name) if f_reg else (None if new_day else reg_file)
                    rx_in = (f_rx.getvalue(), f_rx.name) if f_rx else (None if new_day else rx_file)
                    proc_b = f_proc.getvalue() if f_proc else report_bytes
                    proc_n = f_proc.name if f_proc else report_meta["name"]
                    if f_copay is not None or f_cp_emc is not None:
                        _ym, _dk = f"{f_cp_day:%Y-%m}", f"{f_cp_day:%Y-%m-%d}"
                        _store = load_copays(_ym)
                        _e = _store.setdefault(_dk, {})
                        if f_cp_emc is not None:
                            _e["emc"] = round(f_cp_emc, 2)
                        if f_copay is not None:
                            _e["pharmacy"] = round(f_copay, 2)
                        save_copays(_ym, _store)
                    if not any((f_proc, f_ref_in, f_ref_out, f_reg, f_rx)):
                        st.toast(f"Copay saved for {f_cp_day:%d-%m-%Y}.")
                        st.rerun()
                    where, meta_new, is_latest, ym_new = save_bundle(proc_b, proc_n, refs_in, reg_in, rx_in)
                    st.session_state["bundle"] = (proc_b, meta_new, refs_in, reg_in, rx_in)
                    _v = "Latest upload" if is_latest else ym_new
                    st.session_state["view_month"] = st.session_state["view_loaded"] = _v
                    st.toast(f"Saved ({where})" + ("" if is_latest else f" in the {ym_new} archive") + ". Only the new files were replaced.")
                    st.rerun()
        if report_bytes is not None:
            have = [f"ProcedureDetails: {report_meta['name']}"]
            for d_, n_ in ref_files or []:
                tag, _, nm = n_.partition("::")
                have.append(("Referral FM: " if tag == "in" else "Referral outside: " if tag == "out" else "Referral: ") + (nm or n_))
            if reg_file:
                have.append(f"Registration List: {reg_file[1]}")
            if rx_file:
                have.append(f"Pharmacy: {rx_file[1]}")
            st.caption("Saved now: " + " · ".join(have) + ". Add only what is new; a new ProcedureDetails report starts a new day.")
with up_col:
    with st.expander("Copay by day · view or correct"):
        _now = datetime.now(UAE)
        _months = [f"{(_now.year * 12 + _now.month - 1 - i) // 12}-{(_now.month - 1 - i) % 12 + 1:02d}" for i in range(3)]
        _ym = st.selectbox("Month", _months, format_func=lambda m: datetime.strptime(m, "%Y-%m").strftime("%B %Y"), key="cp_month")
        import calendar as _cal
        _y, _m = int(_ym[:4]), int(_ym[5:])
        _last = _now.day if (_y, _m) == (_now.year, _now.month) else _cal.monthrange(_y, _m)[1]
        _store = load_copays(_ym)
        _rows = [{"Date": f"{i:02d}-{_m:02d}-{_y}",
                  "EMC copay": _store.get(f"{_y}-{_m:02d}-{i:02d}", {}).get("emc"),
                  "Pharmacy copay": _store.get(f"{_y}-{_m:02d}-{i:02d}", {}).get("pharmacy")} for i in range(1, _last + 1)]
        _ed = st.data_editor(pd.DataFrame(_rows), hide_index=True, width="stretch", key=f"cp_editor_{_ym}",
                             column_config={"Date": st.column_config.TextColumn(disabled=True),
                                            "EMC copay": st.column_config.NumberColumn(min_value=0.0, step=1.0, format="%.2f"),
                                            "Pharmacy copay": st.column_config.NumberColumn(min_value=0.0, step=1.0, format="%.2f")})
        st.caption(f"Type over any amount to correct it, clear a cell to remove it, then save. "
                   f"Month total: EMC AED {pd.to_numeric(_ed['EMC copay'], errors='coerce').sum():,.0f} · "
                   f"Pharmacy AED {pd.to_numeric(_ed['Pharmacy copay'], errors='coerce').sum():,.0f}")
        if st.button("Save copay", key="cp_save"):
            _new = {k: v for k, v in _store.items() if not k.startswith(f"{_y}-{_m:02d}-") or int(k[8:]) > _last}
            for _r in _ed.to_dict("records"):
                _dd = datetime.strptime(_r["Date"], "%d-%m-%Y")
                _e = {}
                for col_, key_ in (("EMC copay", "emc"), ("Pharmacy copay", "pharmacy")):
                    v_ = _r.get(col_)
                    if v_ is not None and not pd.isna(v_):
                        _e[key_] = round(float(v_), 2)
                if _e:
                    _new[f"{_dd:%Y-%m-%d}"] = _e
            save_copays(_ym, _new)
            st.toast("Copay saved.")
            st.rerun()

with chk_col:
    if hasattr(st, "segmented_control"):
        check = st.segmented_control("Check", list(L.PACE), default="Closing") or "Closing"
    else:
        check = st.radio("Check", list(L.PACE), index=3, horizontal=True)

lines, refs, regs, rx = None, [], [], None
if report_bytes is not None:
    try:
        lines = L.read_report(report_bytes, report_meta["name"])
        for data, n in ref_files:
            refs += L.read_referrals(data, n)
        if reg_file:
            regs = L.read_registration(reg_file[0], reg_file[1])
        if rx_file:
            rx = L.read_pharmacy_any(rx_file[0], rx_file[1])
    except Exception as e:  # noqa: BLE001
        st.error(f'Could not read the saved reports. {e}')
        lines = None

if lines is None:
    st.markdown("""
    <div class="hero"><div><h1>EMC Revenue Scorecard</h1>
    <p>Every patient is a ball. Dot = consultation only · 4 = one lab or procedure · 6 = two or more.</p></div>
    <div class="chips"><span class="chip">Daman level 3</span><span class="chip">Others level 2</span><span class="chip">Insurance money after copay</span></div></div>
    <div class="empty"><b>Upload today's reports</b>
    Add the ProcedureDetails report (and the referral reports if you have them) above, then press Process reports.</div>
    """, unsafe_allow_html=True)
    st.stop()

visits, logdf, dates = L.correct(lines)
fu_added = L.add_free_followups(visits, regs) if regs else 0
open_regs = L.open_files(regs) if regs else []
if open_regs:
    _od = {}
    for r_ in open_regs:
        k_ = L.pending_stage(r_["status"])
        _od[k_] = _od.get(k_, 0) + 1
    _who = {}
    _docs = {}
    for r_ in open_regs:
        if r_["status"] == "DOCTOR":
            _docs[r_["doctor"] or "No doctor"] = _docs.get(r_["doctor"] or "No doctor", 0) + 1
    open_txt = (f'{len(open_regs)} pending</b> (registered, not billed yet) · '
                + " · ".join(f"{k} {_od[k]}" for k in L.PENDING_STAGES if k in _od)
                + (" (" + ", ".join(f"{k} {n}" for k, n in _docs.items()) + ")" if _docs else ""))
    _last = max((r_["date"] for r_ in regs), key=lambda d_: d_[6:10] + d_[3:5] + d_[:2], default="")
    _old = [r_ for r_ in open_regs if r_["date"] != _last]
    if _old:
        open_txt += " · <b>" + str(len(_old)) + " from earlier days</b>: " + ", ".join(
            f'{r_["date"][:5]} {L.pending_stage(r_["status"])} ({r_["doctor"]}, EMR {r_["emr"]})' for r_ in _old)
else:
    open_txt = ""
ref_matched = L.apply_referrals(visits, refs) if refs else 0
all_visits, all_dates = visits, dates
if len(dates) > 1:
    _dk = lambda d_: d_[6:10] + d_[3:5] + d_[:2]
    _sorted = sorted(dates, key=_dk)
    _weeks = {}                                   # week = Monday to Sunday
    for d_ in _sorted:
        _dt = datetime.strptime(d_, "%d-%m-%Y")
        _weeks.setdefault((_dt - timedelta(days=_dt.weekday())).strftime("%Y-%m-%d"), []).append(d_)
    _wk_label = {}
    for i_, (wk_, ds_) in enumerate(sorted(_weeks.items()), 1):
        a_, b_ = datetime.strptime(ds_[0], "%d-%m-%Y"), datetime.strptime(ds_[-1], "%d-%m-%Y")
        lbl_ = f"Week {i_} · {a_:%a %d} – {b_:%a %d %b} ({len(ds_)} day{'s' if len(ds_) > 1 else ''})"
        _wk_label[lbl_] = ds_
    _opts = ["All days", "Choose dates…"] + (list(_wk_label) if len(_wk_label) > 1 else []) + _sorted
    day_pick = st.selectbox("Day or week", _opts, index=0,
                            help="The report covers several days. Pick a week (Monday to Sunday), one day, or choose any dates.")
    if day_pick == "Choose dates…":
        _d0, _d1 = datetime.strptime(_sorted[0], "%d-%m-%Y").date(), datetime.strptime(_sorted[-1], "%d-%m-%Y").date()
        _rng = st.date_input("From – to", value=(_d0, _d1), min_value=_d0, max_value=_d1, format="DD/MM/YYYY", key="sc_range")
        if isinstance(_rng, (list, tuple)) and len(_rng) == 2:
            _a, _b = _rng
        else:
            _a = _b = (_rng[0] if isinstance(_rng, (list, tuple)) else _rng)
        _keep = {d_ for d_ in _sorted if _a <= datetime.strptime(d_, "%d-%m-%Y").date() <= _b}
        if not _keep:
            st.warning("No data on those dates."); st.stop()
        visits = [v for v in visits if v["date"] in _keep]
        dates = [d_ for d_ in dates if d_ in _keep]
    elif day_pick in _wk_label:
        _keep = set(_wk_label[day_pick])
        visits = [v for v in visits if v["date"] in _keep]
        dates = [d_ for d_ in dates if d_ in _keep]
    elif day_pick != "All days":
        visits = [v for v in visits if v["date"] == day_pick]
        dates = [day_pick]
# pharmacy claims report: match to the EMC visits now on screen (EMC doctors only)
rx_note = ""
_dset = set(dates)
PENDING = {}
for r_ in (open_regs if regs else []):
    if r_["date"] in _dset:
        PENDING.setdefault(r_["doctor"], []).append(r_)


def pending_counts(doc):
    out_ = {}
    for r_ in PENDING.get(doc, []):
        k_ = L.pending_stage(r_["status"])
        out_[k_] = out_.get(k_, 0) + 1
    return [(k_, out_[k_]) for k_ in L.PENDING_STAGES if k_ in out_] + [(k_, n_) for k_, n_ in out_.items() if k_ not in L.PENDING_STAGES]


def pending_ball_html(r_):
    return (f'<i class="ball bP" title="{E("Pending · " + L.pending_stage(r_["status"]) + " · EMR " + str(r_["emr"]) + " · " + r_["date"])}">P</i>')


CP_EMC = copay_sum(dates, "emc") if dates else None
CP_PH = copay_sum(dates, "pharmacy") if dates else None
if rx and "claims" in rx:
    _claims = rx["claims"]
    rx = L.pharmacy_capture(visits, _claims, regs, dates)
    if not rx["days"]:
        rx_note = f"The pharmacy report is for {rx['date']}. Pick that day to see pharmacy capture."
        rx = None
    elif not regs:
        rx_note = "Upload the Registration List too: the pharmacy VisitID is matched through it (without it only card numbers match)."
ddf, idf, itdf, strips = L.summarize(visits, L.PACE[check])
meta = f"Date {', '.join(dates)} · {len(visits)} patients · file {report_meta['name']} · uploaded {report_meta['uploaded_at']}"
clinic = ddf[ddf["Doctor"] == "Clinic"].iloc[0]
docs = ddf[ddf["Doctor"] != "Clinic"]
doc_visits = {}
for _v in visits:
    doc_visits.setdefault(_v["doctor"], []).append(_v)


# ---------------------------------------------------------------- month ledger (daily totals kept across uploads)
def _ledger_key(ym):
    return f"{S3_PREFIX}ledger/{ym}.json"


def load_ledger(ym):
    s3, bucket = _s3()
    if s3:
        try:
            return json.loads(s3.get_object(Bucket=bucket, Key=_ledger_key(ym))["Body"].read())
        except Exception:  # noqa: BLE001
            pass
    f = LOCAL_DIR / f"ledger_{ym}.json"
    try:
        return json.loads(f.read_text()) if f.exists() else {}
    except Exception:  # noqa: BLE001
        return {}


def save_ledger(ym, data):
    body = json.dumps(data, sort_keys=True)
    s3, bucket = _s3()
    if s3:
        try:
            s3.put_object(Bucket=bucket, Key=_ledger_key(ym), Body=body.encode())
            return
        except Exception:  # noqa: BLE001
            pass
    LOCAL_DIR.mkdir(exist_ok=True)
    (LOCAL_DIR / f"ledger_{ym}.json").write_text(body)


def update_ledger(visits):
    """Store each day's totals per doctor. A re-uploaded day replaces the old one, so nothing is counted twice."""
    per = {}
    for v in visits:
        dd = datetime.strptime(v["date"], "%d-%m-%Y")
        e = per.setdefault(f"{dd:%Y-%m}", {}).setdefault(f"{dd:%Y-%m-%d}", {}).setdefault(
            v["doctor"], {"pts": 0, "rev": 0.0, "fm": bool(v.get("fm"))})
        e["pts"] += 1
        e["rev"] = round(e["rev"] + v["runs"], 2)
    for ym, days in per.items():
        led = load_ledger(ym)
        new = dict(led)
        new.update(days)
        if new != led:
            save_ledger(ym, new)


def month_summary(last_date):
    """Month-to-date totals from the ledger, up to the report's last date."""
    import calendar as _c
    ym = f"{last_date:%Y-%m}"
    led = load_ledger(ym)
    mdays = _c.monthrange(last_date.year, last_date.month)[1]
    span = [last_date.replace(day=i) for i in range(1, last_date.day + 1)]
    have = [d_ for d_ in span if f"{d_:%Y-%m-%d}" in led]
    missing = [d_ for d_ in span if f"{d_:%Y-%m-%d}" not in led]
    team_rv = sum(L.TARGETS["fm" if fm else "gp"]["runs"] for _, fm in L.TEAM)
    team_pt = sum(L.TARGETS["fm" if fm else "gp"]["balls"] for _, fm in L.TEAM)
    doc = {}
    for d_ in have:
        for name, e in led[f"{d_:%Y-%m-%d}"].items():
            x = doc.setdefault(name, {"pts": 0, "rev": 0.0, "days": 0, "fm": e.get("fm", False)})
            x["pts"] += e["pts"]; x["rev"] += e["rev"]; x["days"] += 1
    for x in doc.values():
        t = L.TARGETS["fm" if x["fm"] else "gp"]
        x["rv_target"], x["pt_target"] = t["runs"] * x["days"], t["balls"] * x["days"]
    pts = sum(x["pts"] for x in doc.values()); rev = sum(x["rev"] for x in doc.values())
    elapsed = len(span); remaining = mdays - last_date.day
    avg_r = rev / len(have) if have else 0
    avg_p = pts / len(have) if have else 0
    return {"label": f"1–{last_date:%d %b}", "month": f"{last_date:%B}", "elapsed": elapsed, "have": len(have), "missing": missing,
            "pts": pts, "rev": rev, "pt_target": team_pt * elapsed, "rv_target": team_rv * elapsed,
            "fc_rev": rev + avg_r * remaining, "fc_pts": pts + avg_p * remaining,
            "month_rv_target": team_rv * mdays, "month_pt_target": team_pt * mdays, "remaining": remaining,
            "need_rev": (team_rv * mdays - rev) / remaining if remaining else 0,
            "need_pts": (team_pt * mdays - pts) / remaining if remaining else 0,
            "team_rv": team_rv, "team_pt": team_pt, "doc": doc}


try:
    update_ledger(all_visits)
    MONTH = month_summary(datetime.strptime(dates[-1], "%d-%m-%Y")) if dates else None
except Exception:  # noqa: BLE001
    MONTH = None


def month_missing_txt():
    if not MONTH or not MONTH["missing"]:
        return ""
    m = MONTH["missing"]
    shown = ", ".join(f"{d_:%a %d}" for d_ in m[:6]) + (f" +{len(m) - 6} more" if len(m) > 6 else "")
    return f"data for {MONTH['have']} of {MONTH['elapsed']} days · missing: {shown}"


def month_doc_line(name):
    if not MONTH or name not in MONTH["doc"]:
        return ""
    x = MONTH["doc"][name]
    bal = x["rev"] - x["rv_target"]
    return (f"Month {MONTH['label']}: <b>{fmt(x['rev'])}</b> / {fmt(x['rv_target'])} · "
            f"<b style='color:{'#1E7A45' if bal >= 0 else '#B3261E'}'>{'+' if bal >= 0 else '−'}{fmt(abs(bal))}</b>"
            f" · {x['pts']} / {x['pt_target']} patients · {x['days']} days")


def items_text(v):
    return " + ".join(f'{L.item_name(c["code"], c["name"])} ({money(PR(c))})' for c in v["items"])


def PR(c):
    """Price shown for an item (cash items show their normal price; the visit itself counts 80)."""
    return round(c.get("list", c["ins"]), 2)


def money(x):
    if x == -1:
        return "cash pkg"
    x = round(float(x), 2)
    return f"{x:,.0f}" if x == int(x) else f"{x:,.2f}".rstrip("0").rstrip(".")


def chips(v):
    out = []
    for c in v["items"]:
        kind = "lab" if c["type"] in ("LAB", "RADIOLOGY") else "proc"
        out.append(f'<span class="chip-i {kind}">{E(L.item_name(c["code"], c["name"]))} <em>{money(PR(c))}</em></span>')
    return "".join(out)


def agg_names(vs):
    cnt = {}
    for v in vs:
        for c in v["items"]:
            key = (L.item_name(c["code"], c["name"]), PR(c))
            cnt[key] = cnt.get(key, 0) + 1
    return ", ".join(f"{n} ({money(pr)})" + (f" ×{k}" if k > 1 else "")
                     for (n, pr), k in sorted(cnt.items(), key=lambda x: (-x[1], x[0][0])))


def claim_lines(vs):
    """One entry per claim: 'CBC (22.4) + CRP (15.2)'."""
    return [" + ".join(f'{L.item_name(c["code"], c["name"])} ({money(PR(c))})' for c in v["items"]) for v in vs]


CLAIM_SEP = '<b style="color:#1E6A49;font-size:15px;padding:0 7px;">|</b>'


HIDE_PRICES = False   # True while building the doctor email (no prices for doctors)


def _pill(text, bg, fg, bd):
    return (f'<span style="display:inline-block;background:{bg};color:{fg};border:1px solid {bd};border-radius:12px;'
            f'padding:3px 9px;margin:2px 4px 2px 0;font-size:12px;line-height:18px;white-space:nowrap;">{text}</span>')


def four_pills(vs):
    """Each different single item once, with price and how many times."""
    cnt = {}
    for v in vs:
        for c in v["items"]:
            k = (L.item_name(c["code"], c["name"]), PR(c))
            cnt[k] = cnt.get(k, 0) + 1
    if not cnt:
        return "–"
    return "".join(_pill(f'{E(n)}' + ("" if HIDE_PRICES else f' <b>{money(pr)}</b>') + (f' <span style="opacity:.7">×{k}</span>' if k > 1 else ""),
                         "#E8EEFB", "#2546A0", "#C5D3F3")
                   for (n, pr), k in sorted(cnt.items(), key=lambda x: (-x[1], x[0][0])))


def day_chips_html(vs, fm=False, money_=True, email=False):
    """One chip per day for multi-day reports (replaces the long ball strip)."""
    if not MULTI:
        return ""
    t = L.TARGETS["fm" if fm else "gp"]
    per = {}
    for v in vs:
        e = per.setdefault(v["date"], [0, 0.0]); e[0] += 1; e[1] += v["runs"]
    out = []
    for s in dates:
        if s not in per:
            bg, fg, bd, txt = "#F2F5F1", "#9AA79F", "#E1E6E0", "off"
        else:
            pts, rv = per[s]
            ok = (rv >= t["runs"]) if money_ else (pts >= t["balls"])
            bg, fg, bd = ("#E2F3E8", "#17553A", "#A9D8B9") if (ok and money_) else (("#FBE4E1", "#8E1F18", "#F1B8B1") if money_ else ("#E8F0FB", "#22488F", "#C5D3F3"))
            txt = f"{pts} pts · {fmt(rv)}" if money_ else f"{pts} patients"
        lab = _d(s).strftime("%a %d")
        tag = "td" if email else "span"
        style = (f"background:{bg};color:{fg};border:1px solid {bd};border-radius:10px;padding:5px 9px;font-size:12px;"
                 "text-align:center;line-height:1.35;white-space:nowrap;")
        out.append(f'<{tag} style="{style}{"" if email else "display:inline-block;margin:0 6px 6px 0;"}"><b>{lab}</b><br>{txt}</{tag}>')
    if email:
        rows = "".join("<tr>" + "".join(out[i:i + 7]) + "</tr>" for i in range(0, len(out), 7))
        return f'<table role="presentation" cellpadding="0" cellspacing="5" border="0" style="margin-left:-5px;">{rows}</table>'
    return "".join(out)


def six_pills_grouped(vs):
    """Multi-day: same combination of services counted once with ×N (instead of one pill per claim)."""
    if not vs:
        return "–"
    cnt = {}
    for v in vs:
        k = tuple(sorted(L.item_name(c["code"], c["name"]) for c in v["items"]))
        cnt[k] = cnt.get(k, 0) + 1
    out = []
    for k, n in sorted(cnt.items(), key=lambda x: -x[1])[:10]:
        txt = " <b style=\"color:#1E6A49\">+</b> ".join(E(x) for x in k) + (f' <b>×{n}</b>' if n > 1 else "")
        out.append(_pill(txt, "#E3F1E9", "#17553A", "#BFDCCB").replace("white-space:nowrap;", "white-space:normal;"))
    if len(cnt) > 10:
        out.append(_pill(f"+{len(cnt) - 10} more combinations", "#EEF1EF", "#5D6A62", "#E1E6E0"))
    return "".join(out)


def six_pills(vs):
    """One pill per claim, so you can see which services were on the same patient."""
    if MULTI:
        return six_pills_grouped(vs)
    if not vs:
        return "–"
    out = []
    for v in vs:
        parts = " <b style=\"color:#1E6A49\">+</b> ".join(f'{E(L.item_name(c["code"], c["name"]))}' + ("" if HIDE_PRICES else f' <b>{money(PR(c))}</b>') for c in v["items"])
        out.append(_pill(parts, "#E3F1E9", "#17553A", "#BFDCCB").replace("white-space:nowrap;", "white-space:normal;"))
    return "".join(out)


def claims_html(vs):
    return CLAIM_SEP.join(E(s) for s in claim_lines(vs)) or "–"


def status_key(d):
    if d.get("Vacancy"):
        return "VAC"
    if int(d["Balls"]) == 0:
        return "OFF"
    return str(d["Status"]).split()[0]


STATUS_LABEL = {"ON": "ON TRACK", "WATCH": "CLOSE", "CHECK": "BEHIND", "VAC": "HIRING", "OFF": "NO PATIENTS"}


def empty_note(d):
    if d.get("Vacancy"):
        return (f'<div class="empty">No doctor in this place yet (Dr. Mahedi left). Each day it stays empty the clinic misses '
                f'<b>{int(d["Balls target"])} patients</b> and <b>{fmt(d["Runs target (day)"])}</b> revenue.</div>')
    if int(d["Balls"]) == 0:
        return '<div class="empty">No patients in this report.</div>'
    return ""


import calendar as _cal
_last = datetime.strptime(dates[-1], "%d-%m-%Y") if dates else datetime.now()
MONTH_DAYS = _cal.monthrange(_last.year, _last.month)[1]   # clinic open every day
RX_TARGET = 1.0     # pharmacy capture target: every prescription filled at our pharmacy


def rx_for(doctor):
    if not rx:
        return None
    return next((r for r in rx["doctors"] if r["doctor"] == doctor), None)


def copay_box(val, label="Copay collected"):
    if val is None:
        return ""
    return f'<div class="cpbox"><div class="t">{label}</div><div class="v">AED {val:,.0f}</div></div>'


def copay_panel_html():
    return copay_box(CP_PH)


def rx_line_html(doctor):
    r = rx_for(doctor)
    if not r or not r["patients"]:
        return ""
    fill = r["filled"] / r["patients"]
    given = r["given"] / r["presc"] if r["presc"] else 0
    cls = "rxok" if fill >= RX_TARGET else "rxbad"
    if rx.get("mode") == "claims":
        lost = int(r["patients"] - r["filled"])
        return (f'<div class="rxbox"><div class="amt"><b>AED {r["payer"]:,.0f}</b><span>💊 Pharmacy · insurance</span></div>'
                f'<div class="{"ok" if fill >= RX_TARGET else "bad"}"><b>{int(r["filled"])}/{int(r["patients"])} · {fill:.0%}</b><span>Filled here</span></div>'
                f'<div class="{"ok" if not lost else "bad"}"><b>{lost}</b><span>Not filled / pending</span></div></div>'
                f'<div class="made" style="margin-top:4px;line-height:2"><span class="nc b">{r["patients"] + r.get("cash", 0) + r.get("fu", 0) + r.get("nc", 0)} visits</span> = <span class="nc">{r["patients"]} insured</span> '
                f'(<span class="nc g">{int(r["filled"])} filled</span> + <span class="nc r">{lost} not filled</span>) + <span class="nc">{r.get("cash", 0)} cash</span> + <span class="nc">{r.get("fu", 0)} free follow-ups</span>'
                + (f' + <span class="nc">{r["nc"]} {E(rx.get("nc_label", ""))} (not with our pharmacy)</span>' if r.get("nc") else "") + '</div>')
    return (f'<div class="rxline {cls}">💊 Pharmacy: <b>{int(r["filled"])} / {int(r["patients"])} filled ({fill:.0%})</b>'
            f' · meds given {given:.0%} · <b>{int(r["missed"])}</b> missed · {int(r["patients"] - r["filled"])} patients lost</div>')


def hiring_numbers(d):
    days = max(1, int(clinic.get("Days", 1) or 1))
    per_day_pts = int(d["Balls target"]) // days
    per_day_rev = float(d["Runs target (day)"]) / days
    return days, per_day_pts, per_day_rev


def hiring_card_html(d):
    days, pts, rev = hiring_numbers(d)
    period = "Missing today" if days == 1 else f"Missing in these {days} days"
    return (f'<div class="doc hire"><div class="top"><div><div class="name"><span class="hico">+</span>New GP needed</div>'
            f'<div class="role">Replacing Dr. Mahedi · General Practice</div></div><span class="pill p-HIRE">HIRING</span></div>'
            f'<div class="hrow"><div class="hbox"><span>{period}</span><b>{int(d["Balls target"]):,} patients</b><b>{fmt(d["Runs target (day)"])} AED</b></div>'
            f'<div class="hbox big"><span>Missing a month ({MONTH_DAYS} days)</span><b>{pts * MONTH_DAYS:,} patients</b><b>{fmt(rev * MONTH_DAYS)} AED</b></div></div>'
            f'<div class="hnote">The clinic target of 200 patients and 22,192 a day includes this place.</div></div>')


def gap(done, target):
    """(text, good?) e.g. ('22 short', False) or ('+2 over', True)."""
    diff = round(done - target)
    return (f"+{diff:,} over" if diff > 0 else "on target" if diff == 0 else f"{-diff:,} short"), diff >= 0


def gap_box_html(diff_txt, good, label):
    cls = "gg" if good else "gb"
    return f'<div class="stat {cls}"><b>{diff_txt}</b><span>{label}</span></div>'


def ball_html(v):
    if v.get("fu"):
        return f'<i class="ball bF" title="{E("Free follow-up (no bill) · " + v["insurance"] + " · EMR " + str(v.get("emr")))}">F</i>'
    r = v.get("ref")
    if r:
        cls = ("bX" if r["external"] else "bR") + (" warn" if v.get("ref_given") else "")
        given = items_text({"items": v.get("ref_given", [])})
        tip = (f'Referred to {r["to"]}{" (" + r["dept"] + ")" if r["dept"] else ""} · EMR {v.get("emr")} · {v["insurance"]}'
               + (f' · GP gave: {given}' if given else "") + (f' · {r["notes"][:120]}' if r["notes"] else ""))
        return f'<i class="ball {cls}" title="{E(tip)}">R</i>'
    tip = f'{v["insurance"]} · EMR {v.get("emr") or v["inv"]} · {items_text(v) or "consultation only"} · {fmt(v["runs"])} AED'
    return f'<i class="ball b{v["ball"]}" title="{E(tip)}">{v["ball"] if v["ball"] else ""}</i>'


def price_groups(vs):
    g = {}
    for v in vs:
        for c in v["items"]:
            nm = L.item_name(c["code"], c["name"])
            pr = PR(c)
            g.setdefault(nm, {})
            g[nm][pr] = g[nm].get(pr, 0) + 1
    return g


def top_chips(vs, n=8):
    g = {}
    for v in vs:
        for c in v["items"]:
            nm = L.item_name(c["code"], c["name"])
            kind = "lab" if c["type"] in ("LAB", "RADIOLOGY") else "proc"
            e = g.setdefault(nm, {"kind": kind, "prices": set(), "n": 0})
            e["prices"].add(PR(c)); e["n"] += 1
    out = []
    for nm, e in sorted(g.items(), key=lambda x: -x[1]["n"])[:n]:
        pl = " / ".join(money(pr) for pr in sorted(e["prices"], reverse=True))
        out.append(f'<span class="chip-i {e["kind"]}">{E(nm)} <em>{pl}</em>' + (f'<b>×{e["n"]}</b>' if e["n"] > 1 else "") + "</span>")
    more = len(g) - n
    if more > 0:
        out.append(f'<span class="chip-i" style="background:#EEF1EF;color:#5D6A62">+{more} more</span>')
    return "".join(out)


def top_items(vs, n=6):
    g = price_groups(vs)
    out = []
    for nm, prices in sorted(g.items(), key=lambda x: -sum(x[1].values()))[:n]:
        plist = " / ".join(money(pr) for pr in sorted(prices, reverse=True))
        out.append((f"{nm} ({plist})", sum(prices.values())))
    return out


def _d(s):
    return datetime.strptime(s, "%d-%m-%Y")


MULTI = len(dates) > 1
if MULTI:
    _a, _b = _d(dates[0]), _d(dates[-1])
    PERIOD = (f"{_a:%a %d} – {_b:%a %d %b %Y}" if (_a.month, _a.year) == (_b.month, _b.year)
              else f"{_a:%a %d %b} – {_b:%a %d %b %Y}") + f" · {(_b - _a).days + 1} days"
else:
    PERIOD = f"{_d(dates[0]):%a %d %b %Y}" if dates else ""

st.markdown(f"""
<div class="hero"><div><h1>EMC Revenue Scorecard</h1>
<p>{E(PERIOD)} &nbsp;·&nbsp; {len(visits)} patients &nbsp;·&nbsp; {len(docs)} doctors &nbsp;·&nbsp; {E(check)} check</p></div>
<div class="chips"><span class="chip">{len(logdf)} corrections applied</span><span class="chip">{E(report_meta["name"])}</span><span class="chip">Uploaded {E(report_meta["uploaded_at"])}</span></div></div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------- KPIs
pt_txt, pt_ok = gap(clinic["Balls"], clinic["Balls target"])
if rx and rx["totals"]["PATIENTS WITH RX"]:
    _t = rx["totals"]
    _fill = _t["FILLED AT PHARMACY"] / _t["PATIENTS WITH RX"]
    _lost = int(_t["PATIENTS WITH RX"] - _t["FILLED AT PHARMACY"])
    _given = _t["MEDICINES GIVEN"] / _t["MEDICINES PRESCRIBED"] if _t["MEDICINES PRESCRIBED"] else 0
    if rx.get("mode") == "claims":
        rx_kpi = (f'<div class="kpi"><div class="lbl">Pharmacy · EMC prescriptions</div>'
                  f'<div class="amtbox"><div class="big"><small>AED</small> {rx["emc_payer"]:,.0f}</div>'
                  f'<div class="sm">insurance share · {rx["emc_rx"]} Rx</div></div>'
                  + copay_panel_html()
                  + f'<div class="val" style="font-size:26px;margin-top:8px;">{int(_t["FILLED AT PHARMACY"])} <small>/ {int(_t["PATIENTS WITH RX"])} insured filled · {_fill:.0%}</small></div>'
                  f'<div class="sub" style="line-height:2"><span class="nc b">{rx["visits_n"]} visits</span> = <span class="nc">{int(_t["PATIENTS WITH RX"])} insured</span> '
                  f'(<span class="nc g">{int(_t["FILLED AT PHARMACY"])} filled</span> + <span class="nc r">{_lost} not filled / pending</span>)'
                  f' + <span class="nc">{rx["cash_n"]} cash</span> + <span class="nc">{rx["fu_n"]} free follow-ups</span>'
                  + (f' + <span class="nc">{rx["nc_n"]} {E(rx["nc_label"])} (not with our pharmacy)</span>' if rx.get("nc_n") else "") + '</div>'
                  f'<div class="sub">Cash and follow-ups not checked (cash sales are not in the pharmacy report)'
                  + (f' · {len(rx["late"])} Rx for earlier visits' if rx["late"] else "") + (f' · {len(rx["not_emc"])} not EMC' if rx["not_emc"] else "") + '</div>'
                  f'<span class="gapline {"gg" if _fill >= RX_TARGET else "gb"}">{_lost} not filled · target 100%</span></div>')
    else:
      rx_kpi = (f'<div class="kpi"><div class="lbl">Pharmacy capture</div><div class="val">{int(_t["FILLED AT PHARMACY"])} '
              f'<small>/ {int(_t["PATIENTS WITH RX"])} · {_fill:.0%}</small></div>'
              f'<div class="sub"><span class="hl">Sold AED {rx["emc_value"]:,.0f}</span> on {rx["emc_rx"]} EMC Rx · insurance AED {rx["emc_payer"]:,.0f}</div>'
              + (f'<div class="sub">insured EMC patients · {len(rx["late"])} Rx for earlier visits · {len(rx["not_emc"])} not EMC</div>'
                 if rx.get("mode") == "claims" else
                 f'<div class="sub"><span class="hl warn">Meds given {_given:.0%}</span> · missed ≈ AED {_t["MISSED VALUE"]:,.0f}</div>')
              + f'<span class="gapline {"gg" if _fill >= RX_TARGET else "gb"}">{_lost} lost · target 100%</span></div>')
else:
    rx_kpi = ""
rv_txt, rv_ok = gap(clinic["Runs"], clinic["Runs target (day)"])
st.markdown(f"""
<div class="kpis">
 <div class="kpi"><div class="lbl">Patients</div><div class="val">{int(clinic["Balls"])} <small>/ {int(clinic["Balls target"])}</small></div>
  {f'<div class="sub"><span class="hl">{int(clinic["Balls"] - clinic["Follow-ups"])} billed patients</span> + {int(clinic["Follow-ups"])} free follow-ups (no bill) = {int(clinic["Balls"])} visits, same as reception</div>' if clinic.get("Follow-ups") else ""}
  {f'<div class="sub"><b style="color:#B3261E;">{open_txt}</div>' if open_txt else ""}
  <div class="sub">GP <b>{int(clinic["GP visits"])} / {int(clinic["GP target"])}</b> · referrals <b>{int(clinic["Referrals"])} / {int(clinic["Referral allowance"])}</b>  · {int(clinic["Doctors with patients"])} of {int(clinic["Team size"])} doctors seen</div><span class="gapline {'gg' if pt_ok else 'gb'}">{pt_txt}</span></div>
 <div class="kpi"><div class="lbl">Revenue (runs)</div><div class="val">{fmt(clinic["Runs"])} <small>/ {fmt(clinic["Runs target (day)"])}</small></div>
  <div class="sub">insurance share, full-day target</div><span class="gapline {'gg' if rv_ok else 'gb'}">{rv_txt}</span>{copay_box(CP_EMC, "EMC copay collected")}</div>
 <div class="kpi"><div class="lbl">Scoring balls</div><div class="val">{int(clinic["Scoring"])}</div>
  <div class="sub">{int(clinic["4s"])} fours · {int(clinic["6s"])} sixes</div></div>
 {rx_kpi or f'<div class="kpi"><div class="lbl">Runs per ball</div><div class="val">{clinic["Runs"] / max(clinic["Balls"],1):,.0f} <small>AED</small></div><div class="sub">Insurance money per patient</div></div>'}
</div>
""", unsafe_allow_html=True)

def month_days():
    _l = _d(dates[-1])
    return [f"{_l.replace(day=i):%d-%m-%Y}" for i in range(1, _l.day + 1)]


def month_extra():
    """Pharmacy insurance (from the month-to-date pharmacy report) and copay typed in, 1st of the month to this day."""
    md = month_days()
    return {"ph": rx["month_payer"] if rx and rx.get("mode") == "claims" else None,
            "ph_rx": rx["month_rx"] if rx and rx.get("mode") == "claims" else 0,
            "cp_emc": copay_sum(md, "emc"), "cp_ph": copay_sum(md, "pharmacy")}


def month_extra_html():
    x = month_extra()
    cells = []
    if x["ph"] is not None:
        cells.append(f'<div><div class="t">Pharmacy insurance</div><div class="v g">AED {x["ph"]:,.0f}</div><div class="t2">{x["ph_rx"]} EMC Rx</div></div>')
    if x["cp_emc"] is not None:
        cells.append(f'<div><div class="t">EMC copay collected</div><div class="v">AED {x["cp_emc"]:,.0f}</div></div>')
    if x["cp_ph"] is not None:
        cells.append(f'<div><div class="t">Pharmacy copay collected</div><div class="v">AED {x["cp_ph"]:,.0f}</div></div>')
    return f'<div class="mx">{"".join(cells)}</div>' if cells else ""


if MONTH and not MULTI:
    _M = MONTH
    _mr, _mo = gap(_M["rev"], _M["rv_target"])
    _pr, _po = gap(_M["pts"], _M["pt_target"])
    _fr, _fo = gap(_M["fc_rev"], _M["month_rv_target"])
    _miss = month_missing_txt()
    st.markdown(f"""
<div class="mbox">
 <div class="kpi month"><div class="lbl">Month so far · {_M["label"]}</div>
  <div class="mrow"><div><div class="val">{fmt(_M["rev"])} <small>/ {fmt(_M["rv_target"])} revenue</small></div><span class="gapline {"gg" if _mo else "gb"}">{_mr}</span></div>
  <div><div class="val">{int(_M["pts"]):,} <small>/ {int(_M["pt_target"]):,} patients</small></div><span class="gapline {"gg" if _po else "gb"}">{_pr}</span></div></div>
  {month_extra_html()}
  {f'<div class="sub warnmiss">⚠ {_miss}</div>' if _miss else ""}</div>
 <div class="kpi month"><div class="lbl">Forecast · {_M["month"]}</div>
  <div class="val">{fmt(_M["fc_rev"])} <small>/ {fmt(_M["month_rv_target"])}</small></div>
  <div class="sub">needed <b>{fmt(max(_M["need_rev"], 0))} a day</b> for the last {_M["remaining"]} days (normal {fmt(_M["team_rv"])})</div>
  <span class="gapline {"gg" if _fo else "gb"}">{_fr}</span></div>
</div>""", unsafe_allow_html=True)

def ledger_visits(last_date):
    """Rebuild simple day/doctor rows from the month ledger so a one-day upload still fills the Month to date tab."""
    led = load_ledger(f"{last_date:%Y-%m}")
    out = []
    for day, per in led.items():
        dd = datetime.strptime(day, "%Y-%m-%d")
        if dd > last_date:
            continue
        for name, e in per.items():
            n = int(e.get("pts", 0))
            for _ in range(n):
                out.append({"date": f"{dd:%d-%m-%Y}", "doctor": name, "fm": e.get("fm", False), "runs": e.get("rev", 0.0) / n})
    return out


if len(all_dates) > 1:
    mtd = L.month_to_date(all_visits)
else:
    try:
        _lv = ledger_visits(datetime.strptime(dates[-1], "%d-%m-%Y")) if dates else []
        mtd = L.month_to_date(_lv) if len({x["date"] for x in _lv}) > 1 else None
    except Exception:  # noqa: BLE001
        mtd = None
tab1, tab_mtd, tab2, tab3, tab_rx, tab4, tab5, tab_cash = st.tabs(["Scorecard", "Month to date", "By insurance", "Labs and procedures",
                                                                   "Pharmacy", "Corrections", "Email", "Cash patients"])

# ---------------------------------------------------------------- scorecard
with tab1:
    st.markdown("""<div class="legend"><span><i class="ball b0"></i>Dot · consultation only</span>
    <span><i class="ball b4">4</i>One lab or procedure</span><span><i class="ball b6">6</i>Two or more</span>
    <span><i class="ball bR">R</i>Referred to Family Medicine</span><span><i class="ball bX">R</i>Referred outside</span>
    <span><i class="ball bR warn">R</i>Referred but GP gave a lab or procedure</span>
    <span><i class="ball bF">F</i>Dot · free follow-up (no bill)</span></div>""",
                unsafe_allow_html=True)
    ranked = docs.sort_values(["% of day", "Scoring"], ascending=False)
    ranked = pd.concat([ranked[~ranked["Vacancy"].astype(bool)], ranked[ranked["Vacancy"].astype(bool)]]).reset_index(drop=True)
    board = ""
    for i, d in ranked[ranked["Balls"] > 0].head(3).iterrows():
        board += (f'<div class="b"><span class="rank r{i+1}">{i+1}</span><div><div class="nm">{E(str(d["Doctor"]).replace(" (FM)", ""))}</div>'
                  f'<div class="sm">{fmt(d["Runs"])} runs · {d["% of day"]}% of target · {d["Scoring"]} scoring</div></div></div>')
    st.markdown(f'<div class="board">{board}</div>', unsafe_allow_html=True)
    cards = ""
    absent = []
    for rank, d in ranked.iterrows():
        if d.get("Vacancy"):
            cards += hiring_card_html(d)
            continue
        key = str(d["Doctor"]).replace(" (FM)", "")
        if not d["Balls"]:
            absent.append(key)
            continue
        vs = doc_visits.get(key, [])
        strip = day_chips_html(vs, "(FM)" in str(d["Doctor"])) if MULTI else "".join(ball_html(v) for v in vs)
        _pend = PENDING.get(key, [])
        strip += "".join(pending_ball_html(r_) for r_ in _pend)
        _pc = pending_counts(key)
        pend_line = (f'<div class="pline">⏳ <b>{len(_pend)} pending</b> (registered, not billed yet · no revenue until closed): '
                     + " ".join(f'<span class="pchip">{E(k_)} {n_}</span>' for k_, n_ in _pc)
                     + f'<br>Registered {int(d["Balls"]) + len(_pend)} = {int(d["Balls"])} billed + {len(_pend)} pending</div>') if _pend else ""
        rv = [v for v in vs if v.get("ref")]
        if rv:
            dest = {}
            for v in rv:
                nm = "Family Medicine" if not v["ref"]["external"] else (v["ref"]["to"].title() + (f' ({v["ref"]["dept"]})' if v["ref"]["dept"] else ""))
                dest[nm] = dest.get(nm, 0) + 1
            ref_line = "Referrals: " + " · ".join(f"<b>{k}</b> to {E(n)}" for n, k in dest.items())
            nwarn = sum(1 for v in rv if v["ref_given"])
            if nwarn:
                ref_line += f' · <span style="color:#B3261E"><b>{nwarn}</b> given a lab or procedure</span>'
        else:
            ref_line = ""
        made = top_chips(vs) or '<span style="color:var(--muted)">No labs or procedures yet</span>'
        sc_need = int(d["Scoring needed"]) or 1
        sc_ratio = min(d["Scoring"] / sc_need, 1)
        st_cls = status_key(d)
        need = int(d["Scoring still needed"]) if d["Scoring still needed"] not in ("", None) else 0
        ratio = d["Runs"] / max(d["Runs needed"], 1)
        need_txt = (f"Needs <b>{need} more scoring balls</b> by {E(check)}" if need
                    else f"Scoring on pace for {E(check)}")
        cards += f"""
        <div class="doc st-{st_cls}">
          <div class="top"><div><div class="name">{f'<span class="rank r{rank+1}">{rank+1}</span>' if d["Balls"] else '<span class="rank">–</span>'}{E(key)}</div>
            <div class="role">{"Family Medicine" if "(FM)" in str(d["Doctor"]) else "General Practice"}{" · new GP needed" if d.get("Vacancy") else ""} · target {fmt(d["Runs target (day)"])}{f" for {int(d['Days worked'])} days worked" if MULTI else ""}</div></div>
            <span class="pill p-{st_cls}" title="ON TRACK = runs and scoring at pace · CLOSE = runs at 80% of pace or more · BEHIND = under 80%">{STATUS_LABEL.get(st_cls, E(str(d["Status"])))}</span></div>
          <div class="score"><span class="runs">{fmt(d["Runs"])}</span><span class="of">runs of {fmt(d["Runs needed"])} needed by {E(check)} · {d["% of day"]}% of {"target" if MULTI else "day target"}</span></div>
          <div class="bar"><i style="width:{min(ratio,1)*100:.0f}%"></i></div>
          <div class="stats{" s7" if regs else ""}">
            <div class="stat"><b>{d["Balls"]}<small>/{int(d["Balls target"])}</small></b><span>Balls</span></div>
            <div class="stat"><b>{d["Dots"]}</b><span>Dots</span></div>
            <div class="stat r"><b>{d["Referrals"]}</b><span>Referral</span></div>
            <div class="stat f"><b>{d["4s"]}</b><span>4s</span></div>
            <div class="stat s"><b>{d["6s"]}</b><span>6s</span></div>
            <div class="stat"><b>{d["Scoring"]}</b><span>Scoring</span></div>
            {f'<div class="stat{" pend" if _pend else ""}"><b>{len(_pend)}</b><span>Pending</span></div>' if regs else ""}
          </div>
          <div class="gaps">
            {gap_box_html(*gap(d["Balls"], d["Balls target"]), f'Patients vs {int(d["Balls target"])}' + (f'<span class="pgap">{len(_pend)} pending</span>' if _pend else ""))}
            {gap_box_html(*gap(d["Runs"], d["Runs target (day)"]), f'Revenue vs {fmt(d["Runs target (day)"])}')}
          </div>
          {empty_note(d) or f'<div class="strip">{strip}</div><div class="made chips-row">{made}</div>'}
          {pend_line}
          {f'<div class="made">{ref_line}</div>' if ref_line else ""}
          {f'<div class="made">Free follow-ups: <b>{int(d["Follow-ups"])}</b> (no bill, counted in dots)</div>' if d.get("Follow-ups") else ""}
          {f'<div class="monthline">{month_doc_line(key)}</div>' if (MONTH and not MULTI and month_doc_line(key)) else ""}
          {rx_line_html(key)}
          {f'<div class="need">{fmt(d["Runs"] / max(d["Balls"],1))} AED per ball</div>' if d["Balls"] else ""}
        </div>"""
    cards = "".join(ln.strip() for ln in cards.splitlines())   # no blank/indented lines, or Markdown shows raw HTML
    st.markdown(f'<div class="docs">{cards}</div>', unsafe_allow_html=True)
    if absent:
        st.markdown(f'<div class="empty" style="margin-top:10px">Not working {"in this period" if MULTI else "today"}: '
                    + " · ".join(f"<b>{E(a)}</b>" + (f' <span class="pgap">{len(PENDING[a])} pending</span>' if PENDING.get(a) else "") for a in absent)
                    + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="note" style="margin-top:8px">Hover a ball to see the insurance, EMR number, items and runs.</div>',
                unsafe_allow_html=True)

    warn = [v for v in visits if v.get("ref") and v.get("ref_given")]
    if refs:
        st.markdown(f'<div class="note" style="margin-top:6px">{len(refs)} referrals in the referral reports · '
                    f'{ref_matched} matched to a patient in this report (by EMR number and date).</div>', unsafe_allow_html=True)
    if warn:
        st.markdown(f'<div class="sec" style="color:#B3261E">Referred patients given a lab or procedure ({len(warn)})</div>'
                    '<div class="note">Tell the GP: when the patient is referred, leave the tests and treatment to the specialist.</div>',
                    unsafe_allow_html=True)
        rows = ""
        for v in sorted(warn, key=lambda x: x["doctor"]):
            r = v["ref"]
            rows += (f'<div class="sr"><span class="bb {"bX" if r["external"] else "bR"}">R</span>'
                     f'<div class="sr-id"><b>EMR {E(v.get("emr") or "–")}</b><span>{E(v["doctor"])} · {E(v["insurance"])}</span></div>'
                     f'<div class="sr-items"><span class="chip-i ref">to {E(r["to"].title())}</span>{chips({"items": v["ref_given"]})}</div>'
                     f'<div class="sr-runs">{fmt(v["runs"])}<span>runs</span></div></div>')
        st.markdown(f'<div class="sl">{rows}</div>', unsafe_allow_html=True)

    st.markdown('<div class="sec">What made the 4s and 6s</div>', unsafe_allow_html=True)
    for key in sorted(doc_visits):
        scored = [v for v in doc_visits[key] if v["ball"]]
        if not scored:
            continue
        n4 = sum(1 for v in scored if v["ball"] == 4)
        n6 = len(scored) - n4
        with st.expander(f"{key}  ·  {n4} fours · {n6} sixes"):
            rows = ""
            for v in sorted(scored, key=lambda x: (-x["ball"], -x["runs"])):
                rows += (f'<div class="sr"><span class="bb b{v["ball"]}">{v["ball"]}</span>'
                         f'<div class="sr-id"><b>EMR {E(v.get("emr") or "–")}</b><span>{E(v["insurance"])}</span></div>'
                         f'<div class="sr-items">{chips(v)}</div>'
                         f'<div class="sr-runs">{fmt(v["runs"])}<span>runs</span></div></div>')
            st.markdown(f'<div class="sl">{rows}</div>', unsafe_allow_html=True)

    st.markdown('<div class="sec">Summary</div>', unsafe_allow_html=True)
    st.markdown(table(ddf, ["Doctor", "Balls", "Referrals", "Dots", "4s", "6s", "Scoring", "Runs", "Runs needed",
                            "% of day", "Status"], money=("Runs", "Runs needed"), total_key="Clinic"),
                unsafe_allow_html=True)
    st.markdown('<div class="note">Runs = insurance money after copay on corrected prices; cash visits at other-insurer prices. '
                f'Daily target: GP {L.TARGETS["gp"]["balls"]} balls, {L.TARGETS["gp"]["scoring"]} scoring, {fmt(L.TARGETS["gp"]["runs"])} runs · Family Medicine {L.TARGETS["fm"]["balls"]} balls, '
                f'{fmt(L.TARGETS["fm"]["runs"])} runs.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- by insurance
with tab2:
    for doc in sorted(doc_visits):
        vs = doc_visits[doc]
        by = {}
        for v in vs:
            by.setdefault(v["insurance"], []).append(v)
        rows = ""
        for ins, ivs in sorted(by.items(), key=lambda x: -len(x[1])):
            f4 = [v for v in ivs if v["ball"] == 4]
            f6 = [v for v in ivs if v["ball"] == 6]
            runs = sum(v["runs"] for v in ivs)
            rows += (f'<tr><td>{E(ins)}</td><td>{len(ivs)}</td><td>{sum(1 for v in ivs if v["ball"] == 0 and not v.get("ref"))}</td>'
                     f'<td class="cr">{sum(1 for v in ivs if v.get("ref")) or "–"}</td>'
                     f'<td class="c4">{len(f4)}</td><td class="nm">{four_pills(f4)}</td>'
                     f'<td class="c6">{len(f6)}</td><td class="nm">{six_pills(f6)}</td>'
                     f'<td>{fmt(runs)}</td><td>{fmt(runs / len(ivs))}</td></tr>')
        f4 = [v for v in vs if v["ball"] == 4]
        f6 = [v for v in vs if v["ball"] == 6]
        runs = sum(v["runs"] for v in vs)
        rows += (f'<tr class="tot"><td>Total</td><td>{len(vs)}</td><td>{sum(1 for v in vs if v["ball"] == 0 and not v.get("ref"))}</td>'
                 f'<td class="cr">{sum(1 for v in vs if v.get("ref"))}</td>'
                 f'<td class="c4">{len(f4)}</td><td class="nm"></td><td class="c6">{len(f6)}</td><td class="nm"></td>'
                 f'<td>{fmt(runs)}</td><td>{fmt(runs / max(len(vs), 1))}</td></tr>')
        st.markdown(f'<div class="sec">{E(doc)}</div>', unsafe_allow_html=True)
        st.markdown('<table class="tbl ins"><thead><tr><th>Insurance</th><th>Balls</th><th>Dots</th>'
                    '<th>Referral</th><th>4s</th><th class="nm">What the 4s were</th><th>6s</th><th class="nm">What the 6s were</th>'
                    f'<th>Runs</th><th>Runs per ball</th></tr></thead><tbody>{rows}</tbody></table>',
                    unsafe_allow_html=True)

# ---------------------------------------------------------------- labs and procedures
with tab3:
    st.markdown('<div class="note">Blood collection (36415) is part of the lab and is not counted as a ball. '
                'Price = insurance share per item (copay out). The same item paid at a different price '
                '(e.g. Almadallah tariff) shows on its own line. Cash patients count their actual price (consultation 36, labs at 0 at the Daman price, medicines at the non-Daman price).</div>', unsafe_allow_html=True)
    any_items = False
    for doc in sorted(doc_visits):
        rowsd = {}
        for v in doc_visits[doc]:
            for c in v["items"]:
                key = (L.item_name(c["code"], c["name"]), "Lab" if c["type"] in ("LAB", "RADIOLOGY") else "Procedure",
                       c["code"], PR(c))
                r = rowsd.setdefault(key, {"n": 0, "ins": set(), "runs": 0.0})
                r["n"] += 1
                r["runs"] += c["ins"]
                r["ins"].add(v["insurance"])
        if not rowsd:
            continue
        any_items = True
        body = ""
        tot_n = tot_r = 0
        for (nm, typ, code, pr), r in sorted(rowsd.items(), key=lambda x: (x[0][1], -x[1]["n"], x[0][0])):
            tot_n += r["n"]
            tot_r += r["runs"]
            body += (f'<tr><td>{E(nm)}</td><td>{typ}</td><td>{E(code)}</td><td class="nm">{E(", ".join(sorted(r["ins"])))}</td>'
                     f'<td><b>{money(pr)}</b></td><td>{r["n"]}</td><td>{fmt(r["runs"])}</td></tr>')
        body += f'<tr class="tot"><td>Total</td><td></td><td></td><td class="nm"></td><td></td><td>{tot_n}</td><td>{fmt(tot_r)}</td></tr>'
        st.markdown(f'<div class="sec">{E(doc)}</div>', unsafe_allow_html=True)
        st.markdown('<table class="tbl"><thead><tr><th>Item</th><th>Type</th><th>Code</th><th class="nm">Insurance</th>'
                    f'<th>Price</th><th>Count</th><th>Runs</th></tr></thead><tbody>{body}</tbody></table>',
                    unsafe_allow_html=True)
    if not any_items:
        st.markdown('<div class="empty"><b>No labs or procedures</b>Every patient in this report had a consultation only.</div>',
                    unsafe_allow_html=True)

# ---------------------------------------------------------------- month to date
with tab_mtd:
    if not mtd:
        st.markdown('<div class="empty"><b>Month to date</b> Upload a ProcedureDetails report from the 1st of the month to today '
                    'or upload daily reports for at least two days of this month. This tab then shows every day, the running balance and the forecast.</div>',
                    unsafe_allow_html=True)
    else:
        C = mtd["clinic"]
        dts = mtd["days"]
        rem = mtd["remaining"]
        mname = f'{mtd["last"]:%B %Y}'

        def g(done, tgt):
            t, ok = gap(done, tgt)
            return f'<span class="gapline {"gg" if ok else "gb"}">{t}</span>'
        st.markdown(f"""
<div class="kpis">
 <div class="kpi"><div class="lbl">Patients · 1–{mtd["last"]:%d %b}</div><div class="val">{int(C["pts"]):,} <small>/ {int(C["pt_target"]):,}</small></div>
  <div class="sub">{mtd["elapsed"]} days × {C["team_pt"]} a day</div>{g(C["pts"], C["pt_target"])}</div>
 <div class="kpi"><div class="lbl">Revenue · 1–{mtd["last"]:%d %b}</div><div class="val">{fmt(C["rev"])} <small>/ {fmt(C["rv_target"])}</small></div>
  <div class="sub">{mtd["elapsed"]} days × {fmt(C["team_rv"])} a day</div>{g(C["rev"], C["rv_target"])}</div>
 <div class="kpi"><div class="lbl">Forecast · {mname}</div><div class="val">{fmt(C["fc_rev"])} <small>/ {fmt(C["month_rv_target"])}</small></div>
  <div class="sub">patients ≈ {int(C["fc_pts"]):,} / {int(C["month_pt_target"]):,} at today's pace</div>{g(C["fc_rev"], C["month_rv_target"])}</div>
 <div class="kpi"><div class="lbl">To reach the month target</div><div class="val">{fmt(max(C["need_rev"],0))} <small>/ day</small></div>
  <div class="sub">for the last {rem} days (normal {fmt(C["team_rv"])}) · {max(int(round(C["need_pts"])),0)} patients / day</div>
  {f'<span class="gapline gb">New GP needed: {fmt(C["vacancy_rev"])} AED · {int(C["vacancy_pts"])} patients missed ({C["vacancy_days"]} days)</span>' if C["vacancy_rev"] else ""}</div>
</div>""", unsafe_allow_html=True)

        # cumulative chart
        import itertools
        cum_a = list(itertools.accumulate(C["daily_rev"][d] for d in dts))
        chart = pd.DataFrame({"Actual (cumulative)": cum_a,
                              "Target (cumulative)": [C["team_rv"] * (i + 1) for i in range(len(dts))]},
                             index=[d.strftime("%d %b") for d in dts])
        st.markdown('<div class="sec">Running revenue vs target</div>', unsafe_allow_html=True)
        st.line_chart(chart, height=240, color=["#1E6A49", "#C3CCC5"])

        # rankings
        def rk_cell(title, pair, money_=False):
            if not pair:
                return f'<div class="c"><div class="h">{title}</div><div class="t">–</div></div>'
            (tn, tv, tp), (ln, lv, lp) = pair
            f_ = (lambda x: fmt(x)) if money_ else (lambda x: f"{int(x):,}")
            return (f'<div class="c"><div class="h">{title}</div>'
                    f'<div class="t">🏆 <b>{E(tn)}</b> · {f_(tv)} ({tp:.0%})</div>'
                    f'<div class="t">🔻 <b>{E(ln)}</b> · {f_(lv)} ({lp:.0%})</div></div>')

        def day_cell(title, pair, money_=False):
            if not pair:
                return f'<div class="c"><div class="h">{title}</div><div class="t">–</div></div>'
            b, w = pair
            src = C["daily_rev"] if money_ else C["daily_pts"]
            f_ = (lambda x: fmt(x)) if money_ else (lambda x: f"{int(x):,}")
            return (f'<div class="c"><div class="h">{title}</div>'
                    f'<div class="t">🏆 Best <b>{b:%a %d %b}</b> · {f_(src[b])}</div>'
                    f'<div class="t">🔻 Worst <b>{w:%a %d %b}</b> · {f_(src[w])}</div></div>')
        R, B = mtd["rank"], mtd["best_day"]
        st.markdown('<div class="sec">Top and lowest doctors (by % of target, days worked only)</div><div class="rk">'
                    + rk_cell("Month · patients", R["month"]["pts"]) + rk_cell("Month · revenue", R["month"]["rev"], True)
                    + rk_cell("This week · patients", R["week"]["pts"]) + rk_cell("This week · revenue", R["week"]["rev"], True)
                    + '</div><div class="sec">Whole clinic · best and worst day</div><div class="rk">'
                    + day_cell("Month · patients", B["month"]["pts"]) + day_cell("Month · revenue", B["month"]["rev"], True)
                    + day_cell("This week · patients", B["week"]["pts"]) + day_cell("This week · revenue", B["week"]["rev"], True)
                    + '</div>', unsafe_allow_html=True)

        def mtd_table(kind):
            money_ = kind == "rev"
            f_ = (lambda x: fmt(x)) if money_ else (lambda x: f"{int(round(x)):,}")
            head = "<tr><th>Doctor</th>"
            for w in mtd["weeks"]:
                for d in w["days"]:
                    head += f"<th>{d:%a}<br>{d:%d}</th>"
                head += f'<th class="wk">{E(w["label"].split(" (")[0])}</th>'
            head += ("<th>Days</th><th>Total</th><th>Target</th><th>Balance</th>"
                     f"<th>Forecast {mtd['last']:%b}</th><th>Month target</th><th>Needed / day</th><th>Trend</th></tr>")
            body = ""
            for r in mtd["rows"]:
                daily = r["daily_rev" if money_ else "daily_pts"]
                tgt_day = r["daily_rv_target" if money_ else "daily_pt_target"]
                tr = f'<tr><td>{E(r["doctor"])}</td>'
                for w in mtd["weeks"]:
                    wsum = 0
                    for d in w["days"]:
                        if d in daily:
                            val = daily[d]; wsum += val
                            tr += f'<td class="{"ok" if val >= tgt_day else "bad"}">{f_(val)}</td>'
                        else:
                            tr += '<td class="off">–</td>'
                    tr += f'<td class="wk">{f_(wsum)}</td>'
                tot = r["rev" if money_ else "pts"]; tg = r["rv_target" if money_ else "pt_target"]
                bal = tot - tg
                need = r["need_rev" if money_ else "need_pts"]
                tr += (f'<td>{r["days_worked"]}</td><td class="big">{f_(tot)}</td><td>{f_(tg)}</td>'
                       f'<td class="{"pos" if bal >= 0 else "neg"}">{"+" if bal >= 0 else ""}{f_(bal)}</td>'
                       f'<td class="big">{f_(r["fc_rev" if money_ else "fc_pts"])}</td><td>{f_(r["month_rv_target" if money_ else "month_pt_target"])}</td>'
                       f'<td class="{"neg" if need > tgt_day else ""}">{f_(max(need, 0)) if rem else "–"}</td>'
                       f'<td>{r["trend"]}</td></tr>')
                body += tr
            daily = C["daily_rev" if money_ else "daily_pts"]
            tgt_day = C["team_rv" if money_ else "team_pt"]
            tr = '<tr class="tot"><td>Clinic</td>'
            for w in mtd["weeks"]:
                wsum = 0
                for d in w["days"]:
                    val = daily[d]; wsum += val
                    tr += f'<td class="{"ok" if val >= tgt_day else "bad"}">{f_(val)}</td>'
                tr += f'<td class="wk">{f_(wsum)}</td>'
            tot = C["rev" if money_ else "pts"]; tg = C["rv_target" if money_ else "pt_target"]; bal = tot - tg
            need = C["need_rev" if money_ else "need_pts"]
            tr += (f'<td>{mtd["elapsed"]}</td><td>{f_(tot)}</td><td>{f_(tg)}</td>'
                   f'<td class="{"pos" if bal >= 0 else "neg"}">{"+" if bal >= 0 else ""}{f_(bal)}</td>'
                   f'<td>{f_(C["fc_rev" if money_ else "fc_pts"])}</td><td>{f_(C["month_rv_target" if money_ else "month_pt_target"])}</td>'
                   f'<td>{f_(max(need, 0)) if rem else "–"}</td><td></td></tr>')
            return f'<div class="mtdwrap"><table class="mtd"><thead>{head}</thead><tbody>{body}{tr}</tbody></table></div>'

        st.markdown('<div class="sec">Revenue by day (insurance share)</div>' + mtd_table("rev"), unsafe_allow_html=True)
        st.markdown('<div class="sec">Patients by day</div>' + mtd_table("pts"), unsafe_allow_html=True)
        st.markdown(f'<div class="note">Green day = target met ({fmt(L.TARGETS["gp"]["runs"])} / {L.TARGETS["gp"]["balls"]} for GP, {fmt(L.TARGETS["fm"]["runs"])} / {L.TARGETS["fm"]["balls"]} for FM, {fmt(C["team_rv"])} / {int(C["team_pt"])} for the clinic) · red = short · '
                    '– = not working that day. A doctor\'s target counts only the days they worked. Forecast = average per day so far × days in the month. '
                    'Trend compares the last 7 days with the 7 days before.' + (' The clinic target includes the new GP place.' if L.VACANCY in {n for n, _ in L.TEAM} else '') + '</div>',
                    unsafe_allow_html=True)


# ---------------------------------------------------------------- pharmacy
with tab_rx:
    if rx_note:
        st.info(rx_note)
    if not rx:
        st.markdown('<div class="empty"><b>No pharmacy report</b> Upload the Excellent Pharmacy claims report (file 5) with the Registration List '
                    'to see how many EMC patients filled at our pharmacy, by doctor.</div>', unsafe_allow_html=True)
    elif rx.get("mode") == "claims":
        st.markdown(f'<div class="note">{E(rx["date"])} · Excellent Pharmacy claims matched to EMC visits by VisitID (Registration List), card no as backup · '
                    'EMC doctors only · insured patients (cash pharmacy sales are not in this report) · target 100%.</div>', unsafe_allow_html=True)

        def rxc_rows(rows, label):
            body = ""
            tot = {"patients": 0, "filled": 0, "rx": 0, "given": 0, "payer": 0.0, "pat": 0.0}
            for r in sorted(rows, key=lambda r: r["filled"] / r["patients"] if r["patients"] else 0):
                for k_ in tot:
                    tot[k_] += r[k_]
                fill = r["filled"] / r["patients"] if r["patients"] else 0
                col = "#1E7A45" if fill >= RX_TARGET else "#B3261E"
                body += (f'<tr><td>{E(r.get("doctor") or r["name"])}</td><td>{int(r["patients"])}</td><td>{int(r["filled"])}</td>'
                         f'<td><b style="color:{col}">{fill:.0%}</b></td><td>{int(r["patients"] - r["filled"])}</td><td>{int(r["rx"])}</td>'
                         f'<td>{int(r["given"])}</td><td><b>{r["payer"]:,.2f}</b></td></tr>')
            f_ = tot["filled"] / tot["patients"] if tot["patients"] else 0
            body += (f'<tr style="font-weight:700;background:var(--soft)"><td>Total</td><td>{tot["patients"]}</td><td>{tot["filled"]}</td><td>{f_:.0%}</td>'
                     f'<td>{tot["patients"] - tot["filled"]}</td><td>{tot["rx"]}</td><td>{int(tot["given"])}</td><td>{tot["payer"]:,.2f}</td></tr>')
            return (f'<table class="tbl"><thead><tr><th>{label}</th><th>Insured patients</th><th>Filled here</th><th>Fill %</th><th>Not filled</th>'
                    f'<th>Rx</th><th>Medicines</th><th>Insurance AED</th></tr></thead><tbody>{body}</tbody></table>')
        st.markdown('<div class="sec">By doctor</div>' + rxc_rows(rx["doctors"], "Doctor"), unsafe_allow_html=True)
        st.markdown('<div class="sec">By insurer</div>' + rxc_rows(rx["insurers"], "Insurer"), unsafe_allow_html=True)
        if rx["lost"]:
            st.markdown(f'<div class="sec">Not filled / pending – insured patients with no pharmacy claim ({len(rx["lost"])})</div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(rx["lost"]).rename(columns={"doctor": "Doctor", "insurance": "Insurance", "emr": "EMR", "date": "Date",
                                                                 "patient": "Patient", "mobile": "Mobile", "company": "Company"})
                         [["Doctor", "Patient", "Mobile", "Company", "Insurance", "EMR", "Date"]]
                         .sort_values(["Doctor", "Insurance"]), hide_index=True, width="stretch")
        if rx["late"]:
            _lt = pd.DataFrame(rx["late"])
            _g = _lt.groupby("visit_date").agg(Rx=("rx", "count"), Insurance=("payer", "sum")).reset_index().rename(columns={"visit_date": "Visit date"})
            st.markdown(f'<div class="sec">Filled now for earlier EMC visits ({len(rx["late"])} Rx · insurance AED {_lt["payer"].sum():,.2f})</div>'
                        '<div class="note">Counted in pharmacy sales, not in today\'s capture.</div>', unsafe_allow_html=True)
            st.dataframe(_g.round(2), hide_index=True, width="stretch")
        if rx["unmatched"]:
            st.markdown(f'<div class="sec">EMC doctor but no matching visit ({len(rx["unmatched"])})</div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(rx["unmatched"])[["rx", "patient", "doctor_raw", "insurance", "visit_id", "payer"]]
                         .rename(columns={"rx": "Rx", "patient": "Patient", "doctor_raw": "Doctor", "insurance": "Insurance", "visit_id": "VisitID",
                                          "payer": "Insurance AED"}), hide_index=True, width="stretch")
        if rx["not_emc"]:
            _ne = pd.DataFrame(rx["not_emc"])
            _g = _ne.groupby("doctor_raw").agg(Rx=("rx", "count"), Insurance=("payer", "sum")).reset_index().rename(columns={"doctor_raw": "Doctor"})
            st.markdown(f'<div class="sec">Not EMC doctors – not counted ({len(rx["not_emc"])} Rx)</div>', unsafe_allow_html=True)
            st.dataframe(_g.round(2), hide_index=True, width="stretch")
    else:
        st.markdown(f'<div class="note">{E(rx["date"])} · EMC Cortex prescriptions vs Excellent Pharmacy dispensing · '
                    'target: every prescription filled at our pharmacy (100%).</div>', unsafe_allow_html=True)

        def rx_rows(rows, label):
            body = ""
            for r in sorted(rows, key=lambda r: r["filled"] / r["patients"] if r["patients"] else 0):
                fill = r["filled"] / r["patients"] if r["patients"] else 0
                given = r["given"] / r["presc"] if r["presc"] else 0
                col = "#1E7A45" if fill >= RX_TARGET else "#B3261E"
                body += (f'<tr><td>{E(r.get("doctor") or r["name"])}</td><td>{int(r["patients"])}</td><td>{int(r["filled"])}</td>'
                         f'<td><b style="color:{col}">{fill:.0%}</b></td><td>{int(r["patients"] - r["filled"])}</td>'
                         f'<td>{int(r["presc"])}</td><td>{int(r["given"])}</td><td>{given:.0%}</td><td><b>{int(r["missed"])}</b></td></tr>')
            return (f'<table class="tbl"><thead><tr><th>{label}</th><th>Patients with Rx</th><th>Filled</th><th>Fill %</th>'
                    f'<th>Lost</th><th>Meds prescribed</th><th>Meds given</th><th>Given %</th><th>Missed lines</th></tr></thead><tbody>{body}</tbody></table>')
        st.markdown('<div class="sec">By doctor</div>' + rx_rows(rx["doctors"], "Doctor"), unsafe_allow_html=True)
        st.markdown('<div class="sec">By insurer</div>' + rx_rows(rx["insurers"], "Insurer"), unsafe_allow_html=True)
        never = [m for m in rx["top_presc"] if m["times"] and not m["given"]]
        if never:
            st.markdown('<div class="sec">Never given today – check stock</div>'
                        + "".join(_pill(f'{E(m["name"])} <b>{int(m["times"])}×</b> <span style="opacity:.7">{E(m["use"])}</span>',
                                        "#FBE4E1", "#8E1F18", "#F1B8B1") for m in never), unsafe_allow_html=True)
        st.markdown('<div class="sec">Most missed medicines</div>'
                    + "".join(_pill(f'{E(m["name"])} <b>{int(m["times"])}×</b>', "#FBF0D9", "#7A4E00", "#EBCF96") for m in rx["top_missed"]),
                    unsafe_allow_html=True)

# ---------------------------------------------------------------- corrections
with tab4:
    st.markdown('<div class="note">Daman level 3 (99213 = 95, 99203 = 142) · other insurers level 2 (99212 = 56, 99202 = 98) · '
                'one consultation line per visit · Daman labs at 0 from the Daman list (20% copay) · non-Daman labs at 0 at the deck price · '
                'medicine at the claim price · free follow-ups as billed · cash at other-insurer prices.</div>', unsafe_allow_html=True)
    if len(logdf):
        summary = logdf["Correction"].value_counts().rename_axis("Correction").reset_index(name="Lines")
        st.markdown(table(summary, ["Correction", "Lines"], four="", six=""), unsafe_allow_html=True)
        st.dataframe(logdf.astype(str), hide_index=True, width="stretch")
    else:
        st.success("Nothing to correct in this report.")

# ---------------------------------------------------------------- colourful Excel (no corrections sheet)
def scope(only=None):
    """(ranked, doc_visits, visits) for everyone, or for one doctor only."""
    if not only:
        return ranked, doc_visits, visits
    rk = ranked[ranked["Doctor"].astype(str).str.replace(" (FM)", "", regex=False) == only].reset_index(drop=True)
    return rk, {only: doc_visits.get(only, [])}, [v for v in visits if v["doctor"] == only]


def build_excel(only=None):
    _rk, _dv, _vv = scope(only)
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.formatting.rule import DataBarRule
    from openpyxl.utils import get_column_letter

    G_DARK, G, G_SOFT, SOFT, LINE = "16492F", "1E6A49", "E3F1E9", "F2F5F1", "D5DCD6"
    BLUE, BLUE_SOFT, GREY, ORNG, RED = "2F5FC9", "E8EEFB", "7D8A83", "E07B39", "D62D20"
    STF = {"ON": ("ON TRACK", "1E7A45", "E2F3E8"), "WATCH": ("CLOSE", "9A6200", "FBF0D9"), "CHECK": ("BEHIND", "B3261E", "FBE4E1")}
    MEDAL = {1: "E9C46A", 2: "CFD6DA", 3: "D9A47A"}
    fill = lambda c: PatternFill("solid", start_color=c, end_color=c)
    thin = Side(style="thin", color=LINE)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center")
    left = Alignment(horizontal="left", vertical="center", wrap_text=True)

    def banner(ws, row, text, ncols, sub=None):
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
        c = ws.cell(row, 1, text); c.font = Font(bold=True, size=16, color="FFFFFF"); c.fill = fill(G); c.alignment = Alignment(vertical="center", indent=1)
        ws.row_dimensions[row].height = 30
        for col in range(2, ncols + 1):
            ws.cell(row, col).fill = fill(G)
        if sub:
            ws.merge_cells(start_row=row + 1, start_column=1, end_row=row + 1, end_column=ncols)
            s = ws.cell(row + 1, 1, sub); s.font = Font(size=10, color="FFFFFF"); s.alignment = Alignment(vertical="center", indent=1)
            for col in range(1, ncols + 1):
                ws.cell(row + 1, col).fill = fill(G_DARK)
            ws.row_dimensions[row + 1].height = 20

    def header(ws, row, names, color=G):
        for i, n in enumerate(names, 1):
            c = ws.cell(row, i, n)
            c.font = Font(bold=True, color="FFFFFF", size=10); c.fill = fill(color); c.alignment = center; c.border = box
        ws.row_dimensions[row].height = 22

    def body_cell(ws, r, col, val, fmt=None, color=None, bold=False, bg=None, align=center):
        c = ws.cell(r, col, val); c.border = box; c.alignment = align
        c.font = Font(color=color or "18211C", bold=bold, size=10.5)
        if bg:
            c.fill = fill(bg)
        if fmt:
            c.number_format = fmt
        return c

    wb = Workbook()
    sub = f"{', '.join(dates)}  ·  {len(_vv)} patients  ·  {check} check  ·  uploaded {report_meta['uploaded_at']}"

    # ---- Scorecard
    ws = wb.active; ws.title = "Scorecard"; ws.sheet_view.showGridLines = False
    cols = ["#", "Doctor", "Role", "Patients", "Dots", "Dots %", "Referral", "Referral %", "4s", "4s %", "6s", "6s %", "Scoring",
            "Patients vs target", "Runs", "Runs target", "Revenue vs target", "Runs per ball", "Status"]

    def gap_cell(r_, c_, done, target, bold_bg=None):
        t, ok = gap(done, target)
        fg, bgc = ("1E7A45", "E2F3E8") if ok else ("B3261E", "FBE4E1")
        if bold_bg:
            fg, bgc = ("FFFFFF", bold_bg)
        body_cell(ws, r_, c_, f"{t} ({int(target):,})" if c_ == 14 else t, color=fg, bold=True, bg=bgc)
    banner(ws, 1, "EMC Revenue Scorecard", len(cols), sub)
    header(ws, 4, cols)
    r = 5
    for rank, d in _rk.iterrows():
        bg = SOFT if rank % 2 else None
        n = rank + 1
        body_cell(ws, r, 1, n, bold=True, bg=MEDAL.get(n, bg))
        body_cell(ws, r, 2, "New GP needed" if d.get("Vacancy") else str(d["Doctor"]).replace(" (FM)", ""), bold=True,
                  bg="FBEBC8" if d.get("Vacancy") else bg, align=left, color="8A5A00" if d.get("Vacancy") else None)
        body_cell(ws, r, 3, "Family Medicine" if "(FM)" in str(d["Doctor"]) else "General Practice", color="5D6A62", bg=bg)
        body_cell(ws, r, 4, int(d["Balls"]), bg=bg)
        body_cell(ws, r, 5, int(d["Dots"]), bg=bg)
        body_cell(ws, r, 6, f"=IFERROR(E{r}/$D{r},0)", "0%", color="5D6A62", bg=bg)
        body_cell(ws, r, 7, int(d["Referrals"]), color=GREY, bold=True, bg=bg)
        body_cell(ws, r, 8, f"=IFERROR(G{r}/$D{r},0)", "0%", color=GREY, bg=bg)
        body_cell(ws, r, 9, int(d["4s"]), color=BLUE, bold=True, bg=bg)
        body_cell(ws, r, 10, f"=IFERROR(I{r}/$D{r},0)", "0%", color=BLUE, bg=bg)
        body_cell(ws, r, 11, int(d["6s"]), color=G, bold=True, bg=bg)
        body_cell(ws, r, 12, f"=IFERROR(K{r}/$D{r},0)", "0%", color=G, bg=bg)
        body_cell(ws, r, 13, int(d["Scoring"]), bold=True, bg=bg)
        gap_cell(r, 14, d["Balls"], d["Balls target"])
        body_cell(ws, r, 15, float(d["Runs"]), "#,##0", bold=True, bg=bg)
        body_cell(ws, r, 16, float(d["Runs target (day)"]), "#,##0", color="5D6A62", bg=bg)
        gap_cell(r, 17, d["Runs"], d["Runs target (day)"])
        body_cell(ws, r, 18, d["Runs"] / max(d["Balls"], 1), "#,##0", bg=bg)
        sk = status_key(d)
        lab, fg, sbg = STF.get(sk, (STATUS_LABEL.get(sk, str(d["Status"])), "5D6A62", "EEF1EF"))
        body_cell(ws, r, 19, lab, color=fg, bold=True, bg=sbg)
        ws.row_dimensions[r].height = 21
        r += 1
    last = r - 1
    if only:
        vals = None
    else:
      vals = ["", "Clinic", "", int(clinic["Balls"]), int(clinic["Dots"]), f"=IFERROR(E{r}/$D{r},0)", int(clinic["Referrals"]),
            f"=IFERROR(G{r}/$D{r},0)", int(clinic["4s"]), f"=IFERROR(I{r}/$D{r},0)", int(clinic["6s"]), f"=IFERROR(K{r}/$D{r},0)",
            int(clinic["Scoring"]), f'{gap(clinic["Balls"], clinic["Balls target"])[0]} ({int(clinic["Balls target"])})',
            float(clinic["Runs"]), float(clinic["Runs target (day)"]),
            gap(clinic["Runs"], clinic["Runs target (day)"])[0], clinic["Runs"] / max(clinic["Balls"], 1), ""]
    fmts = {6: "0%", 8: "0%", 10: "0%", 12: "0%", 15: "#,##0", 16: "#,##0", 18: "#,##0"}
    for i, v in enumerate(vals or [], 1):
        c = body_cell(ws, r, i, v, fmts.get(i), color="FFFFFF", bold=True, bg=G_DARK, align=left if i == 2 else center)
    ws.row_dimensions[r].height = 22
    widths = [5, 26, 17, 9, 7, 8, 9, 10, 6, 7, 6, 7, 9, 19, 11, 11, 17, 12, 12]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = "C5"
    # ball strips on their own sheet
    ws = wb.create_sheet("Balls"); ws.sheet_view.showGridLines = False
    maxb = max([len(v) for v in _dv.values()] + [10])
    banner(ws, 1, "Every patient is a ball", min(maxb + 2, 40), sub)
    r = 4
    legend = [("·", "FFFFFF", "9AA79F", "Dot · consultation only"), ("4", BLUE, "FFFFFF", "One lab or procedure"),
              ("6", G, "FFFFFF", "Two or more"), ("R", GREY, "FFFFFF", "Referred to Family Medicine"),
              ("R", ORNG, "FFFFFF", "Referred outside")]
    leg_rows = []
    for sym, bgc, fgc, txt in legend:
        leg_rows.append((sym, bgc, fgc, txt))
    first_ball_col = 3
    for rank, d in _rk.iterrows():
        key = str(d["Doctor"]).replace(" (FM)", "")
        body_cell(ws, r, 2, key, bold=True, align=left)
        for j, v in enumerate(_dv.get(key, [])):
            ref = v.get("ref")
            if ref:
                sym, bgc, fgc = "R", (ORNG if ref["external"] else GREY), "FFFFFF"
            elif v["ball"] == 0:
                sym, bgc, fgc = "·", "FFFFFF", "9AA79F"
            else:
                sym, bgc, fgc = int(v["ball"]), (BLUE if v["ball"] == 4 else G), "FFFFFF"
            c = ws.cell(r, first_ball_col + j, sym)
            c.fill = fill(bgc); c.font = Font(bold=True, color=fgc, size=9); c.alignment = center
            c.border = Border(left=Side(style="thin", color="FFFFFF"), right=Side(style="thin", color="FFFFFF"),
                              top=Side(style="thin", color="FFFFFF"), bottom=Side(style="thin", color="FFFFFF"))
            if ref and v.get("ref_given"):
                red = Side(style="medium", color=RED)
                c.border = Border(left=red, right=red, top=red, bottom=red)
            ws.column_dimensions[get_column_letter(first_ball_col + j)].width = 3.4
        ws.row_dimensions[r].height = 19
        r += 1
    r += 1
    ws.cell(r, 2, "Key").font = Font(bold=True, size=11, color=G)
    r += 1
    for sym, bgc, fgc, txt in leg_rows:
        t = ws.cell(r, 2, txt); t.font = Font(size=10, color="5D6A62"); t.alignment = Alignment(horizontal="right", vertical="center")
        c = ws.cell(r, 3, int(sym) if sym.isdigit() else sym)
        c.fill = fill(bgc); c.font = Font(bold=True, color=fgc, size=9); c.alignment = center
        if bgc == "FFFFFF":
            c.border = box
        ws.row_dimensions[r].height = 18
        r += 1
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 28
    ws.freeze_panes = "C4"

    # ---- By insurance
    wi = wb.create_sheet("By insurance"); wi.sheet_view.showGridLines = False
    icols = ["Insurance", "Balls", "Dots", "Dots %", "Referral", "Referral %", "4s", "4s %", "What the 4s were", "6s", "6s %",
             "What the 6s were", "Runs", "Runs per ball"]
    banner(wi, 1, "Each doctor by insurance", len(icols), sub)
    r = 4
    for doc in [str(d["Doctor"]).replace(" (FM)", "") for _, d in _rk.iterrows()]:
        vs = _dv.get(doc, [])
        if not vs:
            continue
        wi.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(icols))
        c = wi.cell(r, 1, doc); c.font = Font(bold=True, size=12, color=G_DARK); c.fill = fill(G_SOFT)
        for k in range(1, len(icols) + 1):
            wi.cell(r, k).fill = fill(G_SOFT)
        wi.row_dimensions[r].height = 22
        r += 1
        header(wi, r, icols, G); r += 1
        by = {}
        for v in vs:
            by.setdefault(v["insurance"], []).append(v)
        rows = sorted(by.items(), key=lambda x: -len(x[1])) + [("Total", vs)]
        for k, (ins, ivs) in enumerate(rows):
            tot = ins == "Total"
            bg = G_DARK if tot else (SOFT if k % 2 else None)
            fc = "FFFFFF" if tot else None
            f4 = [v for v in ivs if v["ball"] == 4]; f6 = [v for v in ivs if v["ball"] == 6]
            runs = sum(v["runs"] for v in ivs)
            body_cell(wi, r, 1, ins, color=fc, bold=True, bg=bg, align=left)
            body_cell(wi, r, 2, len(ivs), color=fc, bold=tot, bg=bg)
            body_cell(wi, r, 3, sum(1 for v in ivs if v["ball"] == 0 and not v.get("ref")), color=fc, bold=tot, bg=bg)
            body_cell(wi, r, 4, f"=IFERROR(C{r}/$B{r},0)", "0%", color=fc or "5D6A62", bold=tot, bg=bg)
            body_cell(wi, r, 5, sum(1 for v in ivs if v.get("ref")), color=fc or GREY, bold=True, bg=bg)
            body_cell(wi, r, 6, f"=IFERROR(E{r}/$B{r},0)", "0%", color=fc or GREY, bold=tot, bg=bg)
            body_cell(wi, r, 7, len(f4), color=fc or BLUE, bold=True, bg=bg)
            body_cell(wi, r, 8, f"=IFERROR(G{r}/$B{r},0)", "0%", color=fc or BLUE, bold=tot, bg=bg)
            body_cell(wi, r, 9, "" if tot else (agg_names(f4) or "–"), color=fc or "2546A0", bg=bg if tot else (BLUE_SOFT if f4 else bg), align=left)
            body_cell(wi, r, 10, len(f6), color=fc or G, bold=True, bg=bg)
            body_cell(wi, r, 11, f"=IFERROR(J{r}/$B{r},0)", "0%", color=fc or G, bold=tot, bg=bg)
            body_cell(wi, r, 12, "" if tot else ("  |  ".join(claim_lines(f6)) or "–"), color=fc or "17553A", bg=bg if tot else (G_SOFT if f6 else bg), align=left)
            body_cell(wi, r, 13, runs, "#,##0", color=fc, bold=True, bg=bg)
            body_cell(wi, r, 14, runs / max(len(ivs), 1), "#,##0", color=fc, bg=bg)
            r += 1
        r += 1
    for i, w in enumerate([18, 8, 7, 8, 9, 10, 6, 7, 40, 6, 7, 40, 10, 12], 1):
        wi.column_dimensions[get_column_letter(i)].width = w

    # ---- Labs and procedures
    wl = wb.create_sheet("Labs and procedures"); wl.sheet_view.showGridLines = False
    lcols = ["Doctor", "Item", "Type", "Code", "Price (insurance share)", "Count", "Runs"]
    banner(wl, 1, "Labs and procedures", len(lcols), sub)
    header(wl, 4, lcols)
    agg, agg_runs = {}, {}
    for v in _vv:
        for c in v["items"]:
            k = (v["doctor"], L.item_name(c["code"], c["name"]), "Lab" if c["type"] in ("LAB", "RADIOLOGY") else "Procedure", c["code"], PR(c))
            agg[k] = agg.get(k, 0) + 1
            agg_runs[k] = agg_runs.get(k, 0.0) + c["ins"]
    r = 5
    for (doc, item, typ, code, pr), n in sorted(agg.items(), key=lambda x: (x[0][0], x[0][2], -x[1])):
        runs_k = agg_runs[(doc, item, typ, code, pr)]
        lab = typ == "Lab"
        bg = BLUE_SOFT if lab else G_SOFT
        fc = "2546A0" if lab else "17553A"
        body_cell(wl, r, 1, doc, bold=True, align=left)
        body_cell(wl, r, 2, item, color=fc, bold=True, bg=bg, align=left)
        body_cell(wl, r, 3, typ, color=fc, bg=bg)
        body_cell(wl, r, 4, code, color="5D6A62")
        body_cell(wl, r, 5, pr, "#,##0.00")
        body_cell(wl, r, 6, n, bold=True)
        body_cell(wl, r, 7, runs_k, "#,##0", bold=True)
        r += 1
    if r > 5:
        wl.conditional_formatting.add(f"G5:G{r - 1}", DataBarRule(start_type="min", end_type="max", color="5FA37F"))
    wl.freeze_panes = "A5"
    for i, w in enumerate([24, 30, 12, 10, 20, 8, 10], 1):
        wl.column_dimensions[get_column_letter(i)].width = w

    del wb["Balls"]   # not wanted in the Excel
    if mtd and not only:
        wm = wb.create_sheet("Month to date"); wm.sheet_view.showGridLines = False
        C = mtd["clinic"]
        ncols = 2 + sum(len(w["days"]) + 1 for w in mtd["weeks"]) + 8
        banner(wm, 1, f"Month to date · 1–{mtd['last']:%d %b %Y}", min(ncols, 20),
               f"Forecast for {mtd['last']:%B}: {fmt(C['fc_rev'])} of {fmt(C['month_rv_target'])} · needed {fmt(max(C['need_rev'], 0))} a day for the last {mtd['remaining']} days")
        r = 4
        summary = [("Patients", C["pts"], C["pt_target"], C["fc_pts"], C["month_pt_target"], "#,##0"),
                   ("Revenue", C["rev"], C["rv_target"], C["fc_rev"], C["month_rv_target"], "#,##0")]
        header(wm, r, ["", "Done", "Target so far", "Balance", "Forecast month", "Month target", "Forecast gap"]); r += 1
        for nm, done, tg, fc, mt, nf in summary:
            body_cell(wm, r, 1, nm, bold=True, align=left); body_cell(wm, r, 2, done, nf, bold=True); body_cell(wm, r, 3, tg, nf)
            for col, val in ((4, done - tg), (7, fc - mt)):
                ok = val >= 0
                body_cell(wm, r, col, val, nf, bold=True, color="1E7A45" if ok else "B3261E", bg="E2F3E8" if ok else "FBE4E1")
            body_cell(wm, r, 5, fc, nf, bold=True); body_cell(wm, r, 6, mt, nf)
            r += 1
        if C["vacancy_rev"]:
            body_cell(wm, r, 1, f"New GP needed: {fmt(C['vacancy_rev'])} AED · {int(C['vacancy_pts'])} patients missed ({C['vacancy_days']} days)",
                      bold=True, color="8A5A00", bg="FBEBC8", align=Alignment(horizontal="left", vertical="center", wrap_text=False))
            r += 1
        r += 1
        for kind, title in (("rev", "Revenue by day (insurance share)"), ("pts", "Patients by day")):
            money_ = kind == "rev"
            wm.cell(r, 1, title).font = Font(bold=True, size=12, color=G_DARK); r += 1
            heads = ["Doctor"]
            for w in mtd["weeks"]:
                heads += [f"{d:%a %d}" for d in w["days"]] + [w["label"].split(" (")[0]]
            heads += ["Days", "Total", "Target", "Balance", "Forecast", "Month target", "Needed / day", "Trend"]
            header(wm, r, heads); r += 1
            nf = "#,##0"
            allrows = mtd["rows"] + [None]
            for row in allrows:
                if row is None:
                    name, daily, tday = "Clinic", C["daily_rev" if money_ else "daily_pts"], C["team_rv" if money_ else "team_pt"]
                    tot, tg = C["rev" if money_ else "pts"], C["rv_target" if money_ else "pt_target"]
                    fc, mt, need, days_w, trend = C["fc_rev" if money_ else "fc_pts"], C["month_rv_target" if money_ else "month_pt_target"], C["need_rev" if money_ else "need_pts"], mtd["elapsed"], ""
                else:
                    name, daily, tday = row["doctor"], row["daily_rev" if money_ else "daily_pts"], row["daily_rv_target" if money_ else "daily_pt_target"]
                    tot, tg = row["rev" if money_ else "pts"], row["rv_target" if money_ else "pt_target"]
                    fc, mt, need, days_w, trend = row["fc_rev" if money_ else "fc_pts"], row["month_rv_target" if money_ else "month_pt_target"], row["need_rev" if money_ else "need_pts"], row["days_worked"], row["trend"]
                c = 1
                body_cell(wm, r, c, name, bold=True, align=left, bg=SOFT if row is None else None); c += 1
                for w in mtd["weeks"]:
                    ws_ = 0
                    for d in w["days"]:
                        if d in daily:
                            val = daily[d]; ws_ += val
                            ok = val >= tday
                            body_cell(wm, r, c, val, nf, color="17553A" if ok else "8E1F18", bg="E2F3E8" if ok else "FBE4E1")
                        else:
                            body_cell(wm, r, c, "–", color="B5BDB8")
                        c += 1
                    body_cell(wm, r, c, ws_, nf, bold=True, bg="EEF3FB"); c += 1
                bal = tot - tg
                for val, fmt_, kw in ((days_w, None, {}), (tot, nf, {"bold": True}), (tg, nf, {}),
                                      (bal, nf, {"bold": True, "color": "1E7A45" if bal >= 0 else "B3261E"}),
                                      (fc, nf, {"bold": True}), (mt, nf, {}), (max(need, 0), nf, {}), (trend, None, {})):
                    body_cell(wm, r, c, val, fmt_, bg=SOFT if row is None else None, **kw); c += 1
                r += 1
            r += 1
        wm.column_dimensions["A"].width = 30
        for i in range(2, ncols + 1):
            wm.column_dimensions[get_column_letter(i)].width = 9
        wm.freeze_panes = "B6"
    if rx and (not only or rx_for(only)):
        wp = wb.create_sheet("Pharmacy"); wp.sheet_view.showGridLines = False
        _cm = rx.get("mode") == "claims"
        pcols = (["Doctor / insurer", "Insured patients", "Filled here", "Fill %", "Lost", "Rx", "Medicines", "Insurance AED"] if _cm else
                 ["Doctor / insurer", "Patients with Rx", "Filled", "Fill %", "Lost", "Meds prescribed", "Meds given", "Given %", "Missed lines"])
        banner(wp, 1, "Pharmacy capture (target 100%)", len(pcols), f"{rx['date']}  ·  " + ("Excellent Pharmacy claims matched to EMC visits" if rx.get("mode") == "claims" else "EMC Cortex prescriptions vs Excellent Pharmacy"))
        r = 4
        _sets = ((("Your pharmacy capture", [x for x in rx["doctors"] if x["doctor"] == only]),) if only
                 else (("By doctor", rx["doctors"]), ("By insurer", rx["insurers"])))
        for title, rows in _sets:
            wp.cell(r, 1, title).font = Font(bold=True, size=12, color=G_DARK); r += 1
            header(wp, r, pcols); r += 1
            for row in rows:
                fpct = row["filled"] / row["patients"] if row["patients"] else 0
                ok = fpct >= 1
                body_cell(wp, r, 1, row.get("doctor") or row["name"], bold=True, align=left)
                body_cell(wp, r, 2, int(row["patients"])); body_cell(wp, r, 3, int(row["filled"]))
                body_cell(wp, r, 4, fpct, "0%", bold=True, color="1E7A45" if ok else "B3261E", bg="E2F3E8" if ok else "FBE4E1")
                body_cell(wp, r, 5, int(row["patients"] - row["filled"]), color="B3261E")
                if _cm:
                    body_cell(wp, r, 6, int(row["rx"])); body_cell(wp, r, 7, int(row["given"]))
                    body_cell(wp, r, 8, round(row["payer"], 2), "#,##0.00", bold=True)
                else:
                    body_cell(wp, r, 6, int(row["presc"])); body_cell(wp, r, 7, int(row["given"]))
                    body_cell(wp, r, 8, row["given"] / row["presc"] if row["presc"] else 0, "0%")
                    body_cell(wp, r, 9, int(row["missed"]), bold=True)
                r += 1
            r += 1
        for i, w in enumerate([26, 15, 9, 9, 8, 15, 12, 10, 12], 1):
            wp.column_dimensions[get_column_letter(i)].width = w
    for s in wb.worksheets:
        s.sheet_properties.tabColor = {"Scorecard": G, "Balls": GREY, "By insurance": BLUE, "Labs and procedures": ORNG, "Pharmacy": "8E1F18", "Month to date": "2F5FC9"}[s.title]
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


xlsx = build_excel()
fname = f"EMC_Scorecard_{dates[0] if dates else ''}_{check.replace(' ', '')}.xlsx"

# ---------------------------------------------------------------- email

# ---------------------------------------------------------------- email (same look as the dashboard, inline styles for mail apps)
def _nc(txt, kind=""):
    bg, fg = {"g": ("#E3F1E9", "#17553A"), "r": ("#FBE4E1", "#8E1F18"), "b": ("#E6EEFB", "#1F4E9C")}.get(kind, ("#EEF1EF", "#18211C"))
    return f'<b style="background:{bg};color:{fg};padding:1px 6px;border-radius:6px;white-space:nowrap;">{txt}</b>'


def email_dashboard_html(only=None, safe=False):
    """safe=True: the doctor version - same layout, without revenue, targets in money, prices, pharmacy or ranking."""
    global HIDE_PRICES
    HIDE_PRICES = safe
    try:
        return _email_html(only, safe)
    finally:
        HIDE_PRICES = False


def _email_html(only=None, safe=False):
    ranked, doc_visits, visits = scope(only)
    """Outlook-safe email: tables + bgcolor everywhere (Outlook desktop ignores div backgrounds, % widths on divs, margins on spans)."""
    F = "font-family:Segoe UI,Arial,Helvetica,sans-serif;"
    INK, MUT, SOFT, LINE, EDGE = "#18211C", "#5D6A62", "#F2F5F1", "#E1E6E0", "#C9D2CB"
    FOUR, SIX, GREY, ORNG, RED = "#2F5FC9", "#1E6A49", "#7D8A83", "#E07B39", "#D62D20"
    ST = {"ON": ("ON TRACK", "#1E7A45", "#E2F3E8"), "WATCH": ("CLOSE", "#9A6200", "#FBF0D9"), "CHECK": ("BEHIND", "#B3261E", "#FBE4E1")}
    MEDAL = {1: ("#E9C46A", "#4A3A07"), 2: ("#CFD6DA", "#33413A"), 3: ("#D9A47A", "#4A2A10")}
    W = 760
    T = 'role="presentation" cellpadding="0" cellspacing="0" border="0"'

    def bar(ratio, color, h=10):
        pct = int(round(max(0, min(ratio, 1)) * 100))
        cells = ""
        if pct > 0:
            cells += f'<td width="{pct}%" bgcolor="{color}" style="background:{color};height:{h}px;font-size:1px;line-height:1px;">&nbsp;</td>'
        if pct < 100:
            cells += f'<td width="{100 - pct}%" bgcolor="{LINE}" style="background:{LINE};height:{h}px;font-size:1px;line-height:1px;">&nbsp;</td>'
        return f'<table {T} width="100%"><tr>{cells}</tr></table>'

    def ball_cell(v):
        if v.get("fu"):
            return ('<td width="18" height="18" bgcolor="#ffffff" style="width:18px;height:18px;border-radius:50%;text-align:center;'
                    'font:bold 10px Arial,sans-serif;color:#9AA79F;background:#ffffff;border:2px dashed #C3CCC5;line-height:18px;">F</td>')
        base = (f"width:18px;height:18px;border-radius:50%;text-align:center;vertical-align:middle;"
                f"font:bold 10px Arial,sans-serif;color:#ffffff;mso-line-height-rule:exactly;line-height:18px;")
        r = v.get("ref")
        if r:
            bg = ORNG if r["external"] else GREY
            ring = f"border:2px solid {RED};" if v.get("ref_given") else ""
            return f'<td width="18" height="18" bgcolor="{bg}" style="{base}background:{bg};{ring}">R</td>'
        if v["ball"] == 0:
            return f'<td width="18" height="18" bgcolor="#ffffff" style="{base}background:#ffffff;border:2px solid #C3CCC5;color:#ffffff;">&nbsp;</td>'
        bg = FOUR if v["ball"] == 4 else SIX
        return f'<td width="18" height="18" bgcolor="{bg}" style="{base}background:{bg};">{v["ball"]}</td>'

    def neutral_cell(v):
        if v.get("ref") or v.get("fu"):
            return ball_cell(v)
        return ('<td width="18" height="18" bgcolor="#DCE7F7" style="width:18px;height:18px;border-radius:50%;text-align:center;'
                'font:bold 9px Arial,sans-serif;color:#22488F;background:#DCE7F7;line-height:18px;">&#9679;</td>')

    cell = ball_cell

    def balls(vs, per_row=26):
        if not vs:
            return ""
        rows = ""
        for i in range(0, len(vs), per_row):
            rows += "<tr>" + "".join(cell(v) for v in vs[i:i + per_row]) + "</tr>"
        return f'<table {T.replace("cellspacing=\"0\"", "cellspacing=\"4\"")}>{rows}</table>'

    def rank_cell(n, size=30):
        bg, fg = MEDAL.get(n, (SOFT, INK))
        return (f'<td width="{size}" height="{size}" bgcolor="{bg}" style="background:{bg};color:{fg};border-radius:50%;text-align:center;'
                f'font:bold 14px Arial,sans-serif;border:1px solid {EDGE};">{n}</td>')

    def chips(vs, n=8):
        g = {}
        for v in vs:
            for c in v["items"]:
                nm = L.item_name(c["code"], c["name"])
                e = g.setdefault(nm, {"lab": c["type"] in ("LAB", "RADIOLOGY"), "p": set(), "n": 0})
                e["p"].add(PR(c)); e["n"] += 1
        if not g:
            return f'<span style="color:{MUT};font-size:13px;">No labs or procedures yet</span>'
        cells = []
        for nm, e in sorted(g.items(), key=lambda x: -x[1]["n"])[:n]:
            bg, fg, bd = ("#E8EEFB", "#2546A0", "#C5D3F3") if e["lab"] else ("#E3F1E9", "#17553A", "#BFDCCB")
            pl = " / ".join(money(x) for x in sorted(e["p"], reverse=True))
            cells.append(f'<td bgcolor="{bg}" style="background:{bg};color:{fg};border:1px solid {bd};border-radius:14px;padding:5px 11px;'
                         f'font-size:12.5px;white-space:nowrap;">{E(nm)}' + ("" if HIDE_PRICES else f' <b>{pl}</b>') + (f' &times;{e["n"]}' if e["n"] > 1 else "") + "</td>")
        if len(g) > n:
            cells.append(f'<td style="color:{MUT};font-size:12.5px;padding:5px 8px;">+{len(g) - n} more</td>')
        rows = "".join(f"<tr>{''.join(cells[i:i + 3])}</tr>" for i in range(0, len(cells), 3))
        return f'<table {T.replace("cellspacing=\"0\"", "cellspacing=\"6\"")} style="margin-left:-6px;">{rows}</table>'

    def stat(val, label, color=INK, extra=""):
        return (f'<td width="16%" bgcolor="{SOFT}" align="center" style="background:{SOFT};border:1px solid {EDGE};border-radius:10px;padding:10px 4px;">'
                f'<div style="font:bold 22px Arial,sans-serif;color:{color};white-space:nowrap;">{val}</div>{extra}'
                f'<div style="font-size:10px;color:{MUT};letter-spacing:1px;text-transform:uppercase;padding-top:4px;">{label}</div></td>')

    def kpi(lbl, val, small, sub, b=""):
        return (f'<td width="25%" valign="top" bgcolor="#ffffff" style="background:#ffffff;border:1px solid {EDGE};border-radius:12px;padding:14px 14px;">'
                f'<div style="font-size:10.5px;letter-spacing:1px;text-transform:uppercase;color:{MUT};font-weight:bold;">{lbl}</div>'
                f'<div style="font:bold 26px Arial,sans-serif;color:{INK};padding-top:4px;white-space:nowrap;">{val}'
                f'<span style="font-size:13px;color:{MUT};font-weight:normal;">&nbsp;{small}</span></div>'
                f'<div style="font-size:12px;color:{MUT};padding:4px 0 8px;">{sub}</div>{b}</td>')

    def email_month_extra():
        x = month_extra()
        cells = []
        if x["ph"] is not None:
            cells.append(("Pharmacy insurance", x["ph"], "#17553A"))
        if x["cp_emc"] is not None:
            cells.append(("EMC copay collected", x["cp_emc"], INK))
        if x["cp_ph"] is not None:
            cells.append(("Pharmacy copay collected", x["cp_ph"], INK))
        if not cells:
            return ""
        return (f'<table {T} style="margin-top:10px;"><tr>' + "".join(
            f'<td style="padding-right:18px;"><div style="font-size:10px;letter-spacing:1px;text-transform:uppercase;color:{MUT};font-weight:bold;">{lb}</div>'
            f'<div style="font:bold 19px Arial,sans-serif;color:{col};">AED {v:,.0f}</div></td>' for lb, v, col in cells) + '</tr></table>')

    def section(title):
        return (f'<tr><td style="padding:26px 0 8px;"><table {T} width="100%"><tr>'
                f'<td style="font:bold 19px Arial,sans-serif;color:{INK};border-bottom:3px solid {SIX};padding-bottom:6px;">{title}</td></tr></table></td></tr>')

    def gap_pill(done, target):
        t, ok = gap(done, target)
        fg, bg = ("#1E7A45", "#E2F3E8") if ok else ("#B3261E", "#FBE4E1")
        return (f'<table {T}><tr><td bgcolor="{bg}" style="background:{bg};color:{fg};border:1px solid {fg};border-radius:12px;'
                f'padding:4px 10px;font:bold 12.5px Arial,sans-serif;">{t}</td></tr></table>')

    def pend_stat(n):
        if not n:
            return stat(0, "Pending")
        return (f'<td width="14%" bgcolor="#FFF3D6" align="center" style="background:#FFF3D6;border:2px solid #E0A526;border-radius:10px;padding:10px 4px;">'
                f'<div style="font:bold 22px Arial,sans-serif;color:#9A6200;">{n}</div>'
                f'<div style="font-size:10px;color:#9A6200;font-weight:bold;letter-spacing:1px;text-transform:uppercase;padding-top:4px;">Pending</div></td>')

    def pend_balls(doc):
        ps = PENDING.get(doc, [])
        if not ps:
            return ""
        c_ = ('<td width="18" height="18" style="width:18px;height:18px;border-radius:50%;text-align:center;font:bold 9px Arial,sans-serif;'
              'color:#9A6200;background:#ffffff;border:2px dashed #E0A526;line-height:16px;">P</td>')
        return f'<table {T.replace("cellspacing=\"0\"", "cellspacing=\"4\"")} style="margin-top:2px;"><tr>' + c_ * len(ps) + '</tr></table>'

    def pend_email_line(doc, d):
        ps = PENDING.get(doc, [])
        if not ps:
            return ""
        chips_ = " ".join(f'<span style="display:inline-block;background:#ffffff;border:1px solid #F1D79A;border-radius:6px;padding:0 7px;font-weight:bold;white-space:nowrap;">{E(k_)} {n_}</span>'
                          for k_, n_ in pending_counts(doc))
        return (f'<div style="background:#FFF8E6;border:1px solid #F1D79A;border-radius:10px;padding:8px 12px;font-size:12.5px;color:#6B4A00;margin-top:8px;line-height:1.9;">'
                f'&#9203; <b style="color:#9A6200;">{len(ps)} pending</b> (registered, file not closed yet): {chips_}<br>'
                f'Registered {int(d["Balls"]) + len(ps)} = {int(d["Balls"])} seen + {len(ps)} pending</div>')

    def gap_stat(done, target, label):
        t, ok = gap(done, target)
        fg, bg = ("#1E7A45", "#E2F3E8") if ok else ("#B3261E", "#FBE4E1")
        return (f'<td width="50%" bgcolor="{bg}" align="center" style="background:{bg};border:1px solid {fg};border-radius:10px;padding:10px 4px;">'
                f'<div style="font:bold 16px Arial,sans-serif;color:{fg};white-space:nowrap;">{t}</div>'
                f'<div style="font-size:10px;color:{fg};letter-spacing:1px;text-transform:uppercase;padding-top:4px;">{label}</div></td>')
    out = [f'<table {T} width="100%" bgcolor="#EEF1ED" style="background:#EEF1ED;{F}"><tr><td align="center" style="padding:18px 10px;">'
           f'<table {T} width="{W}" style="width:{W}px;max-width:100%;{F}color:{INK};">']

    # header
    out.append(f'<tr><td bgcolor="#1E6A49" style="background:#1E6A49;background-image:linear-gradient(135deg,#16492F,#1E6A49 60%,#2A8A5E);'
               f'border-radius:16px;padding:22px 26px;color:#ffffff;">'
               f'<div style="font:bold 26px Arial,sans-serif;color:#ffffff;">{("Your scorecard · " + E(only)) if only else "EMC Revenue Scorecard"}</div>'
               f'<div style="font-size:14px;color:#DDEFE5;padding-top:6px;">{E(PERIOD)} &nbsp;·&nbsp; {len(visits)} patients{"" if only else f" &nbsp;·&nbsp; {len(docs)} doctors"} &nbsp;·&nbsp; <b style="color:#ffffff;">{E(check)} check</b></div>'
               f'<div style="font-size:12px;color:#BFE0CE;padding-top:8px;">{"" if only else f"{len(logdf)} corrections applied &nbsp;·&nbsp; "}uploaded {E(report_meta["uploaded_at"])}</div></td></tr>')
    # TODAY box (management email, multi-day report)
    if MULTI and mtd and not only and not safe:
        C = mtd["clinic"]; dl = mtd["days"]
        td_ = dl[-1]
        yd = next((x for x in reversed(dl[:-1]) if C["daily_pts"].get(x)), None)   # last earlier day with patients
        tr_, tp_ = C["daily_rev"][td_], C["daily_pts"][td_]

        def vs_y(now, prev, money_):
            if prev is None:
                return ""
            dlt = now - prev
            col = "#1E7A45" if dlt >= 0 else "#B3261E"
            return (f'<span style="color:{col};font-size:12.5px;font-weight:bold;">&nbsp;{"&#9650;" if dlt >= 0 else "&#9660;"} '
                    f'{fmt(abs(dlt)) if money_ else int(abs(dlt))} vs {"yesterday" if (td_ - yd).days == 1 else f"{yd:%a %d}"}</span>')
        working = [(r_["doctor"], r_["daily_rev"][td_], r_["daily_rev"][td_] / r_["daily_rv_target"]) for r_ in mtd["rows"] if td_ in r_["daily_rev"]]
        off = [r_["doctor"] for r_ in mtd["rows"] if td_ not in r_["daily_rev"] and r_["doctor"] in {n for n, _ in L.TEAM}]
        out.append(f'<tr><td style="padding-top:12px;"><table {T} width="100%" bgcolor="#ffffff" style="background:#ffffff;border:2px solid #1E6A49;border-radius:14px;">'
                   f'<tr><td style="padding:16px 20px;">'
                   f'<div style="font-size:11px;letter-spacing:1px;text-transform:uppercase;color:#1E6A49;font-weight:bold;">Today · {td_:%a %d %b}</div>'
                   f'<table {T} style="margin-top:6px;"><tr>'
                   f'<td style="padding-right:26px;"><span style="font:bold 30px Arial,sans-serif;color:{INK};">{fmt(tr_)}</span>'
                   f'<span style="color:{MUT};font-size:14px;"> / {fmt(C["team_rv"])} revenue</span>{vs_y(tr_, C["daily_rev"][yd] if yd else None, True)}'
                   f'<div style="padding-top:4px;">{gap_pill(tr_, C["team_rv"])}</div></td>'
                   f'<td><span style="font:bold 30px Arial,sans-serif;color:{INK};">{int(tp_)}</span>'
                   f'<span style="color:{MUT};font-size:14px;"> / {C["team_pt"]} patients</span>{vs_y(tp_, C["daily_pts"][yd] if yd else None, False)}'
                   f'<div style="padding-top:4px;">{gap_pill(tp_, C["team_pt"])}</div></td></tr></table>'
                   f'<div style="font-size:12.5px;color:{MUT};padding-top:8px;">Working today: '
                   + " · ".join(f'{E(n)} <b>{fmt(v)}</b> ({pc:.0%})' for n, v, pc in sorted(working, key=lambda x: -x[2]))
                   + (f' &nbsp;|&nbsp; Off: {", ".join(E(n) for n in off)}' if off else "") + '</div>'
                   '</td></tr></table></td></tr>'
                   f'<tr><td style="font-size:11px;letter-spacing:1px;text-transform:uppercase;color:{MUT};font-weight:bold;padding:16px 0 0;">'
                   f'Whole period · {E(PERIOD)}</td></tr>')
    # KPIs (management email only)
    if not only:
      out.append(f'<tr><td style="padding-top:12px;"><table {T.replace("cellspacing=\"0\"", "cellspacing=\"8\"")} width="100%" style="margin:0 -8px;"><tr>'
               + kpi("Patients", int(clinic["Balls"]), f'/ {int(clinic["Balls target"])}', (f'<b style="background:#E3F1E9;color:#17553A;">&nbsp;{int(clinic["Balls"] - clinic["Follow-ups"])} billed patients&nbsp;</b> + {int(clinic["Follow-ups"])} free follow-ups (no bill) = {int(clinic["Balls"])} visits, same as reception<br>' if clinic.get("Follow-ups") else "") + (f'<b style="color:#B3261E;">{open_txt}<br>' if open_txt else "") + f'GP {int(clinic["GP visits"])} / {int(clinic["GP target"])} · referrals {int(clinic["Referrals"])} / {int(clinic["Referral allowance"])} · {int(clinic["Doctors with patients"])} of {int(clinic["Team size"])} doctors seen',
                     gap_pill(clinic["Balls"], clinic["Balls target"]))
               + kpi("Revenue (runs)", fmt(clinic["Runs"]), f'/ {fmt(clinic["Runs target (day)"])}', "insurance share, full-day target",
                     gap_pill(clinic["Runs"], clinic["Runs target (day)"])
                     + (f'<div style="margin-top:8px;border:1px solid {EDGE};border-radius:10px;padding:6px 10px;font-size:12px;color:{MUT};">'
                        f'EMC copay collected <b style="font-size:16px;color:{INK};">AED {CP_EMC:,.0f}</b></div>' if CP_EMC is not None and not safe else ""))
               + kpi("Scoring balls", int(clinic["Scoring"]), "", f'{int(clinic["4s"])} fours · {int(clinic["6s"])} sixes')
               + (kpi("Pharmacy · EMC prescriptions", f'<span style="color:#17553A;">AED {rx["emc_payer"]:,.0f}</span>', "",
                      f'insurance share · {rx["emc_rx"]} Rx<br>'
                      + (f'<span style="display:inline-block;margin:6px 0;border:1px solid {EDGE};border-radius:10px;padding:6px 10px;">'
                         f'Copay collected <b style="font-size:16px;color:{INK};">AED {CP_PH:,.0f}</b></span><br>'
                         if CP_PH is not None else "")
                      + f'<b style="font-size:15px;color:{INK};">{int(rx["totals"]["FILLED AT PHARMACY"])} / {int(rx["totals"]["PATIENTS WITH RX"])} insured filled · '
                      f'{rx["totals"]["FILLED AT PHARMACY"] / rx["totals"]["PATIENTS WITH RX"]:.0%}</b><br>'
                      f'<span style="line-height:2">{_nc(str(rx["visits_n"]) + " visits", "b")} = {_nc(str(int(rx["totals"]["PATIENTS WITH RX"])) + " insured")} '
                      f'({_nc(str(int(rx["totals"]["FILLED AT PHARMACY"])) + " filled", "g")} + '
                      f'{_nc(str(int(rx["totals"]["PATIENTS WITH RX"] - rx["totals"]["FILLED AT PHARMACY"])) + " not filled / pending", "r")}) + '
                      f'{_nc(str(rx["cash_n"]) + " cash")} + {_nc(str(rx["fu_n"]) + " free follow-ups")}'
                      + (f' + {_nc(str(rx["nc_n"]) + " " + rx["nc_label"] + " (not with our pharmacy)")}' if rx.get("nc_n") else "") + '</span>'
                      + (f'<br>{len(rx["late"])} Rx for earlier visits' if rx["late"] else "") + (f' · {len(rx["not_emc"])} not EMC' if rx["not_emc"] else ""),
                      gap_pill(rx["totals"]["FILLED AT PHARMACY"], rx["totals"]["PATIENTS WITH RX"]))
                  if rx and rx["totals"]["PATIENTS WITH RX"] and rx.get("mode") == "claims" else
                  kpi("Pharmacy capture", int(rx["totals"]["FILLED AT PHARMACY"]),
                      f'/ {int(rx["totals"]["PATIENTS WITH RX"])} · {rx["totals"]["FILLED AT PHARMACY"] / rx["totals"]["PATIENTS WITH RX"]:.0%}',
                      f'<b style="background:#E3F1E9;color:#17553A;">&nbsp;Sold AED {rx["emc_value"]:,.0f}&nbsp;</b> on {rx["emc_rx"]} EMC Rx · insurance AED {rx["emc_payer"]:,.0f}<br>'
                      + (f'insured EMC patients · {len(rx["late"])} Rx for earlier visits · {len(rx["not_emc"])} not EMC' if rx.get("mode") == "claims" else
                       f'<b style="background:#FBE4E1;color:#8E1F18;">&nbsp;Meds given {rx["totals"]["MEDICINES GIVEN"] / max(rx["totals"]["MEDICINES PRESCRIBED"], 1):.0%}&nbsp;</b> · missed ≈ AED {rx["totals"]["MISSED VALUE"]:,.0f}'),
                      gap_pill(rx["totals"]["FILLED AT PHARMACY"], rx["totals"]["PATIENTS WITH RX"]))
                  if rx and rx["totals"]["PATIENTS WITH RX"] else
                  kpi("Runs per ball", f'{clinic["Runs"] / max(clinic["Balls"], 1):,.0f}', "AED", "Insurance money per patient"))
               + '</tr></table></td></tr>')
    # month so far (management email, daily report)
    if MONTH and not MULTI and not only and not safe:
        M = MONTH
        miss = month_missing_txt()
        out.append(f'<tr><td style="padding-top:4px;"><table {T.replace("cellspacing=\"0\"", "cellspacing=\"8\"")} width="100%" style="margin:0 -8px;"><tr>'
                   f'<td width="60%" valign="top" bgcolor="#FBFDFB" style="background:#FBFDFB;border:2px solid #1E6A49;border-radius:12px;padding:14px;">'
                   f'<div style="font-size:10.5px;letter-spacing:1px;text-transform:uppercase;color:#1E6A49;font-weight:bold;">Month so far · {M["label"]}</div>'
                   f'<table {T} style="margin-top:6px;"><tr>'
                   f'<td style="padding-right:22px;"><span style="font:bold 24px Arial,sans-serif;color:{INK};">{fmt(M["rev"])}</span>'
                   f'<span style="font-size:12.5px;color:{MUT};"> / {fmt(M["rv_target"])} revenue</span><div style="padding-top:4px;">{gap_pill(M["rev"], M["rv_target"])}</div></td>'
                   f'<td><span style="font:bold 24px Arial,sans-serif;color:{INK};">{int(M["pts"]):,}</span>'
                   f'<span style="font-size:12.5px;color:{MUT};"> / {int(M["pt_target"]):,} patients</span><div style="padding-top:4px;">{gap_pill(M["pts"], M["pt_target"])}</div></td></tr></table>'
                   + email_month_extra()
                   + (f'<div style="font-size:12px;color:#9A6200;font-weight:bold;padding-top:6px;">&#9888; {E(miss)}</div>' if miss else "")
                   + '</td>'
                   + kpi(f'Forecast {M["month"]}', fmt(M["fc_rev"]), f'/ {fmt(M["month_rv_target"])}',
                         f'needed <b>{fmt(max(M["need_rev"], 0))} a day</b> for the last {M["remaining"]} days (normal {fmt(M["team_rv"])})',
                         gap_pill(M["fc_rev"], M["month_rv_target"])).replace('width="25%"', 'width="40%"')
                   + '</tr></table></td></tr>')
    # whole period: forecast + day-by-day tables (management email, multi-day report)
    if MULTI and mtd and not only and not safe:
        C = mtd["clinic"]
        same_month = mtd["first"].month == mtd["last"].month
        if same_month:
            out.append(f'<tr><td style="padding-top:4px;"><table {T.replace("cellspacing=\"0\"", "cellspacing=\"8\"")} width="100%" style="margin:0 -8px;"><tr>'
                       + kpi(f"Forecast {mtd['last']:%B}", fmt(C["fc_rev"]), f'/ {fmt(C["month_rv_target"])}',
                             f'at today\'s pace · patients ≈ {int(C["fc_pts"]):,} / {int(C["month_pt_target"]):,}', gap_pill(C["fc_rev"], C["month_rv_target"]))
                       + kpi("Needed per day from now", fmt(max(C["need_rev"], 0)), f'/ {fmt(C["team_rv"])} normal',
                             f'for the last {mtd["remaining"]} days of {mtd["last"]:%B} · {max(int(round(C["need_pts"])), 0)} patients a day')
                       + (kpi("New GP needed", fmt(C["vacancy_rev"]), "AED", f'missed so far · {int(C["vacancy_pts"])} patients ({C["vacancy_days"]} days)')
                          if C["vacancy_rev"] else "")
                       + '</tr></table></td></tr>')

        def day_table(kind):
            money_ = kind == "rev"
            f_ = fmt if money_ else (lambda x: f"{int(round(x)):,}")
            dl = mtd["days"]; td_ = dl[-1]
            daily_mode = len(dl) <= 10
            # columns: every day (short period) or each week + today (long period)
            cols = [("d", d_) for d_ in dl] if daily_mode else \
                   [("w", w) for w in mtd["weeks"]] + [("d", td_)]
            HS = f'background:{SOFT};color:{MUT};font-size:10px;letter-spacing:.6px;text-transform:uppercase;padding:7px 6px;text-align:right;border-bottom:2px solid {EDGE};'
            TODAY_H = 'background:#1E6A49;color:#ffffff;font-size:10px;letter-spacing:.6px;text-transform:uppercase;padding:7px 6px;text-align:right;'
            head = f'<tr><th style="{HS}text-align:left;">Doctor</th>'
            for k, c in cols:
                if k == "d":
                    is_t = c == td_
                    head += f'<th style="{TODAY_H if is_t else HS}">{"Today<br>" if is_t else ""}{c:%a %d}</th>'
                else:
                    head += f'<th style="{HS}">{E(c["label"].split(" (")[0])}<br><span style="font-weight:normal">{c["days"][0]:%d}–{c["days"][-1]:%d %b}</span></th>'
            head += f'<th style="{HS}">Total</th><th style="{HS}">Target</th><th style="{HS}">Balance</th></tr>'

            def cell(val, tgt, is_today, off=False):
                bt = "border-left:2px solid #1E6A49;border-right:2px solid #1E6A49;font-weight:bold;" if is_today else ""
                if off:
                    return f'<td style="padding:6px;text-align:right;border-bottom:1px solid {LINE};color:#B5BDB8;font-size:11px;{bt}">off</td>'
                ok = val >= tgt
                bg, fg = ("#E2F3E8", "#17553A") if ok else ("#FBE4E1", "#8E1F18")
                return f'<td bgcolor="{bg}" style="background:{bg};color:{fg};padding:6px;text-align:right;border-bottom:1px solid {LINE};font-size:12.5px;{bt}">{f_(val)}</td>'
            body_ = ""
            team_names = {n for n, _ in L.TEAM}
            for r_ in mtd["rows"] + [None]:
                if r_ is None:
                    name, daily, tday = "Clinic", C["daily_rev" if money_ else "daily_pts"], C["team_rv" if money_ else "team_pt"]
                    tot, tg = C["rev" if money_ else "pts"], C["rv_target" if money_ else "pt_target"]
                    tr_st = f'background:{SOFT};font-weight:bold;'
                else:
                    if not r_["days_worked"]:
                        continue
                    name, daily, tday = r_["doctor"], r_["daily_rev" if money_ else "daily_pts"], r_["daily_rv_target" if money_ else "daily_pt_target"]
                    tot, tg = r_["rev" if money_ else "pts"], r_["rv_target" if money_ else "pt_target"]
                    tr_st = ""
                row = f'<tr style="{tr_st}"><td style="padding:6px 8px;border-bottom:1px solid {LINE};font-size:12.5px;font-weight:bold;white-space:nowrap;">{E(name)}</td>'
                for k, c in cols:
                    if k == "d":
                        row += cell(daily.get(c, 0), tday, c == td_, off=(r_ is not None and c not in daily))
                    else:
                        wd = [d_ for d_ in c["days"] if d_ in daily]
                        if not wd:
                            row += cell(0, 0, False, off=True)
                        else:
                            row += cell(sum(daily[d_] for d_ in wd), tday * len(wd), False)
                bal = tot - tg
                row += (f'<td style="padding:6px;text-align:right;border-bottom:1px solid {LINE};font-weight:bold;font-size:12.5px;">{f_(tot)}</td>'
                        f'<td style="padding:6px;text-align:right;border-bottom:1px solid {LINE};color:{MUT};font-size:12.5px;">{f_(tg)}</td>'
                        f'<td style="padding:6px;text-align:right;border-bottom:1px solid {LINE};font-weight:bold;font-size:12.5px;color:{"#1E7A45" if bal >= 0 else "#B3261E"};">'
                        f'{"+" if bal >= 0 else "&minus;"}{f_(abs(bal))}</td></tr>')
                body_ += row
            return (f'<table {T} width="100%" bgcolor="#ffffff" style="background:#ffffff;border:1px solid {EDGE};border-collapse:collapse;">'
                    f'{head}{body_}</table>')
        out.append(section("Day by day · revenue"))
        out.append(f'<tr><td>{day_table("rev")}</td></tr>')
        out.append(f'<tr><td style="font-size:11.5px;color:{MUT};padding-top:6px;">Green = day target met ({fmt(L.TARGETS["gp"]["runs"])} GP · {fmt(L.TARGETS["fm"]["runs"])} FM · '
                   f'{fmt(C["team_rv"])} clinic) · red = short · off = not working · '
                   + ("one column per week, today shown on its own. Every day is in the attached Excel. " if len(mtd["days"]) > 10 else "")
                   + 'A doctor\'s target counts only the days they worked.</td></tr>')
        out.append(section("Day by day · patients"))
        out.append(f'<tr><td>{day_table("pts")}</td></tr>')
        # rankings
        rk = []
        for scope_, lbl in (("month", "Whole period"), ("week", "This week")):
            for k, kl, mon in (("pts", "patients", False), ("rev", "revenue", True)):
                pr = mtd["rank"][scope_][k]
                if pr:
                    (tn, tv, tp), (ln, lv, lp) = pr
                    f_ = fmt if mon else (lambda x: f"{int(x):,}")
                    rk.append(f'<tr><td style="padding:6px 10px;font-size:13px;color:{MUT};border-bottom:1px solid {LINE};">{lbl} · {kl}</td>'
                              f'<td style="padding:6px 10px;font-size:13px;border-bottom:1px solid {LINE};">&#127942; <b>{E(tn)}</b> {f_(tv)} ({tp:.0%})</td>'
                              f'<td style="padding:6px 10px;font-size:13px;border-bottom:1px solid {LINE};color:#B3261E;">&#128315; <b>{E(ln)}</b> {f_(lv)} ({lp:.0%})</td></tr>')
        if rk:
            out.append(section("Top and lowest (by % of target)"))
            out.append(f'<tr><td><table {T} width="100%" bgcolor="#ffffff" style="background:#ffffff;border:1px solid {EDGE};">' + "".join(rk) + '</table></td></tr>')
    # top 3 (management email only; the multi-day report has its own ranking table)
    if not only and not MULTI:
      out.append(section("Top of the table"))
      out.append(f'<tr><td><table {T.replace("cellspacing=\"0\"", "cellspacing=\"8\"")} width="100%" style="margin:0 -8px;"><tr>')
      for i, d in ranked[ranked["Balls"] > 0].head(3).iterrows():
          out.append(f'<td width="33%" bgcolor="#ffffff" style="background:#ffffff;border:1px solid {EDGE};border-radius:12px;padding:12px;">'
                     f'<table {T}><tr>{rank_cell(i + 1)}<td style="padding-left:10px;font:bold 14px Arial,sans-serif;">{E(str(d["Doctor"]).replace(" (FM)", ""))}</td></tr></table>'
                     f'<div style="font-size:12px;color:{MUT};padding-top:6px;">{fmt(d["Runs"])} runs · {d["% of day"]}% of target · {d["Scoring"]} scoring</div></td>')
      out.append('</tr></table></td></tr>')

    # doctor cards
    out.append(section("Your scorecard" if only else "Doctor scorecards"))
    legend_rows = []
    # legend
    def lg(v, t):
        return (f'<td style="padding-right:4px;"><table {T}><tr>{ball_cell(v)}</tr></table></td>'
                f'<td style="font-size:12px;color:{MUT};padding-right:14px;white-space:nowrap;">{t}</td>')
    if safe:
      legend_rows.append(f'<tr><td style="padding:10px 0 4px;"><table {T}><tr>'
               + lg({"ball": 0}, "Consultation only") + lg({"ball": 4}, "One service (lab or procedure)") + lg({"ball": 6}, "Two or more services")
               + '</tr></table><table ' + T + ' style="margin-top:6px;"><tr>'
               + lg({"ball": 0, "ref": {"external": False}}, "Referred to Family Medicine") + lg({"ball": 0, "ref": {"external": True}}, "Referred outside")
               + lg({"ball": 0, "ref": {"external": False}, "ref_given": [1]}, "Referred and also tested here")
               + lg({"ball": 0, "fu": True}, "Free follow-up")
               + '</tr></table></td></tr>')
    else:
      legend_rows.append(f'<tr><td style="padding:10px 0 4px;"><table {T}><tr>'
               + lg({"ball": 0}, "Dot · consultation only") + lg({"ball": 4}, "One lab or procedure") + lg({"ball": 6}, "Two or more")
               + '</tr></table><table ' + T + ' style="margin-top:6px;"><tr>'
               + lg({"ball": 0, "ref": {"external": False}}, "Referred to Family Medicine") + lg({"ball": 0, "ref": {"external": True}}, "Referred outside")
               + lg({"ball": 0, "ref": {"external": False}, "ref_given": [1]}, "Referred but GP gave a lab or procedure")
               + lg({"ball": 0, "fu": True}, "Dot · free follow-up (no bill)")
               + '</tr></table></td></tr>')
    out.extend(legend_rows)
    absent_e = []
    for rank, d in ranked.iterrows():
        if d.get("Vacancy"):
            days, pts, rev = hiring_numbers(d)
            period = "Missing today" if days == 1 else f"Missing in these {days} days"
            hb = lambda lbl, a, b, big=False: (
                f'<td width="50%" valign="top" bgcolor="{"#FBEBC8" if big else "#ffffff"}" style="background:{"#FBEBC8" if big else "#ffffff"};'
                f'border:1px solid #E0A93B;border-radius:12px;padding:12px 14px;">'
                f'<div style="font-size:10.5px;letter-spacing:1px;text-transform:uppercase;color:#8A5A00;font-weight:bold;">{lbl}</div>'
                f'<div style="font:bold 19px Arial,sans-serif;color:{"#8A5A00" if big else INK};padding-top:4px;">{a}<br>{b}</div></td>')
            out.append(
                f'<tr><td style="padding-bottom:14px;"><table {T} width="100%" bgcolor="#FFFBF2" style="background:#FFFBF2;border:2px dashed #E0A93B;border-radius:14px;">'
                f'<tr><td width="6" bgcolor="#E0A93B" style="background:#E0A93B;font-size:1px;">&nbsp;</td><td style="padding:18px 20px;">'
                f'<table {T} width="100%"><tr><td><span style="font:bold 22px Arial,sans-serif;color:{INK};">+ New GP needed</span>'
                f'<div style="font-size:12.5px;color:{MUT};padding-top:4px;">Replacing Dr. Mahedi · General Practice</div></td>'
                f'<td align="right" valign="top"><table {T}><tr><td bgcolor="#FBEBC8" style="background:#FBEBC8;color:#8A5A00;border:1px solid #E0A93B;border-radius:14px;padding:5px 12px;font:bold 11px Arial,sans-serif;letter-spacing:1px;">HIRING</td></tr></table></td></tr></table>'
                f'<table {T.replace("cellspacing=\"0\"", "cellspacing=\"8\"")} width="100%" style="margin:10px -8px 4px;"><tr>'
                + hb(period, f'{int(d["Balls target"]):,} patients', f'{fmt(d["Runs target (day)"])} AED')
                + hb(f"Missing a month ({MONTH_DAYS} days)", f"{pts * MONTH_DAYS:,} patients", f"{fmt(rev * MONTH_DAYS)} AED", True)
                + f'</tr></table><div style="font-size:12.5px;color:#8A5A00;">The clinic target of 200 patients and 22,192 a day includes this place.</div>'
                '</td></tr></table></td></tr>')
            continue
        key = str(d["Doctor"]).replace(" (FM)", "")
        if not d["Balls"]:
            absent_e.append(key)
            continue
        vs = doc_visits.get(key, [])
        sk = status_key(d)
        lab, fg, bg = ST.get(sk, (STATUS_LABEL.get(sk, str(d["Status"])), "#7D8A83", "#EEF1EF"))
        if safe:
            fg, bg = "#1E6A49", "#E3F1E9"      # no revenue-based colour for doctors
        ratio = d["Runs"] / max(d["Runs needed"], 1)
        scn = int(d["Scoring needed"]) or 1
        rv = [v for v in vs if v.get("ref")]
        ref_line = ""
        if rv:
            dest = {}
            for v in rv:
                nm = "Family Medicine" if not v["ref"]["external"] else v["ref"]["to"].title()
                dest[nm] = dest.get(nm, 0) + 1
            ref_line = "Referrals: " + " · ".join(f"<b>{k}</b> to {E(n)}" for n, k in dest.items())
            nw = sum(1 for v in rv if v.get("ref_given"))
            if nw:
                ref_line += f' · <b style="color:#B3261E">{nw} given a lab or procedure</b>'
        role_extra = "" if safe else (" · target " + fmt(d["Runs target (day)"])
                                      + (f" for {int(d['Days worked'])} days worked" if MULTI else " a day"))
        need = int(d["Scoring still needed"]) if d["Scoring still needed"] not in ("", None) else 0
        need_txt = f"Needs <b style='color:{INK}'>{need} more scoring balls</b> by {E(check)}" if need else f"<b style='color:{SIX}'>Scoring on pace</b> for {E(check)}"
        out.append(
            f'<tr><td style="padding-bottom:14px;"><table {T} width="100%" bgcolor="#ffffff" style="background:#ffffff;border:1px solid {EDGE};border-radius:14px;">'
            f'<tr><td width="6" bgcolor="{fg}" style="background:{fg};border-radius:14px 0 0 14px;font-size:1px;">&nbsp;</td>'
            f'<td style="padding:18px 20px;">'
            # name row
            f'<table {T} width="100%"><tr><td><table {T}><tr>{"" if only else (rank_cell(rank + 1) if d["Balls"] else rank_cell("–"))}'
            f'<td style="padding-left:10px;font:bold 22px Arial,sans-serif;color:{INK};">{E(key)}</td></tr></table>'
            f'<div style="font-size:12.5px;color:{MUT};padding-top:4px;">{"Family Medicine" if "(FM)" in str(d["Doctor"]) else "General Practice"} {role_extra}</div></td>'
            + (f'<td align="right" valign="top"><table {T}><tr><td bgcolor="{bg}" style="background:{bg};color:{fg};border:1px solid {fg};border-radius:14px;'
             f'padding:5px 12px;font:bold 11px Arial,sans-serif;letter-spacing:1px;">{lab}</td></tr></table></td>' if not safe else "")
            + '</tr></table>'
            # runs (management only)
            + ((f'<table {T} style="margin-top:12px;"><tr><td style="font:bold 40px Arial,sans-serif;color:{INK};padding-right:12px;">{fmt(d["Runs"])}</td>'
                f'<td valign="bottom" style="font-size:13.5px;color:{MUT};padding-bottom:6px;">runs of <b style="color:{INK}">{fmt(d["Runs needed"])}</b> needed by {E(check)}'
                f' &nbsp;·&nbsp; <b style="color:{fg}">{d["% of day"]}%</b> of {"target" if MULTI else "day target"}</td></tr></table>'
                f'<div style="padding:8px 0 4px;">{bar(ratio, SIX, 10)}</div>') if not safe else
               (f'<table {T} style="margin-top:12px;"><tr><td style="font:bold 40px Arial,sans-serif;color:{INK};padding-right:12px;">{int(d["Balls"])}</td>'
                f'<td valign="bottom" style="font-size:13.5px;color:{MUT};padding-bottom:6px;">patients seen · {E(PERIOD)}</td></tr></table>'))
            # stats
            + f'<table {T.replace("cellspacing=\"0\"", "cellspacing=\"6\"")} width="100%" style="margin:6px -6px 4px;"><tr>'
            + ((stat(int(d["Balls"]), "Patients seen") + stat(int(d["Dots"] - d["Follow-ups"]), "Consultation only")
                + stat(int(d["4s"]), "4 · one service", FOUR) + stat(int(d["6s"]), "6 · two or more", SIX)
                + stat(int(d["Referrals"]), "Referrals", GREY)
                + stat(int(d["Follow-ups"]), "Free follow-ups")) if safe else
               (stat(f'{d["Balls"]}<span style="font-size:13px;color:{MUT};">/{int(d["Balls target"])}</span>', "Balls") + stat(d["Dots"], "Dots") + stat(d["Referrals"], "Referral", GREY)
                + stat(d["4s"], "4s", FOUR) + stat(d["6s"], "6s", SIX) + stat(d["Scoring"], "Scoring")))
            + (pend_stat(len(PENDING.get(key, []))) if regs else "")
            + '</tr></table>'
            + ("" if safe else
               f'<table {T.replace("cellspacing=\"0\"", "cellspacing=\"6\"")} width="100%" style="margin:0 -6px 4px;"><tr>'
               + gap_stat(d["Balls"], d["Balls target"], f'Patients vs {int(d["Balls target"])}')
               + gap_stat(d["Runs"], d["Runs target (day)"], f'Revenue vs {fmt(d["Runs target (day)"])}')
               + '</tr></table>')
            + (f'<div style="background:#F2F5F1;border:1px dashed #C9D2CB;border-radius:10px;padding:10px 12px;font-size:13px;color:{MUT};margin-top:6px;">'
               + (f'No doctor in this place yet (Dr. Mahedi left). Each day it stays empty the clinic misses <b>{int(d["Balls target"])} patients</b> and <b>{fmt(d["Runs target (day)"])}</b> revenue.'
                  if d.get("Vacancy") else "No patients in this report.") + '</div>'
               if not vs else
               f'<div style="padding:8px 0 6px;">{day_chips_html(vs, "(FM)" in str(d["Doctor"]), money_=not safe, email=True) if MULTI else balls(vs)}{pend_balls(key)}</div>'
               f'<div style="border-top:1px solid {LINE};padding-top:8px;">{chips(vs)}</div>')
            + pend_email_line(key, d)
            + (f'<div style="font-size:13px;color:{MUT};padding-top:6px;">{ref_line}</div>' if ref_line else "")
            + (f'<div style="font-size:13px;color:{MUT};padding-top:6px;">Free follow-ups: <b>{int(d["Follow-ups"])}</b> (no bill, counted in dots)</div>' if d.get("Follow-ups") and not safe else "")
            + ((lambda r: (f'<table {T} width="100%" style="margin-top:8px;" cellspacing="6"><tr>'
                           f'<td width="40%" bgcolor="#E3F1E9" style="background:#E3F1E9;border:1px solid #BFE0CE;border-radius:10px;padding:8px 10px;">'
                           f'<div style="font:bold 22px Arial,sans-serif;color:#17553A;">AED {r["payer"]:,.0f}</div>'
                           f'<div style="font-size:10px;color:{MUT};letter-spacing:1px;text-transform:uppercase;">Pharmacy · insurance</div></td>'
                           f'<td width="35%" bgcolor="{SOFT}" style="background:{SOFT};border-radius:10px;padding:8px 10px;">'
                           f'<div style="font:bold 20px Arial,sans-serif;color:{"#1E7A45" if r["filled"] >= r["patients"] else "#B3261E"};">{int(r["filled"])}/{int(r["patients"])} · {r["filled"] / r["patients"]:.0%}</div>'
                           f'<div style="font-size:10px;color:{MUT};letter-spacing:1px;text-transform:uppercase;">Filled here</div></td>'
                           f'<td width="25%" bgcolor="{SOFT}" style="background:{SOFT};border-radius:10px;padding:8px 10px;">'
                           f'<div style="font:bold 20px Arial,sans-serif;color:{"#1E7A45" if r["filled"] >= r["patients"] else "#B3261E"};">{int(r["patients"] - r["filled"])}</div>'
                           f'<div style="font-size:10px;color:{MUT};letter-spacing:1px;text-transform:uppercase;">Not filled / pending</div></td></tr></table>'
                           f'<div style="font-size:12px;color:{MUT};padding-top:4px;line-height:2;">{_nc(str(r["patients"] + r.get("cash", 0) + r.get("fu", 0) + r.get("nc", 0)) + " visits", "b")} = {_nc(str(r["patients"]) + " insured")} '
                           f'({_nc(str(int(r["filled"])) + " filled", "g")} + {_nc(str(int(r["patients"] - r["filled"])) + " not filled", "r")}) + '
                           f'{_nc(str(r.get("cash", 0)) + " cash")} + {_nc(str(r.get("fu", 0)) + " free follow-ups")}'
                           + (f' + {_nc(str(r["nc"]) + " " + rx.get("nc_label", "") + " (not with our pharmacy)")}' if r.get("nc") else "") + '</div>')
                           if r and r["patients"] and not safe and rx.get("mode") == "claims" else
                           (f'<table {T} width="100%" style="margin-top:8px;"><tr><td bgcolor="{"#E2F3E8" if r["filled"] >= r["patients"] else "#FBE4E1"}" '
                           f'style="background:{"#E2F3E8" if r["filled"] >= r["patients"] else "#FBE4E1"};color:{"#17553A" if r["filled"] >= r["patients"] else "#8E1F18"};'
                           f'border-radius:10px;padding:8px 10px;font-size:12.5px;">Pharmacy: <b>{int(r["filled"])} / {int(r["patients"])} filled '
                           f'({r["filled"] / r["patients"]:.0%})</b> · '
                           + (f'insurance AED {r["payer"]:,.0f} · ' if rx.get("mode") == "claims" else f'meds given {r["given"] / max(r["presc"], 1):.0%} · <b>{int(r["missed"])}</b> missed · ')
                           + f'{int(r["patients"] - r["filled"])} patients lost</td></tr></table>') if r and r["patients"] and not safe else "")(rx_for(key)))
            + (f'<div style="font-size:12.5px;color:{MUT};padding-top:6px;">{month_doc_line(key)}</div>' if (MONTH and not MULTI and not safe and month_doc_line(key)) else "")
            + ("" if safe else f'<div style="font-size:13px;color:{MUT};padding-top:8px;">{fmt(d["Runs"] / max(d["Balls"], 1))} AED per ball</div>')
            + '</td></tr></table></td></tr>')

    if absent_e:
        out.append(f'<tr><td style="padding:0 0 14px;"><table {T} width="100%"><tr><td bgcolor="#ffffff" style="background:#ffffff;border:1px dashed {EDGE};'
                   f'border-radius:12px;padding:12px 16px;font-size:13.5px;color:{MUT};">Not working {"in this period" if MULTI else "today"}: '
                   + " · ".join(f"<b>{E(a_)}</b>" for a_ in absent_e) + '</td></tr></table></td></tr>')
    # by insurance
    out.append(section("Your patients by insurance" if only else "Each doctor by insurance"))
    th = f'bgcolor="{SOFT}" style="background:{SOFT};color:{MUT};font-size:10.5px;letter-spacing:1px;text-transform:uppercase;padding:9px 10px;text-align:right;border-bottom:2px solid {EDGE};"'
    thl = th.replace("text-align:right", "text-align:left")
    td = f'style="padding:8px 10px;border-bottom:1px solid {LINE};text-align:right;font-size:13px;"'
    tdl = td.replace("text-align:right", "text-align:left")
    for doc in sorted(doc_visits):
        vs = doc_visits[doc]
        by = {}
        for v in vs:
            by.setdefault(v["insurance"], []).append(v)

        def row_safe(name, ivs, tot=False):
            f4 = [v for v in ivs if v["ball"] == 4]; f6 = [v for v in ivs if v["ball"] == 6]
            nref = sum(1 for v in ivs if v.get("ref"))
            tr = f' bgcolor="{SOFT}" style="background:{SOFT};font-weight:bold;"' if tot else ""
            return (f'<tr{tr}><td {tdl}>{E(name)}</td><td {td}>{len(ivs)}</td>'
                    f'<td {td}>{sum(1 for v in ivs if v["ball"] == 0 and not v.get("ref") and not v.get("fu"))}</td>'
                    f'<td {td}><b style="color:{GREY};">{nref if (nref or tot) else "–"}</b></td>'
                    f'<td {td}><b style="color:{FOUR};">{len(f4)}</b></td>'
                    f'<td {tdl} width="24%">{"" if tot else four_pills(f4).replace("white-space:nowrap;", "white-space:normal;")}</td>'
                    f'<td {td}><b style="color:{SIX};">{len(f6)}</b></td>'
                    f'<td {tdl} width="30%">{"" if tot else six_pills(f6)}</td></tr>')

        def row(name, ivs, tot=False):
            f4 = [v for v in ivs if v["ball"] == 4]; f6 = [v for v in ivs if v["ball"] == 6]
            runs = sum(v["runs"] for v in ivs); nref = sum(1 for v in ivs if v.get("ref"))
            tr = f' bgcolor="{SOFT}" style="background:{SOFT};font-weight:bold;"' if tot else ""
            return (f'<tr{tr}><td {tdl}>{E(name)}</td><td {td}>{len(ivs)}</td><td {td}>{sum(1 for v in ivs if v["ball"] == 0 and not v.get("ref"))}</td>'
                    f'<td {td}><b style="color:{GREY};">{nref if (nref or tot) else "–"}</b></td>'
                    f'<td {td}><b style="color:{FOUR};">{len(f4)}</b></td>'
                    f'<td {tdl} width="24%">{"" if tot else four_pills(f4).replace("white-space:nowrap;", "white-space:normal;")}</td>'
                    f'<td {td}><b style="color:{SIX};">{len(f6)}</b></td>'
                    f'<td {tdl} width="34%">{"" if tot else six_pills(f6)}</td>'
                    + ("" if safe else f'<td {td}>{fmt(runs)}</td><td {td}>{fmt(runs / max(len(ivs), 1))}</td>') + '</tr>')
        rf = row_safe if safe else row
        rows = "".join(rf(ins, ivs) for ins, ivs in sorted(by.items(), key=lambda x: -len(x[1]))) + rf("Total", vs, True)
        out.append(f'<tr><td style="font:bold 15px Arial,sans-serif;padding:14px 0 6px;color:{INK};">{E(doc)}</td></tr>'
                   f'<tr><td><table {T} width="100%" bgcolor="#ffffff" style="background:#ffffff;border:1px solid {EDGE};border-collapse:collapse;">'
                   + (f'<tr><th {thl}>Insurance</th><th {th}>Patients</th><th {th}>Consultation only</th><th {th}>Referrals</th>'
                      f'<th {th}>4</th><th {thl}>One service</th><th {th}>6</th><th {thl}>Two or more services</th></tr>' if safe else
                      f'<tr><th {thl}>Insurance</th><th {th}>Balls</th><th {th}>Dots</th><th {th}>Referral</th><th {th}>4s</th>'
                      f'<th {thl}>What the 4s were</th><th {th}>6s</th><th {thl}>What the 6s were</th><th {th}>Runs</th><th {th}>Per ball</th></tr>')
                   + f'{rows}</table></td></tr>')

    out.append(f'<tr><td style="font-size:12px;color:{MUT};padding:20px 0 0;">'
               + ("This scorecard shows your visits and documentation only. All clinical decisions must be based solely on medical "
                  "necessity. No compensation is linked to services ordered. " if safe else "Runs = insurance share after copay on corrected prices. ")
               + ("" if only else f'{len(logdf)} corrections applied – details in the attached Excel file. ')
               + f'Sent from the EMC Revenue Scorecard, {datetime.now(UAE):%d-%m-%Y %I:%M %p}.</td></tr>')
    out.append('</table></td></tr></table>')
    return "".join(out)


# ---------------------------------------------------------------- doctor email (legal-safe: no money, no targets, no prices, no ordering score)
def doctor_issues(v):
    """Documentation points the doctor can act on (these are the wickets)."""
    out = []
    if v.get("ref") and v.get("ref_given"):
        names = ", ".join(L.item_name(c["code"], c["name"]) for c in v["ref_given"]) or "a test"
        out.append(f"referred to Family Medicine and also given {names} here")
    return out


def doctor_email_html(dname):
    """Doctor version: exactly the management card for that doctor, with the legally risky parts removed."""
    return email_dashboard_html(dname, safe=True)


with tab5:
    smtp = {"host": _secret("SMTP_HOST"), "port": _secret("SMTP_PORT", "465"),
            "user": _secret("SMTP_USER"), "password": _secret("SMTP_PASS")}
    if not (smtp["host"] and smtp["user"] and smtp["password"]):
        smtp = {}
    import re as _re
    doc_emails = {doc_name: em for doc_name, em in
                  ((m.group(1).strip(), m.group(2).strip()) for m in _re.finditer(r"([^:,;]+):\s*([^,;\s]+@[^,;\s]+)", _secret("DOCTOR_EMAILS")))}
    docs_with_pts = [str(d["Doctor"]).replace(" (FM)", "") for _, d in ranked.iterrows() if d["Balls"] > 0 and not d.get("Vacancy")]
    MGMT = "Management – full report with prices"
    who = st.selectbox("Send for", [MGMT] + [f"{n} – doctor version" for n in docs_with_pts],
                       help="Pick one doctor to send the doctor version: visits and documentation only (no revenue, targets or prices).")
    only = None if who == MGMT else who.replace(" – doctor version", "")
    c1, c2 = st.columns(2)
    to = c1.text_input("Send to (comma separated)", key=f"to_{who}",
                       value=_secret("EMAIL_TO") if not only else doc_emails.get(only, ""))
    cc = c2.text_input("CC (comma separated)", key=f"cc_{who}", value=_secret("EMAIL_CC") if not only else "")
    subject = st.text_input("Subject", key=f"sub_{who}",
                            value=(f"Your scorecard - {only} - {', '.join(dates)}" if only
                                   else f"EMC Revenue Scorecard - {', '.join(dates)} - {check} check"))
    html = doctor_email_html(only) if only else email_dashboard_html()
    x_bytes = None if only else xlsx      # doctors get no attachment (it would carry revenue figures)
    x_name = (f"Scorecard_{only.replace('Dr. ', '').replace(' ', '_')}_{dates[0] if dates else ''}.xlsx" if only else fname)
    with st.expander("Preview email"):
        st.html(html)
    b1, b2, b3 = st.columns([1.2, 1.4, 2])
    if x_bytes:
        b3.download_button("Download Excel", x_bytes, file_name=x_name, key=f"dl_{who}",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        b3.caption("Doctor version: visits and documentation only. No revenue, targets, prices or attachment.")
    if not smtp:
        st.warning("Email is not set up yet. Add SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS and EMAIL_TO in the app's Settings → Secrets.")
    else:
        if b1.button(f"Send to {only}" if only else "Send to management", type="primary"):
            recipients = [x.strip() for x in to.split(",") if x.strip()]
            if not recipients:
                st.error("Add at least one email address.")
            else:
                try:
                    L.send_email(smtp, recipients, subject, html, x_bytes, x_name,
                                 [x.strip() for x in cc.split(",") if x.strip()])
                    st.success(f"Sent to {', '.join(recipients)}.")
                except Exception as e:  # noqa: BLE001
                    st.error(f"Email not sent: {e}")
        if b2.button("Send doctor version to each doctor", help="Every doctor gets only their own doctor version (no prices, revenue or targets), to the address in DOCTOR_EMAILS."):
            sent, missing = [], []
            for dname in docs_with_pts:
                em = doc_emails.get(dname)
                if not em:
                    missing.append(dname)
                    continue
                try:
                    L.send_email(smtp, [em], f"Your scorecard - {dname} - {', '.join(dates)}", doctor_email_html(dname), None)
                    sent.append(dname)
                except Exception as e:  # noqa: BLE001
                    st.error(f"{dname}: not sent ({e})")
            if sent:
                st.success("Sent to " + ", ".join(sent) + ".")
            if missing:
                st.warning("No email address saved for: " + ", ".join(missing) +
                           '. Add them in Settings → Secrets as DOCTOR_EMAILS = "Dr. Name: email, Dr. Name: email".')

st.download_button("Download Excel", xlsx, file_name=fname, key="dl_bottom",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ---------------- Cash patients (management only) ----------------
with tab_cash:
    st.markdown('<div class="note"><b>Tirhal Employment</b> cash patients, for management only. <b>Billed in HIS</b> = price on the HIS report. '
                '<b>Actual</b> = consultation 36 · medicines at the non-Daman insurer price (Nextcare, NGI, E Care…, no discount) · '
                'labs billed at 0 at the Daman price · procedures at the standard price. Actual is what counts as runs.</div>',
                unsafe_allow_html=True)
    _scope = st.radio("Show", ["Day / week on screen", "Whole report (month to date)"], horizontal=True, key="cash_scope")
    _src = visits if _scope.startswith("Day") else all_visits
    _names = {(r_["emr"], r_["date"]): r_.get("name", "") for r_ in (regs or [])}
    if not hasattr(L, "company_name"):
        st.error("The app is still using an older emc_logic.py. Make sure the new emc_logic.py is in the repo root, then press Reboot once in Manage app.")
        st.stop()
    _comp = {(r_["emr"], r_["date"]): L.company_name(r_.get("employer", "")) for r_ in (regs or []) if r_.get("cash")}
    _comp_list = sorted({_comp.get((v_.get("emr", ""), v_["date"]), "No company") for v_ in _src if v_.get("cash") and not v_.get("fu")},
                        key=lambda c_: (c_ != "Tirhal", c_ == "No company", c_))
    if not regs:
        st.info("Upload the Registration List to see each cash patient's company (Tirhal etc.).")
    _pick = "Tirhal"
    _others = {}
    for v_ in _src:
        if v_.get("cash") and not v_.get("fu"):
            _cn0 = _comp.get((v_.get("emr", ""), v_["date"]), "No company")
            if _cn0 != _pick:
                o_ = _others.setdefault(_cn0, {"keys": set(), "his": 0.0})
                o_["keys"].add((v_.get("emr", ""), v_["date"]))
                o_["his"] += sum(float(c_.get("his", c_["gross"])) for c_ in v_["lines"])
    _kind = {"CONSULTATION": "Consultation", "LAB": "Lab", "RADIOLOGY": "Radiology", "PROCEDURE": "Procedure", "MEDICINES": "Medicine"}
    _lines, _vis = [], {}
    for v_ in _src:
        if not v_.get("cash") or v_.get("fu"):
            continue
        _cn = _comp.get((v_.get("emr", ""), v_["date"]), "No company")
        if _cn != _pick:
            continue
        key_ = (v_["date"], v_.get("emr", ""))
        vv = _vis.setdefault(key_, {"Date": v_["date"], "Patient": _names.get((v_.get("emr", ""), v_["date"]), ""), "EMR": v_.get("emr", ""),
                                    "Company": _cn, "Doctor": v_["doctor"], "Invoices": [], "Given": [], "Billed in HIS": 0.0, "Actual": 0.0})
        vv["Invoices"].append(str(v_["inv"]))
        for c_ in v_["lines"]:
            his_ = round(float(c_.get("his", c_["gross"])), 2)
            act_ = round(float(c_["ins"]), 2)
            nm_ = L.item_name(c_["code"], c_["name"])
            vv["Given"].append(nm_ + (f' ×{int(c_["qty"])}' if c_["type"] == "MEDICINES" and c_.get("qty", 1) > 1 else ""))
            vv["Billed in HIS"] += his_
            vv["Actual"] += act_
            _lines.append({"Date": v_["date"], "Patient": vv["Patient"], "EMR": vv["EMR"], "Company": _cn, "Doctor": v_["doctor"], "Invoice": str(v_["inv"]),
                           "Type": _kind.get(c_["type"], c_["type"].title()), "Code": c_["code"], "Item": nm_, "Qty": c_.get("qty", 1),
                           "Billed in HIS": his_, "Actual": act_, "Difference": round(act_ - his_, 2)})
    if not _vis:
        st.markdown('<div class="empty"><b>No Tirhal patients</b> in this view (upload the Registration List to see companies).</div>', unsafe_allow_html=True)
    else:
        _dk = lambda d_: d_[6:10] + d_[3:5] + d_[:2]
        vdf = pd.DataFrame([dict(x, Invoices=", ".join(x["Invoices"]), Given=" · ".join(x["Given"]),
                                 **{"Billed in HIS": round(x["Billed in HIS"], 2), "Actual": round(x["Actual"], 2),
                                    "Difference": round(x["Actual"] - x["Billed in HIS"], 2)}) for x in _vis.values()])
        vdf = vdf.iloc[sorted(range(len(vdf)), key=lambda i: (_dk(vdf.iloc[i]["Date"]), vdf.iloc[i]["Doctor"]))]
        ldf = pd.DataFrame(_lines)
        _days = sorted(vdf["Date"].unique(), key=_dk)
        _period = _days[0] if len(_days) == 1 else f"{_days[0]} to {_days[-1]}"
        _b, _a = vdf["Billed in HIS"].sum(), vdf["Actual"].sum()
        st.markdown(
            f'<div class="kpis" style="grid-template-columns:repeat(4,1fr)">'
            f'<div class="kpi"><div class="lbl">{E(_pick)}</div><div class="val">{len(vdf)}</div><div class="sub">{_period}</div></div>'
            f'<div class="kpi"><div class="lbl">Billed in HIS</div><div class="val">{_b:,.0f}</div><div class="sub">what the HIS report shows</div></div>'
            f'<div class="kpi"><div class="lbl">Actual price</div><div class="val" style="color:#17553A">{_a:,.0f}</div><div class="sub">counted as runs</div></div>'
            f'<div class="kpi"><div class="lbl">Difference</div><div class="val" style="color:{"#B3261E" if _a > _b else "#17553A"}">{_a - _b:+,.0f}</div>'
            f'<div class="sub">actual − HIS</div></div></div>', unsafe_allow_html=True)
        st.markdown('<div class="sec">By doctor</div>', unsafe_allow_html=True)
        _bd = vdf.groupby("Doctor").agg(Patients=("EMR", "count"), **{"Billed in HIS": ("Billed in HIS", "sum"), "Actual": ("Actual", "sum")}).reset_index()
        _bd["Difference"] = _bd["Actual"] - _bd["Billed in HIS"]
        st.dataframe(_bd.round(2), hide_index=True, width="stretch")
        st.markdown('<div class="sec">Who came · what was given · what it cost</div>', unsafe_allow_html=True)
        st.dataframe(vdf[["Date", "Patient", "EMR", "Company", "Doctor", "Invoices", "Given", "Billed in HIS", "Actual", "Difference"]],
                     hide_index=True, width="stretch")
        with st.expander("Every line (item by item)"):
            st.dataframe(ldf, hide_index=True, width="stretch")

        def cash_xlsx():
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            wb_ = Workbook()
            hf, hb = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1E6A49")
            for title_, df_, widths in (("Visits", vdf[["Date", "Patient", "EMR", "Company", "Doctor", "Invoices", "Given", "Billed in HIS", "Actual", "Difference"]],
                                         [12, 26, 12, 16, 24, 16, 70, 14, 12, 12]),
                                        ("Lines", ldf, [12, 26, 12, 16, 24, 10, 12, 20, 40, 6, 14, 12, 12]),
                                        ("By doctor", _bd.round(2), [26, 10, 14, 12, 12])):
                ws_ = wb_.active if title_ == "Visits" else wb_.create_sheet(title_)
                ws_.title = title_
                ws_.append([f"EMC cash patients · {_pick} · {_period}"])
                ws_["A1"].font = Font(bold=True, size=13)
                ws_.append(["Actual = consultation 36 · medicines at non-Daman insurer price (no discount) · labs billed at 0 at Daman price · procedures at standard price"])
                ws_.append(list(df_.columns))
                for j_ in range(1, len(df_.columns) + 1):
                    x_ = ws_.cell(row=3, column=j_)
                    x_.font, x_.fill = hf, hb
                for row_ in df_.itertuples(index=False):
                    ws_.append(list(row_))
                tot = ["Total"] + [""] * (len(df_.columns) - 1)
                for j_, col_ in enumerate(df_.columns):
                    if col_ in ("Billed in HIS", "Actual", "Difference", "Patients"):
                        tot[j_] = round(float(df_[col_].sum()), 2)
                ws_.append(tot)
                for x_ in ws_[ws_.max_row]:
                    x_.font = Font(bold=True)
                for j_, w_ in enumerate(widths, start=1):
                    ws_.column_dimensions[chr(64 + j_)].width = w_
                for r_ in ws_.iter_rows(min_row=4):
                    for x_ in r_:
                        if isinstance(x_.value, float):
                            x_.number_format = "#,##0.00"
                        if title_ == "Visits" and x_.column == 7:
                            x_.alignment = Alignment(wrap_text=True, vertical="top")
                ws_.freeze_panes = "A4"
            import io as _io
            b_ = _io.BytesIO()
            wb_.save(b_)
            return b_.getvalue()
        st.download_button("Download Excel", cash_xlsx(), file_name=f"EMC_Cash_{_pick.replace(' ', '_')}_{_period.replace(' ', '_')}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="cash_dl")
    if _others:
        _ot = sorted(_others.items(), key=lambda kv: -len(kv[1]["keys"]))
        st.markdown('<div class="sec">Other cash companies (not included above)</div><div class="note">'
                    + " · ".join(f'<b>{E(k)}</b> {len(o["keys"])} patients (HIS {o["his"]:,.0f})' for k, o in _ot)
                    + '</div>', unsafe_allow_html=True)
