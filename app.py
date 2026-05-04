"""
app.py — GST Reconciliation Web App
Shree Surveyors & Loss Accessors

Run: streamlit run app.py
"""

import json
import io
import time
from datetime import datetime
from typing import Optional

import pandas as pd
import streamlit as st

from config import INSURER_NAMES, INSURER_CONFIGS
from main_pipeline import run_reconciliation
from exception_handler import to_display_df, exceptions_to_excel, get_exceptions

# ---------------------------------------------------------------------------
# Page config & global CSS
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="GST Reconciliation — Shree Surveyors",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  /* ── Google Fonts ─────────────────────────────────────────── */
  @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500;600&display=swap');

  /* ── Root palette ─────────────────────────────────────────── */
  :root {
    --bg:          #0D0F14;
    --surface:     #151820;
    --surface2:    #1C2030;
    --border:      #252A3A;
    --accent:      #4F8EF7;
    --accent2:     #7B61FF;
    --success:     #34D399;
    --warning:     #FBBF24;
    --danger:      #F87171;
    --text:        #E8EAF0;
    --muted:       #7A8099;
    --serif:       'DM Serif Display', Georgia, serif;
    --sans:        'DM Sans', system-ui, sans-serif;
    --mono:        'DM Mono', 'Courier New', monospace;
  }

  /* ── Global overrides ─────────────────────────────────────── */
  html, body, [class*="css"] {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: var(--sans) !important;
  }

  /* Main content area */
  .block-container { padding: 2rem 2.5rem 4rem !important; max-width: 1400px; }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
  }
  section[data-testid="stSidebar"] * { color: var(--text) !important; }

  /* Inputs */
  .stSelectbox > div > div,
  .stTextInput > div > div > input,
  .stTextArea > div > div > textarea {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
    font-family: var(--sans) !important;
  }

  /* File uploader */
  .stFileUploader {
    background: var(--surface2) !important;
    border: 2px dashed var(--border) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
  }
  .stFileUploader:hover { border-color: var(--accent) !important; }

  /* Buttons */
  .stButton > button {
    background: linear-gradient(135deg, var(--accent), var(--accent2)) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: var(--sans) !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    padding: 0.6rem 2rem !important;
    letter-spacing: 0.02em;
    transition: opacity 0.2s ease !important;
    cursor: pointer !important;
    width: 100%;
  }
  .stButton > button:hover { opacity: 0.88 !important; }
  .stButton > button[disabled] { opacity: 0.4 !important; }

  /* Metric cards */
  [data-testid="metric-container"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 1.2rem !important;
  }
  [data-testid="metric-container"] label { color: var(--muted) !important; font-size: 0.75rem !important; letter-spacing: 0.1em; text-transform: uppercase; }
  [data-testid="metric-container"] [data-testid="stMetricValue"] { font-family: var(--mono) !important; font-size: 2rem !important; color: var(--text) !important; }

  /* DataFrames / tables */
  .stDataFrame { border-radius: 10px !important; overflow: hidden !important; }
  .stDataFrame thead tr th {
    background: var(--surface2) !important;
    color: var(--muted) !important;
    font-size: 0.7rem !important;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    border-bottom: 1px solid var(--border) !important;
  }
  .stDataFrame tbody tr { background: var(--surface) !important; }
  .stDataFrame tbody tr:hover { background: var(--surface2) !important; }

  /* Expander */
  .streamlit-expanderHeader {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
  }
  .streamlit-expanderContent { background: var(--surface) !important; border: 1px solid var(--border) !important; border-top: none !important; }

  /* Progress bar */
  .stProgress > div > div { background: linear-gradient(90deg, var(--accent), var(--accent2)) !important; border-radius: 99px !important; }

  /* Tab styling */
  .stTabs [data-baseweb="tab-list"] { background: var(--surface) !important; border-radius: 10px !important; padding: 4px !important; gap: 4px; }
  .stTabs [data-baseweb="tab"] { background: transparent !important; color: var(--muted) !important; border-radius: 7px !important; font-weight: 500 !important; }
  .stTabs [aria-selected="true"] { background: var(--surface2) !important; color: var(--text) !important; }

  /* Alerts */
  .stSuccess { background: rgba(52,211,153,.12) !important; border-left: 4px solid var(--success) !important; border-radius: 8px; }
  .stWarning { background: rgba(251,191,36,.1) !important; border-left: 4px solid var(--warning) !important; border-radius: 8px; }
  .stError   { background: rgba(248,113,113,.1) !important; border-left: 4px solid var(--danger) !important; border-radius: 8px; }
  .stInfo    { background: rgba(79,142,247,.1) !important; border-left: 4px solid var(--accent) !important; border-radius: 8px; }

  /* Divider */
  hr { border-color: var(--border) !important; }

  /* Checkbox */
  .stCheckbox label { color: var(--text) !important; }

  /* Password input */
  input[type="password"] { font-family: var(--mono) !important; letter-spacing: 0.1em; }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: var(--bg); }
  ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 99px; }

  /* Hide Streamlit default elements */
  #MainMenu, footer, header { visibility: hidden; }
  .stDeployButton { display: none; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Custom Components
# ---------------------------------------------------------------------------

def card(title: str, value: str, color: str = "#4F8EF7", subtitle: str = ""):
    st.markdown(f"""
    <div style="
      background: #151820;
      border: 1px solid #252A3A;
      border-top: 3px solid {color};
      border-radius: 12px;
      padding: 1.2rem 1.4rem;
      height: 100%;
    ">
      <div style="color:#7A8099;font-size:0.7rem;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:.4rem;font-family:'DM Sans',sans-serif">
        {title}
      </div>
      <div style="color:#E8EAF0;font-size:2rem;font-weight:600;font-family:'DM Mono',monospace;line-height:1">
        {value}
      </div>
      {f'<div style="color:#7A8099;font-size:0.78rem;margin-top:.3rem">{subtitle}</div>' if subtitle else ''}
    </div>""", unsafe_allow_html=True)


def header():
    st.markdown("""
    <div style="margin-bottom:2rem">
      <div style="display:flex;align-items:baseline;gap:.75rem;margin-bottom:.25rem">
        <span style="font-family:'DM Serif Display',serif;font-size:2rem;color:#E8EAF0;letter-spacing:-.01em">
          GST Reconciliation
        </span>
        <span style="font-size:.8rem;background:rgba(79,142,247,.15);color:#4F8EF7;padding:.15rem .6rem;border-radius:99px;font-weight:500;letter-spacing:.04em">
          BETA
        </span>
      </div>
      <div style="color:#7A8099;font-size:.875rem;font-family:'DM Sans',sans-serif">
        Shree Surveyors &amp; Loss Accessors &nbsp;·&nbsp; FY 2025-26
      </div>
      <div style="height:1px;background:linear-gradient(90deg,#252A3A,transparent);margin-top:1rem"></div>
    </div>
    """, unsafe_allow_html=True)


def status_badge(status: str) -> str:
    badges = {
        "✅ Success":           ("<span style='background:rgba(52,211,153,.15);color:#34D399;padding:.15rem .55rem;border-radius:6px;font-size:.75rem;font-weight:600'>✅ Success</span>"),
        "📭 Email Not Found":   ("<span style='background:rgba(248,113,113,.12);color:#F87171;padding:.15rem .55rem;border-radius:6px;font-size:.75rem;font-weight:600'>📭 No Email</span>"),
        "🔍 Invoice Not Found": ("<span style='background:rgba(248,113,113,.12);color:#F87171;padding:.15rem .55rem;border-radius:6px;font-size:.75rem;font-weight:600'>🔍 No Invoice</span>"),
        "⚠️ Ambiguous Match":   ("<span style='background:rgba(251,191,36,.12);color:#FBBF24;padding:.15rem .55rem;border-radius:6px;font-size:.75rem;font-weight:600'>⚠️ Ambiguous</span>"),
    }
    for k, v in badges.items():
        if k in status:
            return v
    return f"<span style='color:#7A8099'>{status}</span>"


# ---------------------------------------------------------------------------
# Sidebar — Configuration
# ---------------------------------------------------------------------------

def sidebar():
    with st.sidebar:
        st.markdown("""
        <div style="padding:.5rem 0 1.5rem">
          <div style="font-family:'DM Serif Display',serif;font-size:1.35rem;color:#E8EAF0;margin-bottom:.2rem">⚙️ Configuration</div>
          <div style="height:1px;background:#252A3A;margin-top:.75rem"></div>
        </div>""", unsafe_allow_html=True)

        # ── Google Sheets Service Account ──────────────────────────────────
        st.markdown("**Google Sheets**", help="Upload your Service Account JSON to authenticate with Google Sheets.")
        sa_file = st.file_uploader(
            "Service Account JSON",
            type=["json"],
            key="sa_file",
            label_visibility="collapsed",
        )
        sa_info = None
        if sa_file:
            try:
                sa_info = json.loads(sa_file.read())
                st.success("✓ Service account loaded", icon="🔑")
            except Exception as e:
                st.error(f"Invalid JSON: {e}")

        st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)

        # ── Sales Sheet ID ─────────────────────────────────────────────────
        st.markdown("**Sales Sheet ID**", help="The Google Sheet ID from the URL of your Sales Sheet (the long alphanumeric string between /d/ and /edit).")
        sales_sheet_id = st.text_input(
            "Sales Sheet ID",
            placeholder="1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms",
            label_visibility="collapsed",
            key="sales_sheet_id",
        )

        st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)
        st.markdown("<div style='height:1px;background:#252A3A'></div>", unsafe_allow_html=True)
        st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)

        # ── Email Credentials ──────────────────────────────────────────────
        st.markdown("**Gmail (for Email Matching)**", help="Optional. Used to search payment advice emails. Use a Gmail App Password (not your account password).")
        use_email = st.checkbox("Enable email matching", value=False, key="use_email")
        gmail_user = ""
        gmail_pass = ""
        if use_email:
            gmail_user = st.text_input("Gmail address", placeholder="advicesIN@sc.com", key="gmail_user")
            gmail_pass = st.text_input("App password", type="password", key="gmail_pass",
                                       help="Generate at myaccount.google.com → Security → App Passwords")

        st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)
        st.markdown("<div style='height:1px;background:#252A3A'></div>", unsafe_allow_html=True)
        st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)

        # ── Local Tracker Fallback ─────────────────────────────────────────
        st.markdown("**Claims Tracker (local fallback)**", help="Optional. Upload the Claims Tracker file if Google Sheets is not accessible. Supports .xlsx, .xls, and .csv.")
        tracker_file = st.file_uploader(
            "Claims Tracker (.xlsx / .csv)",
            type=["xlsx", "xls", "csv"],
            key="tracker_file",
            label_visibility="collapsed",
        )

        st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)
        st.markdown("<div style='height:1px;background:#252A3A'></div>", unsafe_allow_html=True)
        st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)

        # ── Options ────────────────────────────────────────────────────────
        st.markdown("**Options**")
        dry_run = st.checkbox(
            "Dry run (preview only)",
            value=True,
            key="dry_run",
            help="When enabled, results are shown but nothing is written to Google Sheets.",
        )
        if dry_run:
            st.info("🔒 Dry run ON — no data will be written to Sheets.", icon="ℹ️")

        st.markdown("""
        <div style='margin-top:auto;padding-top:2rem;color:#3A4060;font-size:.7rem;text-align:center'>
          Shree Surveyors & Loss Accessors<br>GST Recon v1.0
        </div>""", unsafe_allow_html=True)

    return {
        "sa_info":       sa_info,
        "sales_sheet_id": sales_sheet_id,
        "use_email":     use_email,
        "gmail_user":    gmail_user,
        "gmail_pass":    gmail_pass,
        "tracker_file":  tracker_file,
        "dry_run":       dry_run,
    }


