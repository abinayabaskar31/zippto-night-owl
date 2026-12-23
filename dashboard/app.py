"""
Zippto Night Owl — Interactive Executive Dashboard (M5 + Bonus Chat)
Run locally:  streamlit run dashboard/app.py
Deploy free:  Streamlit Community Cloud (main file: dashboard/app.py)
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl | Analytics Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Constants (from cost_sheet.json)
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent / "data"
GROSS_MARGIN_RATE = 0.22
PACKAGING_COST = 7.0
NIGHT_STORE_COST = 2300.0
LAUNCH_WEEK = 9

HOUR_BAND_ORDER = [
    "00-01 (Early Night)",
    "02-03 (Late Night)",
    "06-11 (Morning)",
    "12-16 (Afternoon)",
    "17-21 (Evening Peak)",
    "22-23 (Late Evening)",
]

# Subtle custom CSS for polished KPI cards
st.markdown(
    """
    <style>
      .stMetric {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 12px 14px;
      }
      div[data-testid="stMetricValue"] {
        font-size: 1.45rem;
      }
      .block-container {
        padding-top: 1.4rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def map_hour_band(h: int) -> str:
    if h in (0, 1):
        return "00-01 (Early Night)"
    if h in (2, 3):
        return "02-03 (Late Night)"
    if 6 <= h <= 11:
        return "06-11 (Morning)"
    if 12 <= h <= 16:
        return "12-16 (Afternoon)"
    if 17 <= h <= 21:
        return "17-21 (Evening Peak)"
    return "22-23 (Late Evening)"


@st.cache_data(show_spinner="Loading cleaned Zippto dataset...")
def load_data():
    df = pd.read_csv(DATA_DIR / "delivered_orders.csv.gz")
    df["hour_band"] = df["hour_ist"].map(map_hour_band)
    df["var_cm"] = (
        GROSS_MARGIN_RATE * (df["gmv"] - df["discount"])
        + df["delivery_fee"]
        - df["rider_cost_per_order"]
        - PACKAGING_COST
    )
    df["order_date"] = pd.to_datetime(df["order_date_ist"])

    stores = pd.read_csv(DATA_DIR / "stores.csv")
    exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv.gz")

    tables = {}
    for fn in [
        "m4_weekly_novelty.csv",
        "m4_experiment_metrics.csv",
        "m4_balance_checks.csv",
        "m4_city_heterogeneity.csv",
        "m3_12_questions.csv",
        "m1_data_quality_audit.csv",
        "bonus_4wk_daily_forecast.csv",
        "bonus_4wk_weekly_forecast.csv",
        "bonus_day_halo_stratified.csv",
    ]:
        p = DATA_DIR / fn
        if p.exists():
            tables[fn.replace(".csv", "")] = pd.read_csv(p)
    return df, stores, exp, tables


def compute_night_store_cost(
    sel_cities: list[str],
    sel_weeks: tuple[int, int],
    sel_bands: list[str],
    sel_groups: list[str],
    stores: pd.DataFrame,
    night_order_share_in_group: float = 1.0,
) -> float:
    """
    Exact night store fixed cost for the selected slice:
      - Only applies to post-launch weeks (>= Week 9) and night-enabled stores in selected cities.
      - Scales by fraction of night hours selected (0, 0.5, or 1.0 for 00-01 / 02-03 bands).
      - When filtering to a single experiment group, allocates fixed cost in proportion to that group's night order share.
    """
    w_lo = max(LAUNCH_WEEK, sel_weeks[0])
    w_hi = sel_weeks[1]
    if w_lo > w_hi:
        return 0.0
    n_nights = (w_hi - w_lo + 1) * 7
    night_bands_selected = sum(1 for b in ["00-01 (Early Night)", "02-03 (Late Night)"] if b in sel_bands)
    if night_bands_selected == 0:
        return 0.0
    hour_frac = night_bands_selected / 2.0  # 2 hrs each -> 0.5 or 1.0
    n_stores = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(sel_cities))].shape[0])
    base_cost = n_stores * n_nights * NIGHT_STORE_COST * hour_frac
    return base_cost * night_order_share_in_group


def fmt_inr(val: float) -> str:
    sign = "−" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return f"{sign}₹{av:,.0f}"


