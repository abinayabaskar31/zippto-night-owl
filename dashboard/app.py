"""
Zippto Night Owl — Executive Analytics Dashboard
Clean, theme-aware (Dark & Light mode), easy-to-read interface.

Run locally:  streamlit run dashboard/app.py
Live app:     https://zippto-night-owl-zbb9jfhr6yb8ztwed3cxxg.streamlit.app
"""

from pathlib import Path
import html
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent / "data"
GROSS_MARGIN_RATE = 0.22
PACKAGING_COST = 7.0
NIGHT_STORE_COST = 2300.0
LAUNCH_WEEK = 9

BAND_ORDER = ["12–2 AM", "2–4 AM", "6–11 AM", "12–4 PM", "5–9 PM", "10–11 PM"]
NIGHT_BANDS = {"12–2 AM", "2–4 AM"}
GROUP_LABELS = {"free_delivery": "Free Delivery", "control": "Paid Fee"}
LABEL_TO_GROUP = {v: k for k, v in GROUP_LABELS.items()}

# Theme-aware CSS — crisp contrast in BOTH Dark Mode & Light Mode!
st.markdown(
    """
    <style>
      .block-container {
        padding-top: 1.3rem;
        padding-bottom: 2rem;
      }
      .kpi-grid {
        display: grid;
        grid-template-columns: repeat(6, minmax(0, 1fr));
        gap: 0.75rem;
        margin: 0.85rem 0 0.75rem 0;
      }
      @media (max-width: 1100px) {
        .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      }
      @media (max-width: 640px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      }
      .kpi-card {
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(148, 163, 184, 0.28);
        border-radius: 12px;
        padding: 14px 16px;
        min-height: 98px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
      }
      .kpi-label {
        font-size: 0.76rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        opacity: 0.72;
        color: var(--text-color);
        white-space: nowrap;
      }
      .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        line-height: 1.2;
        margin: 4px 0 3px 0;
        color: var(--text-color);
        white-space: nowrap;
      }
      .kpi-value.pos { color: #16a34a; }
      .kpi-value.neg { color: #ef4444; }
      .kpi-sub {
        font-size: 0.78rem;
        opacity: 0.72;
        color: var(--text-color);
        white-space: nowrap;
      }
      .insight-strip {
        background-color: var(--secondary-background-color);
        border-left: 4px solid #0d9488;
        border-radius: 8px;
        padding: 10px 14px;
        margin: 0.35rem 0 1.0rem 0;
        font-size: 0.9rem;
        color: var(--text-color);
      }
      .insight-strip.warn { border-left-color: #ef4444; }
      .sub-note {
        font-size: 0.82rem;
        opacity: 0.72;
        margin-top: -0.4rem;
        margin-bottom: 0.6rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def map_hour_band(h: int) -> str:
    if h in (0, 1):
        return "12–2 AM"
    if h in (2, 3):
        return "2–4 AM"
    if 6 <= h <= 11:
        return "6–11 AM"
    if 12 <= h <= 16:
        return "12–4 PM"
    if 17 <= h <= 21:
        return "5–9 PM"
    return "10–11 PM"


def style_fig(fig: go.Figure, height: int = 340) -> go.Figure:
    """Keep Plotly charts transparent so they match both Dark & Light themes."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=14, t=30, b=14),
    )
    return fig