# ---------------------------------------------------------------------------
# Results Display
# ---------------------------------------------------------------------------

def show_results(reconciled: list, insurer_name: str, dry_run: bool):
    total     = len(reconciled)
    successes = sum(1 for r in reconciled if r["status"] == "SUCCESS")
    exceptions= total - successes
    total_amt = sum(r["amount"] for r in reconciled)
    matched_amt = sum(r["amount"] for r in reconciled if r["status"] == "SUCCESS")

    st.markdown("### 📊 Summary")
    c1, c2, c3, c4 = st.columns(4)
    with c1: card("Total Transactions", str(total), "#4F8EF7")
    with c2: card("Matched", str(successes), "#34D399", f"₹{matched_amt:,.2f}")
    with c3: card("Exceptions", str(exceptions), "#F87171" if exceptions else "#34D399")
    with c4: card("Total Amount", f"₹{total_amt:,.2f}", "#7B61FF")

    st.markdown("<div style='margin:1.5rem 0'></div>", unsafe_allow_html=True)

    # Status message
    if exceptions == 0:
        st.success(
            f"✅ All {total} transactions matched successfully!"
            + (" (dry run — nothing written to Sheets)" if dry_run else " Written to Sales Sheet."),
            icon="✅"
        )
    else:
        if successes > 0 and not dry_run:
            st.success(f"✅ {successes} transactions written to Sales Sheet.", icon="✅")
        if exceptions > 0:
            st.warning(
                f"⚠️ {exceptions} transaction{'s' if exceptions > 1 else ''} require manual review. "
                "See the Exceptions tab below.",
                icon="⚠️"
            )

    st.markdown("---")

    # ── Tabs ────────────────────────────────────────────────────────────
    tab_all, tab_success, tab_exc = st.tabs([
        f"📋 All Transactions ({total})",
        f"✅ Matched ({successes})",
        f"⚠️ Exceptions ({exceptions})",
    ])

    display_df = to_display_df(reconciled)

    with tab_all:
        _render_table(display_df)

    with tab_success:
        success_df = display_df[display_df["Status"].str.contains("✅")]
        if success_df.empty:
            st.info("No successfully matched transactions.")
        else:
            _render_table(success_df)

    with tab_exc:
        exc_df = display_df[~display_df["Status"].str.contains("✅")]
        if exc_df.empty:
            st.success("🎉 No exceptions — all transactions matched!")
        else:
            _render_table(exc_df)

            # Download button
            excel_bytes = exceptions_to_excel(reconciled, insurer_name)
            if excel_bytes:
                st.markdown("<div style='margin-top:1rem'></div>", unsafe_allow_html=True)
                st.download_button(
                    label="⬇️  Download Exception Report (.xlsx)",
                    data=excel_bytes,
                    file_name=f"exceptions_{insurer_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )


def _render_table(df: pd.DataFrame):
    """Render a styled DataFrame with HTML status badges."""
    # Apply badge HTML to Status column
    def style_row(row):
        if "✅" in str(row.get("Status", "")):
            return ["background: rgba(52,211,153,.05)"] * len(row)
        elif "⚠️" in str(row.get("Status", "")):
            return ["background: rgba(251,191,36,.05)"] * len(row)
        else:
            return ["background: rgba(248,113,113,.05)"] * len(row)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=min(400, 55 + len(df) * 38),
        column_config={
            "Amount (₹)":  st.column_config.TextColumn("Amount (₹)", width="small"),
            "Invoice No.": st.column_config.TextColumn("Invoice No.", width="medium"),
            "Status":      st.column_config.TextColumn("Status", width="medium"),
            "Note":        st.column_config.TextColumn("Note", width="large"),
            "Action":      st.column_config.TextColumn("Action Required", width="large"),
        },
    )