def answer_question(query: str, filtered: pd.DataFrame, full_df: pd.DataFrame, stores: pd.DataFrame, tables: dict) -> str:
    """Deterministic, safe natural-language Q&A engine over real cleaned data (no API key needed)."""
    q = query.strip().lower()
    post = full_df[full_df["since_launch"] == True]
    night = post[post["is_night"] == True]
    day = post[post["is_night"] == False]

    # Helper: city detector
    matched_city = next((c for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"] if c.lower() in q), None)
    if "bangalore" in q or "blr" in q:
        matched_city = "Bengaluru"
    elif "bombay" in q:
        matched_city = "Mumbai"
    elif "gurgaon" in q:
        matched_city = "Gurugram"
    elif "hyd" in q:
        matched_city = "Hyderabad"

    if any(k in q for k in ["duplicate", "utc", "clean", "quality", "test order", "bug"]):
        return (
            "**M1 Data Quality Summary (Raw: 340,249 rows → Clean Delivered: 316,981 rows)**\n"
            "- **Duplicates removed:** **3,702** `order_id` rows *(naive `drop_duplicates()` catches only 1,133; city + UTC→IST reveals all 3,702 with 0 conflicts)*.\n"
            "- **UTC rows (`legacy_pos`):** **102,224** raw rows (30.04%), converted to IST (+05:30), flipping 17,710 rows across the midnight window.\n"
            "- **City spelling fixes:** 102,359 raw rows standardized from 13 variants → 4 cities.\n"
            "- **QA test orders removed:** 900 unique (917 raw, all `C_TEST_QA`).\n"
            "- **Refund `-R` rows separated:** 10,005 unique, joined to parent order timestamp (preventing 4,303 wrong day/night attributions)."
        )

    if any(k in q for k in ["novelty", "experiment", "a/b", "ab test", "free delivery", "lift", "control", "srm"]):
        return (
            "**M4 Experiment Readout (`free_delivery` vs `control`, Weeks 9–16)**\n"
            "- **SRM check:** 21,098 vs 20,902 (`χ² = 0.915, p = 0.339`) — **PASS**.\n"
            "- **Headline lift (Q12):** Night orders/user = **0.7467** vs **0.6501** (**+14.85%**, `p < 0.0001`).\n"
            "- **Conversion vs frequency:** Conversion is flat (`21.53%` vs `21.18%`, `p = 0.377`); lift came from frequency (`+12.97%`).\n"
            "- **Margin impact:** Variable CM/user **fell −₹12.48 (−30.96%, p < 0.0001)** → **−₹263,248** lost across 21,098 treated users.\n"
            "- **Novelty decay:** Lift collapsed from **+36.6% (W9)** → **−0.03% (W16, p = 0.994)** (DiD decay `p < 0.0001`).\n"
            "- **Recommendation:** **End free night delivery immediately.**"
        )

    if any(k in q for k in ["forecast", "next 4", "future", "week 17", "w17", "predict"]):
        fc = tables.get("bonus_4wk_weekly_forecast")
        if fc is not None:
            tot = fc["forecast_orders"].sum()
            sq = fc["est_cm_status_quo"].sum()
            end_fd = fc["est_cm_end_free_delivery"].sum()
            return (
                f"**4-Week Night Demand Forecast (Weeks 17–20: 23 Nov – 20 Dec 2026)**\n"
                f"- **Model:** Steady-state Day-of-Week OLS (W11–W16), holdout backtest MAPE = **3.70%**.\n"
                f"- **Forecast orders:** **~3,605/week** (95% PI: `3,489 – 3,721`), **{tot:,.0f} total** over 4 weeks.\n"
                f"- **Est. 4-week CM (status quo):** **{fmt_inr(sq)}**.\n"
                f"- **Est. 4-week CM (end free delivery):** **{fmt_inr(end_fd)}** → saves **{fmt_inr(end_fd - sq)}** every 4 weeks (~₹24.9L/year)."
            )

    if any(k in q for k in ["halo", "day too", "spillover", "habit"]):
        return (
            "**Bonus 1: Day Halo Check — Do Night Users Order More During the Day?**\n"
            "- **No.** Naive post-launch gap: `+0.002` day orders/user (`p = 0.960`).\n"
            "- Pre-launch baseline gap: `+0.055` (`p = 0.130`).\n"
            "- **DiD (Post − Pre):** `−0.053` (`p = 0.089`, n.s.).\n"
            "- Matched across all 5 pre-launch activity buckets (`0`, `1–2`, `3–5`, `6–10`, `11+`): all `p > 0.08`."
        )

    if any(k in q for k in ["store", "breakeven", "profitable", "best store", "worst store"]):
        sn = night.groupby(["store_id", "city"], as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"))
        sn["ord_per_night"] = sn["orders"] / 56.0
        sn["cm_per_ord"] = (sn["var_cm"] - 56 * NIGHT_STORE_COST) / sn["orders"]
        sn = sn.sort_values("cm_per_ord", ascending=False)
        best = sn.iloc[0]
        worst = sn.iloc[-1]
        n_prof = int((sn["cm_per_ord"] >= 0).sum())
        return (
            f"**Store-Level Night Profitability (16 night-enabled stores, 56 nights)**\n"
            f"- **Profitable stores:** **{n_prof} / 16** (network breakeven = **47.2 orders/store-night**).\n"
            f"- **Best store:** `{best['store_id']}` ({best['city']}) — **{best['ord_per_night']:.1f}/night**, CM **₹{best['cm_per_ord']:+.2f}/order**.\n"
            f"- **Worst store:** `{worst['store_id']}` ({worst['city']}) — **{worst['ord_per_night']:.1f}/night**, CM **₹{worst['cm_per_ord']:+.2f}/order**."
        )

    if any(k in q for k in ["hour", "midnight", "3 am", "2 am", "03", "trim", "cut hour"]):
        hr = night.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"))
        hr["cm_per_ord"] = (hr["var_cm"] - (16 * 56 * NIGHT_STORE_COST / 4.0)) / hr["orders"]
        lines = ["**Night Margin by Hour (IST, fixed store cost split evenly at ₹575/store-hour):**"]
        for _, r in hr.iterrows():
            lines.append(f"- `{int(r['hour_ist']):02d}:00–{int(r['hour_ist'])+1:02d}:00`: **{int(r['orders']):,} orders**, CM **₹{r['cm_per_ord']:+.2f}/order**")
        return "\n".join(lines)

    if matched_city and any(k in q for k in ["margin", "cm", "loss", "profit", "night", "gmv", "order", "aov", "refund", "on-time", "on time"]):
        cn = night[night["city"] == matched_city]
        cd = post[(post["city"] == matched_city) & (post["is_night"] == False)]
        ncm = (cn["var_cm"].sum() - 4 * 56 * NIGHT_STORE_COST) / len(cn)
        tot_gmv = (post[post["city"] == matched_city]["gmv"] - post[post["city"] == matched_city]["refund_amount"]).sum()
        return (
            f"**{matched_city} Snapshot (Since Launch: Weeks 9–16)**\n"
            f"- **Total Net GMV:** {fmt_inr(tot_gmv)} ({len(cn) + len(cd):,} delivered orders)\n"
            f"- **Night orders:** {len(cn):,} (**{len(cn)/224:.1f} orders/store-night**)\n"
            f"- **Night AOV:** ₹{cn['gmv'].mean():,.2f} · **On-time:** {100*cn['is_on_time'].mean():.2f}% · **Refund rate:** {100*cn['refund_amount'].sum()/cn['gmv'].sum():.2f}%\n"
            f"- **Night CM/order:** **₹{ncm:+.2f}** (Total: {fmt_inr(ncm * len(cn))})\n"
            f"- **Day CM/order:** **₹{cd['var_cm'].mean():+.2f}**"
        )

    if any(k in q for k in ["worst city", "most negative", "q7", "cities", "rank"]):
        rows = []
        for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
            cn = night[night["city"] == city]
            cm_ord = (cn["var_cm"].sum() - 4 * 56 * NIGHT_STORE_COST) / len(cn)
            net_gmv = (post[post["city"] == city]["gmv"] - post[post["city"] == city]["refund_amount"]).sum()
            rows.append((city, len(cn), len(cn) / 224.0, cm_ord, net_gmv))
        rows.sort(key=lambda x: x[3])
        lines = ["**Cities Ranked by Night CM/Order (Worst → Best, Since Launch):**"]
        for c, n_o, opn, cm_o, ng in rows:
            lines.append(f"- **{c}:** **₹{cm_o:+.2f}/night order** ({n_o:,} orders, {opn:.1f}/store-night) · Total Net GMV: {fmt_inr(ng)}")
        return "\n".join(lines)

    if any(k in q for k in ["repeat", "q8", "retention"]):
        rep_n = night.groupby("customer_id").size()
        rep_f = filtered.groupby("customer_id").size() if len(filtered) > 0 else pd.Series(dtype=int)
        return (
            f"**Repeat Rate Summary**\n"
            f"- **Post-launch Night Repeat Rate (Q8):** **{100 * (rep_n >= 2).mean():.2f}%** ({int((rep_n >= 2).sum()):,} / {len(rep_n):,} night buyers placed 2+ orders).\n"
            f"- **Current filtered slice repeat rate:** **{100 * (rep_f >= 2).mean():.2f}%**." if len(rep_f) > 0 else
            f"**Post-launch Night Repeat Rate (Q8):** **{100 * (rep_n >= 2).mean():.2f}%** ({int((rep_n >= 2).sum()):,} / {len(rep_n):,} night buyers)."
        )

    if any(k in q for k in ["decision", "recommend", "cfo", "memo", "what should"]):
        return (
            "**CFO Decision Recommendation: Keep Night Owl — Don't Kill It, Fix It!**\n"
            "1. **End free night delivery immediately** (lift collapsed to 0% by W16; saves ~₹1.9L/4 wks).\n"
            "2. **Trim 02:00–04:00 IST hours** (or pilot 00:00–02:00 where 00–01 AM is already profitable at +₹6.90/order).\n"
            "3. **Consolidate Hyderabad & Gurugram** from 4 → 2 night stores each to lift density toward 47.2 orders/store-night breakeven.\n"
            "*Combined, these levers flip Night Owl from −₹6.3L/8 wks to approximately **breakeven/margin-positive**.*"
        )

    # Default fallback: summarize the currently filtered dashboard slice!
    if len(filtered) == 0:
        return "No orders match the current filters. Try widening the sidebar filters or ask about **cities, hours, stores, experiment, novelty, forecast, repeat rate, data quality, or CFO recommendation**."
    n_ord = len(filtered)
    net_gmv = (filtered["gmv"] - filtered["refund_amount"]).sum()
    rep_f = filtered.groupby("customer_id").size()
    return (
        f"**Current Filtered Slice Summary** *(try asking about: cities, worst store, hours, experiment, novelty, forecast, day halo, data quality, or CFO recommendation)*\n"
        f"- **Orders:** {n_ord:,} · **Net GMV:** {fmt_inr(net_gmv)} · **AOV:** ₹{filtered['gmv'].mean():,.2f}\n"
        f"- **Var CM/order (pre-store cost):** ₹{filtered['var_cm'].mean():+.2f}\n"
        f"- **On-time %:** {100 * filtered['is_on_time'].mean():.2f}% · **Repeat rate:** {100 * (rep_f >= 2).mean():.2f}% · **Refund rate:** {100 * filtered['refund_amount'].sum() / filtered['gmv'].sum():.2f}%"
    )


# ---------------------------------------------------------------------------
# Load data & sidebar filters
# ---------------------------------------------------------------------------
df, stores, exp, tables = load_data()

with st.sidebar:
    st.title("🦉 Zippto Night Owl")
    st.caption("Late-Night Unit Economics & Experiment Dashboard")
    st.markdown("---")

    period = st.radio(
        "Time period",
        ["Since Launch (W9–W16)", "All 16 Weeks (W1–W16)", "Pre-Launch (W1–W8)"],
        index=0,
    )
    if period == "Since Launch (W9–W16)":
        w_min, w_max = 9, 16
    elif period == "Pre-Launch (W1–W8)":
        w_min, w_max = 1, 8
    else:
        w_min, w_max = 1, 16

    sel_weeks = st.slider("Week range", min_value=w_min, max_value=w_max, value=(w_min, w_max))
    all_cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    sel_cities = st.multiselect("City", all_cities, default=all_cities)
    sel_bands = st.multiselect("Hour band (IST)", HOUR_BAND_ORDER, default=HOUR_BAND_ORDER)
    all_groups = ["free_delivery", "control"]
    sel_groups = st.multiselect("Experiment group", all_groups, default=all_groups)

    include_fixed = st.checkbox(
        "Include fixed night store cost (₹2,300/store-night)",
        value=True,
        help="Applies to post-launch night-enabled stores in selected cities/weeks/night-hours.",
    )
    st.markdown("---")
    st.caption("Dataset: 316,981 cleaned delivered orders (IST timestamps, deduped, test orders removed).")

# Filter dataset
mask = (
    df["week_num"].between(sel_weeks[0], sel_weeks[1])
    & df["city"].isin(sel_cities)
    & df["hour_band"].isin(sel_bands)
    & df["experiment_group"].isin(sel_groups)
)
fdf = df.loc[mask].copy()

st.title("Zippto Night Owl — Executive Analytics Dashboard")
st.caption(
    f"Showing **{len(fdf):,}** cleaned delivered orders · Weeks **W{sel_weeks[0]}–W{sel_weeks[1]}** · "
    f"Cities: **{', '.join(sel_cities) if sel_cities else 'None'}** · "
    f"Groups: **{', '.join(sel_groups) if sel_groups else 'None'}**"
)

if len(fdf) == 0:
    st.warning("No orders match the current filters. Please select at least one option in each filter.")
    st.stop()

# Compute exact fixed night store cost for current filter slice
if include_fixed:
    if len(sel_groups) == 1:
        # Pro-rate fixed cost strictly by that group's share of night orders in the matching city/week/hour window
        base_night = df[
            df["week_num"].between(sel_weeks[0], sel_weeks[1])
            & df["city"].isin(sel_cities)
            & df["hour_band"].isin(sel_bands)
            & (df["is_night"] == True)
        ]
        f_night_cnt = int(fdf["is_night"].sum())
        share = f_night_cnt / len(base_night) if len(base_night) > 0 else 0.0
    else:
        share = 1.0
    fixed_cost_total = compute_night_store_cost(sel_cities, sel_weeks, sel_bands, sel_groups, stores, share)
else:
    fixed_cost_total = 0.0

# Headline KPIs
total_orders = len(fdf)
gross_gmv = float(fdf["gmv"].sum())
total_refunds = float(fdf["refund_amount"].sum())
net_gmv = gross_gmv - total_refunds
refund_rate = 100.0 * total_refunds / gross_gmv if gross_gmv > 0 else 0.0
aov = float(fdf["gmv"].mean())
var_cm_total = float(fdf["var_cm"].sum())
cm_total = var_cm_total - fixed_cost_total
cm_per_order = cm_total / total_orders
var_cm_per_order = var_cm_total / total_orders
on_time_pct = 100.0 * float(fdf["is_on_time"].mean())
cust_counts = fdf.groupby("customer_id").size()
repeat_rate = 100.0 * float((cust_counts >= 2).mean())

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Delivered Orders", f"{total_orders:,}", f"{100 * fdf['is_night'].mean():.1f}% night share")
k2.metric("Net GMV", fmt_inr(net_gmv), f"{refund_rate:.2f}% refund rate", delta_color="off")
k3.metric("AOV (GMV)", f"₹{aov:,.2f}", f"Disc: ₹{fdf['discount'].mean():.1f}/ord", delta_color="off")
k4.metric(
    "Margin / Order (CM)",
    f"₹{cm_per_order:+,.2f}",
    f"Var CM: ₹{var_cm_per_order:+.2f} (total {fmt_inr(cm_total)})",
    delta_color="normal" if cm_per_order >= 0 else "inverse",
)
k5.metric("Repeat Rate (2+)", f"{repeat_rate:.2f}%", f"{len(cust_counts):,} customers", delta_color="off")
k6.metric("On-Time %", f"{on_time_pct:.2f}%", f"Avg {fdf['delivered_minutes'].mean():.1f} min", delta_color="off")

st.markdown("---")

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📍 Overview & Drill-Down",
    "📈 Weekly & Hourly Trends",
    "🧪 Experiment & Novelty (M4)",
    "🔮 Forecast & Bonus",
    "💬 Ask the Data (Chat)",
])

# === TAB 1: OVERVIEW & DRILL-DOWN ===
with tab1:
    c_left, c_right = st.columns([1.2, 1])

    # City-level rollup with exact per-city fixed cost
    city_rows = []
    for city in sel_cities:
        cf = fdf[fdf["city"] == city]
        if len(cf) == 0:
            continue
        if include_fixed:
            if len(sel_groups) == 1:
                bn = df[
                    df["week_num"].between(sel_weeks[0], sel_weeks[1])
                    & (df["city"] == city)
                    & df["hour_band"].isin(sel_bands)
                    & (df["is_night"] == True)
                ]
                sh = int(cf["is_night"].sum()) / len(bn) if len(bn) > 0 else 0.0
            else:
                sh = 1.0
            c_fix = compute_night_store_cost([city], sel_weeks, sel_bands, sel_groups, stores, sh)
        else:
            c_fix = 0.0
        c_cm = float(cf["var_cm"].sum()) - c_fix
        city_rows.append({
            "City": city,
            "Orders": len(cf),
            "Net GMV (₹)": round(float((cf["gmv"] - cf["refund_amount"]).sum()), 2),
            "AOV (₹)": round(float(cf["gmv"].mean()), 2),
            "Var CM/Ord (₹)": round(float(cf["var_cm"].mean()), 2),
            "Fixed Cost (₹)": round(c_fix, 0),
            "CM/Ord (₹)": round(c_cm / len(cf), 2),
            "Total CM (₹)": round(c_cm, 0),
            "On-Time %": round(100 * float(cf["is_on_time"].mean()), 2),
        })
    city_tbl = pd.DataFrame(city_rows).sort_values("Net GMV (₹)", ascending=False)

    with c_left:
        st.subheader("City × Hour Band Margin Heatmap (₹/order)")
        hb_rows = []
        for city in sel_cities:
            for band in sel_bands:
                sub = fdf[(fdf["city"] == city) & (fdf["hour_band"] == band)]
                if len(sub) == 0:
                    continue
                is_nb = band in ("00-01 (Early Night)", "02-03 (Late Night)")
                if include_fixed and is_nb:
                    # Allocate city's night store cost pro-rata across night orders in selected bands
                    city_all_night = fdf[(fdf["city"] == city) & (fdf["is_night"] == True)]
                    sh_grp = 1.0
                    if len(sel_groups) == 1:
                        bn = df[
                            df["week_num"].between(sel_weeks[0], sel_weeks[1])
                            & (df["city"] == city)
                            & df["hour_band"].isin(sel_bands)
                            & (df["is_night"] == True)
                        ]
                        sh_grp = len(city_all_night) / len(bn) if len(bn) > 0 else 0.0
                    c_fix_n = compute_night_store_cost([city], sel_weeks, sel_bands, sel_groups, stores, sh_grp)
                    alloc_per_ord = c_fix_n / len(city_all_night) if len(city_all_night) > 0 else 0.0
                else:
                    alloc_per_ord = 0.0
                hb_rows.append({"City": city, "Hour Band": band, "CM/Ord": float(sub["var_cm"].mean()) - alloc_per_ord})
        if hb_rows:
            piv = pd.DataFrame(hb_rows).pivot(index="City", columns="Hour Band", values="CM/Ord")
            ordered_cols = [b for b in HOUR_BAND_ORDER if b in piv.columns]
            piv = piv.reindex(columns=ordered_cols)
            fig_hm = px.imshow(
                piv,
                text_auto=".1f",
                color_continuous_scale="RdYlGn",
                color_continuous_midpoint=0,
                aspect="auto",
                labels={"color": "CM/Ord (₹)"},
            )
            fig_hm.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_hm, use_container_width=True)

    with c_right:
        st.subheader("Contribution Margin / Order by City")
        fig_city = px.bar(
            city_tbl.sort_values("CM/Ord (₹)"),
            x="CM/Ord (₹)",
            y="City",
            orientation="h",
            color="CM/Ord (₹)",
            color_continuous_scale="RdYlGn",
            color_continuous_midpoint=0,
            text="CM/Ord (₹)",
        )
        fig_city.update_traces(texttemplate="₹%{text:+.2f}", textposition="outside")
        fig_city.update_layout(height=340, margin=dict(l=10, r=20, t=20, b=10), coloraxis_showscale=False)
        st.plotly_chart(fig_city, use_container_width=True)

    st.subheader("City Summary Table")
    st.dataframe(city_tbl, use_container_width=True, hide_index=True)

    # Drill-down: City -> Store breakdown
    st.subheader("Store-Level Drill-Down")
    drill_city = st.selectbox("Select a city to drill into its stores:", sel_cities, index=0)
    ds = fdf[fdf["city"] == drill_city]
    n_nights_sel = max(0, (sel_weeks[1] - max(LAUNCH_WEEK, sel_weeks[0]) + 1) * 7)
    nb_sel = sum(1 for b in ["00-01 (Early Night)", "02-03 (Late Night)"] if b in sel_bands)

    store_rows = []
    for sid, g in ds.groupby("store_id"):
        is_ne = bool(g["night_enabled"].iloc[0])
        if include_fixed and is_ne and n_nights_sel > 0 and nb_sel > 0:
            if len(sel_groups) == 1:
                bs = df[
                    df["week_num"].between(sel_weeks[0], sel_weeks[1])
                    & (df["store_id"] == sid)
                    & df["hour_band"].isin(sel_bands)
                    & (df["is_night"] == True)
                ]
                sh = int(g["is_night"].sum()) / len(bs) if len(bs) > 0 else 0.0
            else:
                sh = 1.0
            s_fix = n_nights_sel * NIGHT_STORE_COST * (nb_sel / 2.0) * sh
        else:
            s_fix = 0.0
        s_cm = float(g["var_cm"].sum()) - s_fix
        store_rows.append({
            "Store ID": sid,
            "Night Enabled": "Yes" if is_ne else "No",
            "Orders": len(g),
            "Orders/Night": round(int(g["is_night"].sum()) / n_nights_sel, 1) if n_nights_sel > 0 else 0.0,
            "AOV (₹)": round(float(g["gmv"].mean()), 2),
            "Var CM/Ord (₹)": round(float(g["var_cm"].mean()), 2),
            "Fixed Cost (₹)": round(s_fix, 0),
            "CM/Ord (₹)": round(s_cm / len(g), 2),
            "Total CM (₹)": round(s_cm, 0),
            "On-Time %": round(100 * float(g["is_on_time"].mean()), 2),
        })
    st.dataframe(
        pd.DataFrame(store_rows).sort_values("CM/Ord (₹)", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

# === TAB 2: WEEKLY & HOURLY TRENDS ===
with tab2:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Weekly Orders & Night Share")
        wk = fdf.groupby(["week_num", "day_or_night"], as_index=False).agg(orders=("order_id", "count"))
        wk["Week"] = "W" + wk["week_num"].astype(str)
        fig_wk = px.bar(
            wk, x="Week", y="orders", color="day_or_night", barmode="stack",
            color_discrete_map={"day": "#0d9488", "night": "#1e293b"},
            labels={"orders": "Delivered Orders", "day_or_night": "Window"},
        )
        fig_wk.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_wk, use_container_width=True)

    with col2:
        st.subheader("Hourly Order Volume & Variable CM/Order")
        hr = fdf.groupby("hour_ist", as_index=False).agg(
            orders=("order_id", "count"),
            var_cm_ord=("var_cm", "mean"),
        )
        fig_hr = go.Figure()
        fig_hr.add_bar(x=hr["hour_ist"], y=hr["orders"], name="Orders", marker_color="#93c5fd", yaxis="y1")
        fig_hr.add_scatter(x=hr["hour_ist"], y=hr["var_cm_ord"], name="Var CM/Ord (₹)", mode="lines+markers", line=dict(color="#dc2626", width=2.5), yaxis="y2")
        fig_hr.update_layout(
            height=360,
            margin=dict(l=10, r=10, t=20, b=10),
            xaxis=dict(title="Hour of Day (IST)", tickmode="linear", dtick=1),
            yaxis=dict(title="Orders"),
            yaxis2=dict(title="Var CM / Order (₹)", overlaying="y", side="right"),
            legend=dict(orientation="h", y=1.12),
        )
        st.plotly_chart(fig_hr, use_container_width=True)

    # True equal-hour night fixed cost breakdown (when post-launch night orders present)
    fn_only = fdf[(fdf["since_launch"] == True) & (fdf["is_night"] == True)]
    if len(fn_only) > 0:
        st.subheader("Night Single-Hour Economics (Equal ₹575/store-hour Fixed Cost)")
        n_nights_h = max(1, (sel_weeks[1] - max(LAUNCH_WEEK, sel_weeks[0]) + 1) * 7)
        n_st_h = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(sel_cities))].shape[0])
        hr_cost_pool = n_st_h * n_nights_h * (NIGHT_STORE_COST / 4.0)
        nh = fn_only.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"), aov=("gmv", "mean"))
        nh["Var CM/Ord (₹)"] = nh["var_cm"] / nh["orders"]
        nh["CM/Ord (₹)"] = (nh["var_cm"] - hr_cost_pool) / nh["orders"]
        nh["Hour"] = nh["hour_ist"].apply(lambda h: f"{int(h):02d}:00–{int(h)+1:02d}:00 IST")
        fig_nh = px.bar(
            nh, x="Hour", y="CM/Ord (₹)", color="CM/Ord (₹)",
            color_continuous_scale="RdYlGn", color_continuous_midpoint=0,
            text=nh["CM/Ord (₹)"].map(lambda v: f"₹{v:+.1f}"),
        )
        fig_nh.update_traces(textposition="outside")
        fig_nh.update_layout(height=320, coloraxis_showscale=False, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_nh, use_container_width=True)