def render_kpi_cards(items: list[tuple[str, str, str, str]]) -> None:
    """Render responsive, non-truncating, dark/light-safe KPI cards."""
    cards_html = []
    for label, value, sub, tone in items:
        val_cls = f"kpi-value {tone}" if tone else "kpi-value"
        cards_html.append(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">{html.escape(label)}</div>'
            f'<div class="{val_cls}">{html.escape(value)}</div>'
            f'<div class="kpi-sub">{html.escape(sub)}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="kpi-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)


def fmt_inr(val: float) -> str:
    sign = "−" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return f"{sign}₹{av:,.0f}"


@st.cache_data(show_spinner="Loading data...")
def load_data():
    df = pd.read_csv(DATA_DIR / "delivered_orders.csv.gz")
    df["hour_band"] = df["hour_ist"].map(map_hour_band)
    df["group_label"] = df["experiment_group"].map(GROUP_LABELS)
    df["window"] = np.where(df["is_night"], "Night", "Day")
    df["var_cm"] = (
        GROSS_MARGIN_RATE * (df["gmv"] - df["discount"])
        + df["delivery_fee"]
        - df["rider_cost_per_order"]
        - PACKAGING_COST
    )

    stores = pd.read_csv(DATA_DIR / "stores.csv")
    tables = {}
    for fn in [
        "m4_weekly_novelty.csv",
        "m4_experiment_metrics.csv",
        "m4_city_heterogeneity.csv",
        "m3_12_questions.csv",
        "bonus_4wk_daily_forecast.csv",
        "bonus_4wk_weekly_forecast.csv",
        "bonus_day_halo_stratified.csv",
    ]:
        p = DATA_DIR / fn
        if p.exists():
            tables[fn.replace(".csv", "")] = pd.read_csv(p)
    return df, stores, tables


def compute_night_store_cost(
    sel_cities: list[str],
    sel_weeks: tuple[int, int],
    sel_bands: list[str],
    stores: pd.DataFrame,
    night_order_share: float = 1.0,
) -> float:
    w_lo = max(LAUNCH_WEEK, sel_weeks[0])
    w_hi = sel_weeks[1]
    if w_lo > w_hi:
        return 0.0
    n_nights = (w_hi - w_lo + 1) * 7
    night_bands_selected = sum(1 for b in NIGHT_BANDS if b in sel_bands)
    if night_bands_selected == 0:
        return 0.0
    n_stores = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(sel_cities))].shape[0])
    return n_stores * n_nights * NIGHT_STORE_COST * (night_bands_selected / 2.0) * night_order_share