# ---------------------------------------------------------------------------
# Main App
# ---------------------------------------------------------------------------

def main():
    header()
    cfg = sidebar()

    # ── Main Panel ─────────────────────────────────────────────────────────
    col_left, col_right = st.columns([1.1, 1], gap="large")

    with col_left:
        st.markdown("### 📁 Bank Statement")
        bank_file = st.file_uploader(
            "Upload Bank Statement",
            type=["xlsx", "xls", "csv"],
            key="bank_file",
            label_visibility="collapsed",
            help="Upload your bank statement — .xls, .xlsx, or .csv. CSV files from any bank are supported as long as columns are labelled (Date, Narration/Description, Credit/Deposit).",
        )
        if bank_file:
            st.success(f"✓ {bank_file.name}  ({bank_file.size / 1024:.1f} KB)", icon="📄")

    with col_right:
        st.markdown("### 🏢 Insurance Company")
        insurer_name = st.selectbox(
            "Select insurer",
            options=INSURER_NAMES,
            key="insurer",
            label_visibility="collapsed",
            format_func=lambda x: f"{x}  —  {INSURER_CONFIGS[x]['invoice_prefix']}…",
        )
        if insurer_name:
            cfg_i = INSURER_CONFIGS[insurer_name]
            st.markdown(f"""
            <div style='background:#1C2030;border:1px solid #252A3A;border-radius:8px;padding:.8rem 1rem;margin-top:.25rem;font-size:.8rem;color:#7A8099;font-family:"DM Mono",monospace'>
              <span style='color:#4F8EF7'>Tracker sheet:</span> {cfg_i['tracker_sheet']} &nbsp;·&nbsp;
              <span style='color:#4F8EF7'>Invoice prefix:</span> {cfg_i['invoice_prefix']} &nbsp;·&nbsp;
              <span style='color:#4F8EF7'>Keywords:</span> {", ".join(cfg_i['keywords'][:2])}
            </div>""", unsafe_allow_html=True)

    st.markdown("<div style='margin:.75rem 0'></div>", unsafe_allow_html=True)

    # ── Run button ─────────────────────────────────────────────────────────
    run_col, _ = st.columns([1, 2])
    with run_col:
        run_btn = st.button(
            "▶  Run Reconciliation",
            key="run_btn",
            disabled=not bank_file,
            use_container_width=True,
        )

    if not bank_file:
        st.markdown("""
        <div style='text-align:center;padding:3rem 0;color:#3A4060'>
          <div style='font-size:3rem;margin-bottom:.5rem'>📂</div>
          <div style='font-family:"DM Serif Display",serif;font-size:1.2rem;color:#4A5080'>Upload a bank statement to get started</div>
          <div style='font-size:.8rem;margin-top:.4rem'>Supported: .xls, .xlsx (any bank), .csv (with labelled headers)</div>
        </div>""", unsafe_allow_html=True)
        return

    if run_btn:
        # Validate prerequisites
        errors = []
        if not cfg["sa_info"] and not cfg["tracker_file"]:
            errors.append("Provide either a **Service Account JSON** (sidebar) for Google Sheets, or a **local Claims Tracker** Excel file.")
        if errors:
            for e in errors:
                st.error(e, icon="❌")
            return

        # Build Sheets client
        gsheets_client = None
        if cfg["sa_info"]:
            try:
                from sheets_client import build_client
                gsheets_client = build_client(cfg["sa_info"])
            except Exception as e:
                st.warning(f"⚠️ Google Sheets auth failed: {e}. Invoice matching will use local tracker only.", icon="⚠️")

        # Save local tracker to temp file if provided
        tracker_excel_path = ""
        if cfg["tracker_file"]:
            import tempfile, os
            fname = cfg["tracker_file"].name.lower()
            if fname.endswith(".csv"):
                suffix = ".csv"
            elif fname.endswith(".xlsx"):
                suffix = ".xlsx"
            else:
                suffix = ".xls"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(cfg["tracker_file"].read())
                tracker_excel_path = tmp.name

        st.markdown("---")
        st.markdown("### ⚙️ Running Reconciliation…")
        progress_bar = st.progress(0)
        status_text  = st.empty()

        def progress_cb(pct: float, msg: str):
            progress_bar.progress(pct)
            status_text.markdown(
                f"<div style='color:#7A8099;font-size:.85rem;font-family:\"DM Mono\",monospace'>{msg}</div>",
                unsafe_allow_html=True
            )

        try:
            reconciled = run_reconciliation(
                bank_file_obj      = bank_file,
                bank_filename      = bank_file.name,
                insurer_name       = insurer_name,
                gsheets_client     = gsheets_client,
                sales_sheet_id     = cfg["sales_sheet_id"],
                gmail_user         = cfg["gmail_user"] if cfg["use_email"] else "",
                gmail_password     = cfg["gmail_pass"] if cfg["use_email"] else "",
                skip_email         = not cfg["use_email"],
                tracker_excel_path = tracker_excel_path,
                dry_run            = cfg["dry_run"],
                progress_cb        = progress_cb,
            )
        except Exception as e:
            progress_bar.empty()
            status_text.empty()
            st.error(f"❌ Pipeline error: {e}", icon="❌")
            st.exception(e)
            return

        progress_bar.empty()
        status_text.empty()

        if not reconciled:
            st.warning(
                f"⚠️ No credit transactions found for **{insurer_name}** in the uploaded file. "
                "Check that the correct insurer is selected and the bank statement covers the expected period.",
                icon="⚠️"
            )
            return

        st.session_state["reconciled"]    = reconciled
        st.session_state["insurer_name"]  = insurer_name
        st.session_state["dry_run"]       = cfg["dry_run"]

    # ── Show results (persists across reruns) ──────────────────────────────
    if "reconciled" in st.session_state:
        st.markdown("---")
        show_results(
            st.session_state["reconciled"],
            st.session_state["insurer_name"],
            st.session_state["dry_run"],
        )


if __name__ == "__main__":
    main()