# === TAB 3: EXPERIMENT & NOVELTY (M4) ===
with tab3:
    st.subheader("Free Delivery vs Control — Full Experiment Readout (W9–W16, ITT)")
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("SRM Check", "PASS", "21,098 vs 20,902 (p=0.339)")
    e2.metric("8-Wk Order Lift (Q12)", "+14.85%", "0.7467 vs 0.6501 (p<0.0001)")
    e3.metric("Week 16 Order Lift", "−0.03%", "Novelty evaporated (p=0.994)", delta_color="inverse")
    e4.metric("Var CM / User Impact", "−₹12.48", "−₹263,248 lost (p<0.0001)", delta_color="inverse")

    if "m4_weekly_novelty" in tables:
        wn = tables["m4_weekly_novelty"].copy()
        wn["Week"] = "W" + wn["week_num"].astype(str)
        c1, c2 = st.columns(2)
        with c1:
            fig_nov1 = go.Figure()
            fig_nov1.add_scatter(x=wn["Week"], y=wn["free_orders_per_user"], mode="lines+markers", name="Free Delivery", line=dict(color="#2563eb", width=2.5))
            fig_nov1.add_scatter(x=wn["Week"], y=wn["ctrl_orders_per_user"], mode="lines+markers", name="Control (₹25 fee)", line=dict(color="#64748b", width=2.2, dash="dash"))
            fig_nov1.update_layout(title="Weekly Night Orders / Assigned User", height=340, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_nov1, use_container_width=True)
        with c2:
            fig_nov2 = go.Figure()
            fig_nov2.add_scatter(x=wn["Week"], y=wn["rel_ci95_high"], mode="lines", line=dict(width=0), showlegend=False)
            fig_nov2.add_scatter(
                x=wn["Week"], y=wn["rel_ci95_low"], mode="lines", line=dict(width=0),
                fill="tonexty", fillcolor="rgba(37,99,235,0.18)", name="95% CI"
            )
            fig_nov2.add_scatter(
                x=wn["Week"], y=wn["rel_lift_pct"], mode="lines+markers+text",
                text=wn["rel_lift_pct"].map(lambda v: f"{v:+.1f}%"), textposition="top center",
                name="% Lift", line=dict(color="#2563eb", width=2.6)
            )
            fig_nov2.add_hline(y=0, line_dash="dash", line_color="#334155")
            fig_nov2.update_layout(title="Novelty Decay: % Lift vs Control (DiD p<0.0001)", height=340, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_nov2, use_container_width=True)

    if "m4_experiment_metrics" in tables:
        st.subheader("All Primary, Secondary & Guardrail Metrics")
        em = tables["m4_experiment_metrics"].copy()
        show_cols = ["metric", "free_delivery", "control", "abs_diff", "rel_lift_pct", "p_value", "sig_5pct"]
        st.dataframe(em[show_cols], use_container_width=True, hide_index=True)

    if "m4_city_heterogeneity" in tables:
        st.subheader("City-Level Experiment Heterogeneity")
        st.dataframe(tables["m4_city_heterogeneity"], use_container_width=True, hide_index=True)