def answer_question(query: str, filtered: pd.DataFrame, full_df: pd.DataFrame, tables: dict) -> str:
    """Friendly, plain-English answers powered directly by the cleaned data."""
    q = query.strip().lower()
    post = full_df[full_df["since_launch"] == True]
    night = post[post["is_night"] == True]

    city = None
    if any(k in q for k in ["bengaluru", "bangalore", "blr"]):
        city = "Bengaluru"
    elif any(k in q for k in ["mumbai", "bombay"]):
        city = "Mumbai"
    elif any(k in q for k in ["gurugram", "gurgaon"]):
        city = "Gurugram"
    elif any(k in q for k in ["hyderabad", "hyd"]):
        city = "Hyderabad"

    if any(k in q for k in ["recommend", "cfo", "decision", "plan", "should we", "fix"]):
        return (
            "**Recommended Action: Keep Night Owl, Fix 3 Things**\n"
            "1. **End free night delivery** — the extra orders vanished by Week 16; saves about **₹1.91 L every 4 weeks**.\n"
            "2. **Test closing at 2 AM** — midnight to 1 AM makes **+₹6.90/order**, while 3–4 AM causes **58%** of losses.\n"
            "3. **Run 2 stores instead of 4** in Hyderabad and Gurugram to lift orders per store closer to **47/night**."
        )

    if any(k in q for k in ["duplicate", "utc", "clean", "quality", "bug"]):
        return (
            "**Data Cleanup Summary**\n"
            "- Started with **340,249** raw rows and ended with **316,981** clean delivered orders.\n"
            "- Removed **3,702** duplicate orders, **900** test orders, **10,005** refund entries, and **8,661** cancelled orders.\n"
            "- Fixed **102,224** UTC timestamps to India time and **102,359** messy city spellings."
        )

    if any(k in q for k in ["experiment", "free delivery", "novelty", "lift", "test", "paid"]):
        return (
            "**Free Delivery Test Result**\n"
            "- Fair 50/50 split: **21,098** Free Delivery vs **20,902** Paid Fee users.\n"
            "- 8-week average lift was **+14.8%**, but it faded from **+36.6%** in Week 9 to **0%** in Week 16.\n"
            "- Net result: lost **₹2.63 L** in waived fees over 8 weeks — **₹12.48 less profit per user**."
        )

    if any(k in q for k in ["forecast", "next 4", "future", "predict", "upcoming"]):
        fc = tables.get("bonus_4wk_weekly_forecast")
        if fc is not None:
            tot = fc["forecast_orders"].sum()
            now_cm = fc["est_cm_status_quo"].sum()
            fix_cm = fc["est_cm_end_free_delivery"].sum()
            return (
                f"**Next 4 Weeks Forecast**\n"
                f"- Expected volume: **~3,605 night orders/week** — **{tot:,.0f}** total.\n"
                f"- Accuracy check on recent weeks: **3.7%** average error.\n"
                f"- Projected profit: **{fmt_inr(now_cm)}** as-is vs **{fmt_inr(fix_cm)}** after ending free delivery."
            )

    if any(k in q for k in ["day", "halo", "habit", "spillover"]):
        return (
            "**Do Night Buyers Order More During the Day?**\n"
            "- **No.** Night buyers and non-night buyers place nearly the same number of daytime orders.\n"
            "- Before vs after change difference is **−0.05 orders per user** — not meaningful."
        )

    if any(k in q for k in ["store", "profitable", "best", "breakeven"]):
        sn = night.groupby(["store_id", "city"], as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"))
        sn["per_night"] = sn["orders"] / 56.0
        sn["profit_ord"] = (sn["var_cm"] - 56 * NIGHT_STORE_COST) / sn["orders"]
        sn = sn.sort_values("profit_ord", ascending=False)
        best, worst = sn.iloc[0], sn.iloc[-1]
        return (
            f"**Store-Level Night Performance**\n"
            f"- **1 of 16** night stores is profitable right now. Target to break even: **47 orders/night**.\n"
            f"- Best: **{best['store_id']}** in {best['city']} — **{best['per_night']:.1f}/night**, **₹{best['profit_ord']:+.2f}/order**.\n"
            f"- Lowest: **{worst['store_id']}** in {worst['city']} — **{worst['per_night']:.1f}/night**, **₹{worst['profit_ord']:+.2f}/order**."
        )

    if any(k in q for k in ["hour", "3 am", "2 am", "midnight", "late", "time"]):
        hr = night.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"))
        hr["profit_ord"] = (hr["var_cm"] - (16 * 56 * NIGHT_STORE_COST / 4.0)) / hr["orders"]
        lines = ["**Night Profit by Hour** *(store cost split evenly per hour)*"]
        for _, r in hr.iterrows():
            h = int(r["hour_ist"])
            lbl = "12–1 AM" if h == 0 else f"{h}–{h+1} AM"
            lines.append(f"- **{lbl}:** {int(r['orders']):,} orders · **₹{r['profit_ord']:+.2f}/order**")
        return "\n".join(lines)

    if city:
        cn = night[night["city"] == city]
        cd = post[(post["city"] == city) & (post["is_night"] == False)]
        ncm = (cn["var_cm"].sum() - 4 * 56 * NIGHT_STORE_COST) / len(cn)
        tot_sales = (post[post["city"] == city]["gmv"] - post[post["city"] == city]["refund_amount"]).sum()
        return (
            f"**{city} — Since Launch**\n"
            f"- Total net sales: **{fmt_inr(tot_sales)}**\n"
            f"- Night orders: **{len(cn):,}** ({len(cn)/224:.1f} per store-night)\n"
            f"- Night profit/order: **₹{ncm:+.2f}** · Day profit/order: **₹{cd['var_cm'].mean():+.2f}**\n"
            f"- Night on-time: **{100*cn['is_on_time'].mean():.1f}%** · Refund rate: **{100*cn['refund_amount'].sum()/cn['gmv'].sum():.2f}%**"
        )

    if any(k in q for k in ["worst", "city", "rank", "cities"]):
        rows = []
        for c in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
            cn = night[night["city"] == c]
            p_ord = (cn["var_cm"].sum() - 4 * 56 * NIGHT_STORE_COST) / len(cn)
            rows.append((c, len(cn), len(cn) / 224.0, p_ord))
        rows.sort(key=lambda x: x[3])
        lines = ["**Cities Ranked by Night Profit per Order**"]
        for c, n_o, pn, po in rows:
            lines.append(f"- **{c}:** **₹{po:+.2f}/order** · {n_o:,} orders · {pn:.1f}/store-night")
        return "\n".join(lines)

    if any(k in q for k in ["repeat", "loyal", "return"]):
        rep = night.groupby("customer_id").size()
        return f"**Night Repeat Buyers:** **{100*(rep >= 2).mean():.1f}%** of night customers ordered 2 or more times ({int((rep >= 2).sum()):,} of {len(rep):,})."

    if len(filtered) == 0:
        return "No orders match the current filters. Try widening the sidebar filters."
    net_sales = (filtered["gmv"] - filtered["refund_amount"]).sum()
    rep_f = filtered.groupby("customer_id").size()
    return (
        f"**Current View Summary**\n"
        f"- Orders: **{len(filtered):,}** · Net sales: **{fmt_inr(net_sales)}** · Avg order: **₹{filtered['gmv'].mean():,.0f}**\n"
        f"- On-time: **{100*filtered['is_on_time'].mean():.1f}%** · Repeat buyers: **{100*(rep_f >= 2).mean():.1f}%**\n"
        f"Try asking about *cities, hours, stores, free delivery test, forecast, or recommendation*."
    )


# ---------------------------------------------------------------------------
# Load data & clean sidebar
# ---------------------------------------------------------------------------
df, stores, tables = load_data()

with st.sidebar:
    st.markdown("## 🦉 Zippto Night Owl")
    st.caption("Filter the numbers below")
    st.markdown("---")

    period = st.radio("Period", ["After Launch", "All 16 Weeks", "Before Launch"], index=0)
    w_min, w_max = (9, 16) if period == "After Launch" else (1, 8) if period == "Before Launch" else (1, 16)
    sel_weeks = st.slider("Weeks", min_value=w_min, max_value=w_max, value=(w_min, w_max))

    all_cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    sel_cities = st.multiselect("City", all_cities, default=all_cities)
    sel_bands = st.multiselect("Time of Day", BAND_ORDER, default=BAND_ORDER)
    sel_group_labels = st.multiselect("Customer Group", ["Free Delivery", "Paid Fee"], default=["Free Delivery", "Paid Fee"])
    sel_groups = [LABEL_TO_GROUP[g] for g in sel_group_labels]

    include_fixed = st.checkbox("Include ₹2,300 night store cost", value=True)
    st.markdown("---")
    st.caption("316,981 cleaned delivered orders · IST")

# Filter slice
mask = (
    df["week_num"].between(sel_weeks[0], sel_weeks[1])
    & df["city"].isin(sel_cities)
    & df["hour_band"].isin(sel_bands)
    & df["experiment_group"].isin(sel_groups)
)
fdf = df.loc[mask].copy()

# Clean header
st.markdown("# Zippto Night Owl")
st.markdown(
    f'<div class="sub-note">Late-night grocery performance &nbsp;·&nbsp; '
    f'<b>{len(fdf):,}</b> orders &nbsp;·&nbsp; Weeks {sel_weeks[0]}–{sel_weeks[1]} &nbsp;·&nbsp; '
    f'{len(sel_cities)} cities</div>',
    unsafe_allow_html=True,
)

if len(fdf) == 0:
    st.warning("Please pick at least one option in each sidebar filter.")
    st.stop()

# Exact fixed cost calculation
if include_fixed:
    if len(sel_groups) == 1:
        base_night = df[
            df["week_num"].between(sel_weeks[0], sel_weeks[1])
            & df["city"].isin(sel_cities)
            & df["hour_band"].isin(sel_bands)
            & (df["is_night"] == True)
        ]
        share = int(fdf["is_night"].sum()) / len(base_night) if len(base_night) > 0 else 0.0
    else:
        share = 1.0
    fixed_cost_total = compute_night_store_cost(sel_cities, sel_weeks, sel_bands, stores, share)
else:
    fixed_cost_total = 0.0

# KPI numbers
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
night_share = 100.0 * float(fdf["is_night"].mean())

render_kpi_cards([
    ("Orders", f"{total_orders:,}", f"{night_share:.1f}% at night", ""),
    ("Net Sales", fmt_inr(net_gmv), f"{refund_rate:.2f}% refunded", ""),
    ("Avg Order", f"₹{aov:,.0f}", f"₹{fdf['discount'].mean():.0f} avg discount", ""),
    (
        "Profit / Order",
        f"₹{cm_per_order:+,.2f}",
        f"{fmt_inr(cm_total)} total",
        "pos" if cm_per_order >= 0 else "neg",
    ),
    ("Repeat Buyers", f"{repeat_rate:.1f}%", f"{len(cust_counts):,} customers", ""),
    ("On-Time", f"{on_time_pct:.1f}%", f"{fdf['delivered_minutes'].mean():.1f} min avg", ""),
])

# Dynamic plain-English takeaway strip
if cm_per_order < 0:
    st.markdown(
        f'<div class="insight-strip warn"><b>Quick takeaway:</b> This selection earns '
        f'<b>₹{var_cm_per_order:+.2f}</b> per order before night store cost, then drops to '
        f'<b>₹{cm_per_order:+.2f}</b> per order after fixed store cost ({fmt_inr(fixed_cost_total)}).</div>',
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f'<div class="insight-strip"><b>Quick takeaway:</b> This selection is profitable at '
        f'<b>₹{cm_per_order:+.2f}</b> per order ({fmt_inr(cm_total)} total contribution margin).</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Clean short tabs
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Overview",
    "Trends",
    "Free Delivery Test",
    "Forecast & Insights",
    "Ask Data",
])

# === TAB 1: OVERVIEW ===
with tab1:
    c_left, c_right = st.columns([1.25, 1])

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
            c_fix = compute_night_store_cost([city], sel_weeks, sel_bands, stores, sh)
        else:
            c_fix = 0.0
        c_cm = float(cf["var_cm"].sum()) - c_fix
        city_rows.append({
            "City": city,
            "Orders": len(cf),
            "Net Sales ₹": round(float((cf["gmv"] - cf["refund_amount"]).sum()), 0),
            "Avg Order ₹": round(float(cf["gmv"].mean()), 0),
            "Pre-Rent ₹": round(float(cf["var_cm"].mean()), 2),
            "Store Cost ₹": round(c_fix, 0),
            "Profit/Order ₹": round(c_cm / len(cf), 2),
            "On-Time %": round(100 * float(cf["is_on_time"].mean()), 1),
        })
    city_tbl = pd.DataFrame(city_rows).sort_values("Net Sales ₹", ascending=False)

    with c_left:
        st.markdown("#### Profit per Order by City & Time")
        hb_rows = []
        for city in sel_cities:
            for band in sel_bands:
                sub = fdf[(fdf["city"] == city) & (fdf["hour_band"] == band)]
                if len(sub) == 0:
                    continue
                if include_fixed and band in NIGHT_BANDS:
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
                    c_fix_n = compute_night_store_cost([city], sel_weeks, sel_bands, stores, sh_grp)
                    alloc = c_fix_n / len(city_all_night) if len(city_all_night) > 0 else 0.0
                else:
                    alloc = 0.0
                hb_rows.append({"City": city, "Time": band, "Profit": float(sub["var_cm"].mean()) - alloc})
        if hb_rows:
            piv = pd.DataFrame(hb_rows).pivot(index="City", columns="Time", values="Profit")
            piv = piv.reindex(columns=[b for b in BAND_ORDER if b in piv.columns])
            fig_hm = px.imshow(
                piv, text_auto=".0f", color_continuous_scale="RdYlGn",
                color_continuous_midpoint=0, aspect="auto",
                labels={"color": "₹/order"},
            )
            style_fig(fig_hm, 330)
            fig_hm.update_layout(xaxis_title="", yaxis_title="")
            st.plotly_chart(fig_hm, use_container_width=True)

    with c_right:
        st.markdown("#### Profit per Order by City")
        plot_c = city_tbl.sort_values("Profit/Order ₹")
        fig_city = px.bar(
            plot_c, x="Profit/Order ₹", y="City", orientation="h",
            color="Profit/Order ₹", color_continuous_scale="RdYlGn",
            color_continuous_midpoint=0, text="Profit/Order ₹",
        )
        fig_city.update_traces(texttemplate="₹%{text:+.2f}", textposition="outside")
        style_fig(fig_city, 330)
        fig_city.update_layout(coloraxis_showscale=False, yaxis_title="", xaxis_title="₹ per order")
        st.plotly_chart(fig_city, use_container_width=True)

    st.markdown("#### City Comparison")
    st.dataframe(city_tbl, use_container_width=True, hide_index=True)

    st.markdown("#### Store Drill-Down")
    drill_city = st.selectbox("Choose a city to see each store", sel_cities, index=0)
    ds = fdf[fdf["city"] == drill_city]
    n_nights_sel = max(0, (sel_weeks[1] - max(LAUNCH_WEEK, sel_weeks[0]) + 1) * 7)
    nb_sel = sum(1 for b in NIGHT_BANDS if b in sel_bands)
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
            "Store": sid,
            "Open Late": "Yes" if is_ne else "No",
            "Orders": len(g),
            "Night / Day": round(int(g["is_night"].sum()) / n_nights_sel, 1) if n_nights_sel > 0 else 0.0,
            "Avg Order ₹": round(float(g["gmv"].mean()), 0),
            "Profit/Order ₹": round(s_cm / len(g), 2),
            "Total Profit ₹": round(s_cm, 0),
            "On-Time %": round(100 * float(g["is_on_time"].mean()), 1),
        })
    st.dataframe(
        pd.DataFrame(store_rows).sort_values("Profit/Order ₹", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

# === TAB 2: TRENDS ===
with tab2:
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Weekly Orders")
        wk = fdf.groupby(["week_num", "window"], as_index=False).agg(orders=("order_id", "count"))
        wk["Week"] = "W" + wk["week_num"].astype(str)
        fig_wk = px.bar(
            wk, x="Week", y="orders", color="window", barmode="stack",
            color_discrete_map={"Day": "#0d9488", "Night": "#3b82f6"},
            labels={"orders": "Orders", "window": ""},
        )
        style_fig(fig_wk, 350)
        fig_wk.update_layout(legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig_wk, use_container_width=True)

    with col2:
        st.markdown("#### Orders & Pre-Rent Profit by Hour")
        hr = fdf.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), profit=("var_cm", "mean"))
        fig_hr = go.Figure()
        fig_hr.add_bar(x=hr["hour_ist"], y=hr["orders"], name="Orders", marker_color="#60a5fa", yaxis="y1")
        fig_hr.add_scatter(x=hr["hour_ist"], y=hr["profit"], name="Pre-Rent ₹", mode="lines+markers", line=dict(color="#ef4444", width=2.5), yaxis="y2")
        style_fig(fig_hr, 350)
        fig_hr.update_layout(
            xaxis=dict(title="Hour of Day", tickmode="linear", dtick=2),
            yaxis=dict(title="Orders"),
            yaxis2=dict(title="₹ per order", overlaying="y", side="right"),
            legend=dict(orientation="h", y=1.12),
        )
        st.plotly_chart(fig_hr, use_container_width=True)

    fn_only = fdf[(fdf["since_launch"] == True) & (fdf["is_night"] == True)]
    if len(fn_only) > 0:
        st.markdown("#### Late-Night Profit Hour by Hour")
        st.caption("Store night cost split evenly across 4 open hours at ₹575 per store-hour.")
        n_nights_h = max(1, (sel_weeks[1] - max(LAUNCH_WEEK, sel_weeks[0]) + 1) * 7)
        n_st_h = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(sel_cities))].shape[0])
        hr_pool = n_st_h * n_nights_h * (NIGHT_STORE_COST / 4.0)
        nh = fn_only.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"))
        nh["Profit ₹"] = (nh["var_cm"] - hr_pool) / nh["orders"]
        nh["Hour"] = nh["hour_ist"].map({0: "12–1 AM", 1: "1–2 AM", 2: "2–3 AM", 3: "3–4 AM"})
        fig_nh = px.bar(
            nh, x="Hour", y="Profit ₹", color="Profit ₹",
            color_continuous_scale="RdYlGn", color_continuous_midpoint=0,
            text=nh["Profit ₹"].map(lambda v: f"₹{v:+.1f}"),
        )
        fig_nh.update_traces(textposition="outside")
        style_fig(fig_nh, 310)
        fig_nh.update_layout(coloraxis_showscale=False, xaxis_title="", yaxis_title="₹ per order")
        st.plotly_chart(fig_nh, use_container_width=True)