# === TAB 4: FORECAST & BONUS ===
with tab4:
    st.subheader("4-Week Night Demand Forecast (Weeks 17–20 · Backtest MAPE = 3.70%)")
    if "bonus_4wk_daily_forecast" in tables:
        fc = tables["bonus_4wk_daily_forecast"].copy()
        fc["date"] = pd.to_datetime(fc["order_date_ist"])
        act = (
            df[(df["since_launch"] == True) & (df["is_night"] == True)]
            .groupby("order_date_ist", as_index=False)["order_id"].count()
            .rename(columns={"order_id": "actual_orders"})
        )
        act["date"] = pd.to_datetime(act["order_date_ist"])

        fig_fc = go.Figure()
        fig_fc.add_scatter(x=act["date"], y=act["actual_orders"], mode="lines+markers", name="Actual (W9–W16)", line=dict(color="#1e293b", width=1.8), marker=dict(size=4))
        fig_fc.add_scatter(x=fc["date"], y=fc["pi95_high"], mode="lines", line=dict(width=0), showlegend=False)
        fig_fc.add_scatter(x=fc["date"], y=fc["pi95_low"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(37,99,235,0.18)", name="95% Prediction Interval")
        fig_fc.add_scatter(x=fc["date"], y=fc["forecast_orders"], mode="lines+markers", name="Forecast (W17–W20)", line=dict(color="#2563eb", width=2.2), marker=dict(size=4))
        fig_fc.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10), yaxis_title="Daily Night Orders")
        st.plotly_chart(fig_fc, use_container_width=True)

    if "bonus_4wk_weekly_forecast" in tables:
        st.dataframe(tables["bonus_4wk_weekly_forecast"], use_container_width=True, hide_index=True)

    st.subheader("Bonus: Day Halo Check (Do Night Users Order More During the Day?)")
    st.info("**Verdict: No daytime halo.** Naive diff `+0.002` (p=0.960) · Pre-launch diff `+0.055` (p=0.130) · **DiD `−0.053` (p=0.089, n.s.)**.")
    if "bonus_day_halo_stratified" in tables:
        st.dataframe(tables["bonus_day_halo_stratified"], use_container_width=True, hide_index=True)

    if "m3_12_questions" in tables:
        st.subheader("Reference: All 12 Business Questions (M3)")
        st.dataframe(tables["m3_12_questions"], use_container_width=True, hide_index=True)

# === TAB 5: ASK THE DATA CHAT (BONUS) ===
with tab5:
    st.subheader("💬 Ask the Data — Interactive Q&A")
    st.caption("Ask in plain English — powered directly by the cleaned Zippto dataset (no API key required).")

    suggestions = [
        "What is the CFO recommendation?",
        "Which city has the worst night margin?",
        "Show night margin by hour",
        "Did the free delivery experiment work?",
        "What is the 4-week forecast?",
        "Do night users order more during the day?",
        "Which store is profitable at night?",
        "What data quality issues were fixed?",
    ]
    st.markdown("**Quick prompts:**")
    cols = st.columns(4)
    clicked_prompt = None
    for idx, sp in enumerate(suggestions):
        if cols[idx % 4].button(sp, key=f"qp_{idx}", use_container_width=True):
            clicked_prompt = sp

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": "Hi! Ask me anything about Zippto Night Owl — unit economics, cities, stores, hours, experiment lift/novelty, day halo, forecast, or data quality.",
            }
        ]

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_q = st.chat_input("Ask a question about Zippto Night Owl...")
    prompt = clicked_prompt or user_q
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        reply = answer_question(prompt, fdf, df, stores, tables)
        st.session_state.chat_history.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)