# === TAB 3: FREE DELIVERY TEST ===
with tab3:
    render_kpi_cards([
        ("Split Check", "PASS", "21,098 vs 20,902 users", "pos"),
        ("8-Week Lift", "+14.8%", "More orders on average", ""),
        ("Week 16 Lift", "0.0%", "Promo effect faded", "neg"),
        ("Fee Loss", "−₹2.63 L", "₹12.48 lost per user", "neg"),
        ("New Buyers", "No Change", "21.5% vs 21.2%", ""),
        ("Day Spillover", "None", "Same daytime orders", ""),
    ])
    st.markdown(
        '<div class="insight-strip warn"><b>Bottom line:</b> Free night delivery boosted orders only in the first few weeks. '
        'By Week 16 it added <b>zero extra orders</b> while giving away ₹25 per order.</div>',
        unsafe_allow_html=True,
    )

    if "m4_weekly_novelty" in tables:
        wn = tables["m4_weekly_novelty"].copy()
        wn["Week"] = "W" + wn["week_num"].astype(str)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### Orders per User by Week")
            fig_n1 = go.Figure()
            fig_n1.add_scatter(x=wn["Week"], y=wn["free_orders_per_user"], mode="lines+markers", name="Free Delivery", line=dict(color="#3b82f6", width=2.6))
            fig_n1.add_scatter(x=wn["Week"], y=wn["ctrl_orders_per_user"], mode="lines+markers", name="Paid Fee ₹25", line=dict(color="#94a3b8", width=2.2, dash="dash"))
            style_fig(fig_n1, 330)
            fig_n1.update_layout(legend=dict(orientation="h", y=1.12))
            st.plotly_chart(fig_n1, use_container_width=True)

        with c2:
            st.markdown("#### Weekly Order Lift %")
            fig_n2 = go.Figure()
            fig_n2.add_scatter(x=wn["Week"], y=wn["rel_ci95_high"], mode="lines", line=dict(width=0), showlegend=False)
            fig_n2.add_scatter(
                x=wn["Week"], y=wn["rel_ci95_low"], mode="lines", line=dict(width=0),
                fill="tonexty", fillcolor="rgba(59,130,246,0.18)", name="95% Range",
            )
            fig_n2.add_scatter(
                x=wn["Week"], y=wn["rel_lift_pct"], mode="lines+markers+text",
                text=wn["rel_lift_pct"].map(lambda v: f"{v:+.0f}%"), textposition="top center",
                name="Lift %", line=dict(color="#3b82f6", width=2.6),
            )
            fig_n2.add_hline(y=0, line_dash="dash", line_color="#94a3b8")
            style_fig(fig_n2, 330)
            fig_n2.update_layout(legend=dict(orientation="h", y=1.12), yaxis_title="% vs Paid Fee")
            st.plotly_chart(fig_n2, use_container_width=True)

    if "m4_city_heterogeneity" in tables:
        st.markdown("#### Profit Impact by City")
        ch = tables["m4_city_heterogeneity"].rename(columns={
            "city": "City",
            "free_orders_per_user": "Free Ord/User",
            "ctrl_orders_per_user": "Paid Ord/User",
            "rel_lift_pct": "Order Lift %",
            "diff_var_cm_per_user": "Profit Diff ₹/User",
            "p_value_cm": "p-value",
        })
        st.dataframe(
            ch[["City", "Free Ord/User", "Paid Ord/User", "Order Lift %", "Profit Diff ₹/User", "p-value"]].round(3),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("See all 15 statistical test metrics"):
        if "m4_experiment_metrics" in tables:
            em = tables["m4_experiment_metrics"][["metric", "free_delivery", "control", "rel_lift_pct", "p_value", "sig_5pct"]].copy()
            em.columns = ["Metric", "Free Delivery", "Paid Fee", "Lift %", "p-value", "Significant"]
            st.dataframe(em.round(4), use_container_width=True, hide_index=True)

# === TAB 4: FORECAST & INSIGHTS ===
with tab4:
    st.markdown("#### Next 4 Weeks Night Demand Forecast")
    st.caption("Expected orders hold steady around 3,605 per week · 3.7% backtest error")
    if "bonus_4wk_daily_forecast" in tables:
        fc = tables["bonus_4wk_daily_forecast"].copy()
        fc["date"] = pd.to_datetime(fc["order_date_ist"])
        act = (
            df[(df["since_launch"] == True) & (df["is_night"] == True)]
            .groupby("order_date_ist", as_index=False)["order_id"].count()
            .rename(columns={"order_id": "actual"})
        )
        act["date"] = pd.to_datetime(act["order_date_ist"])

        fig_fc = go.Figure()
        fig_fc.add_scatter(x=act["date"], y=act["actual"], mode="lines+markers", name="Actual", line=dict(color="#0d9488", width=2), marker=dict(size=4))
        fig_fc.add_scatter(x=fc["date"], y=fc["pi95_high"], mode="lines", line=dict(width=0), showlegend=False)
        fig_fc.add_scatter(x=fc["date"], y=fc["pi95_low"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(59,130,246,0.18)", name="95% Range")
        fig_fc.add_scatter(x=fc["date"], y=fc["forecast_orders"], mode="lines+markers", name="Forecast", line=dict(color="#3b82f6", width=2.3), marker=dict(size=4))
        style_fig(fig_fc, 340)
        fig_fc.update_layout(yaxis_title="Orders per day", legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig_fc, use_container_width=True)

    if "bonus_4wk_weekly_forecast" in tables:
        wf = tables["bonus_4wk_weekly_forecast"].copy()
        wf_show = pd.DataFrame({
            "Week": "W" + wf["week_num"].astype(str),
            "Dates": wf["date_range"],
            "Forecast Orders": wf["forecast_orders"].round(0).astype(int),
            "Orders/Store-Night": wf["orders_per_store_night"].round(1),
            "Profit As-Is ₹": wf["est_cm_status_quo"].round(0).astype(int),
            "Profit Without Free Del. ₹": wf["est_cm_end_free_delivery"].round(0).astype(int),
        })
        st.dataframe(wf_show, use_container_width=True, hide_index=True)

    st.markdown("#### Do Night Buyers Order More During the Day?")
    st.markdown(
        '<div class="insight-strip"><b>No daytime bonus.</b> Night buyers and non-night buyers place almost the exact same number of daytime orders across every spending tier.</div>',
        unsafe_allow_html=True,
    )

    with st.expander("See all 12 competition business questions"):
        if "m3_12_questions" in tables:
            q_df = tables["m3_12_questions"].copy()
            q_df.columns = ["#", "Question", "Answer"]
            st.dataframe(q_df, use_container_width=True, hide_index=True)

# === TAB 5: ASK DATA ===
with tab5:
    st.markdown("#### Ask Anything About the Data")
    st.caption("Pick a quick question or type your own below.")

    prompts = [
        "What is the recommendation?",
        "Which city loses most?",
        "Night profit by hour",
        "Did free delivery work?",
        "Next 4 weeks forecast",
        "Do night buyers order by day?",
        "Which store is profitable?",
        "Data cleanup summary",
    ]
    cols = st.columns(4)
    clicked = None
    for idx, label in enumerate(prompts):
        if cols[idx % 4].button(label, key=f"ask_{idx}", use_container_width=True):
            clicked = label

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            {"role": "assistant", "content": "Ask me about cities, stores, hours, free delivery test, forecast, or our final recommendation."}
        ]

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    typed = st.chat_input("Ask a question...")
    prompt = clicked or typed
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        reply = answer_question(prompt, fdf, df, tables)
        st.session_state.chat_history.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)
