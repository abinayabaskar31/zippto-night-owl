"""
Step 4: M2 Unit Economics Analysis
Zippto Night Owl (v1.1)

Computes full contribution margin build-up (post-launch Weeks 9-16):
  GMV -> -Discount -> 22% Gross Margin + Delivery Fee = Net Revenue
  -> -Rider Cost (by hour) -> -Packaging (Rs 7) = Variable CM (before fixed store cost)
  -> -Night Store Cost (Rs 2,300 per night-enabled store-night) = Contribution Margin

Also analyzes:
  - Hour band & hourly unit economics
  - City x Hour band profitability
  - Store-level (16 night-enabled stores) breakeven orders/store-night
  - Weekly night profitability trend (Weeks 9-16)
  - What-if levers (store consolidation, cutting 02-04 AM, restoring Rs 25 fee)
  - Publication-grade charts saved to report/charts/
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs"
REPORT_DIR = ROOT / "report"
CHART_DIR = REPORT_DIR / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

GROSS_MARGIN_RATE = 0.22
PACKAGING_COST = 7.0
NIGHT_STORE_COST = 2300.0
NUM_NIGHTS = 56  # 2026-09-28 to 2026-11-22

HOUR_BAND_ORDER = [
    "00-01 (Early Night)",
    "02-03 (Late Night)",
    "06-11 (Morning)",
    "12-16 (Afternoon)",
    "17-21 (Evening Peak)",
    "22-23 (Late Evening)",
]

# Clean editorial style
sns.set_theme(style="whitegrid", font_scale=1.0)
PALETTE = {
    "night": "#1f2937",
    "day": "#0d9488",
    "pos": "#16a34a",
    "neg": "#dc2626",
    "warn": "#d97706",
    "accent": "#2563eb",
    "muted": "#64748b",
}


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


def compute_waterfall_row(df: pd.DataFrame, fixed_cost: float, label: str) -> dict:
    n = len(df)
    gmv = df["gmv"].sum()
    disc = df["discount"].sum()
    refunds = df["refund_amount"].sum()
    goods_rev = gmv - disc
    gm_goods = GROSS_MARGIN_RATE * goods_rev
    deliv_fee = df["delivery_fee"].sum()
    net_rev = gm_goods + deliv_fee
    rider = df["rider_cost_per_order"].sum()
    pack = PACKAGING_COST * n
    var_cm = net_rev - rider - pack
    total_cm = var_cm - fixed_cost
    return {
        "segment": label,
        "orders": n,
        "gmv_per_order": gmv / n,
        "discount_per_order": disc / n,
        "gm_goods_per_order": gm_goods / n,
        "delivery_fee_per_order": deliv_fee / n,
        "net_rev_per_order": net_rev / n,
        "rider_cost_per_order": rider / n,
        "packaging_per_order": PACKAGING_COST,
        "var_cm_per_order": var_cm / n,
        "store_cost_per_order": fixed_cost / n,
        "cm_per_order": total_cm / n,
        "total_net_rev": net_rev,
        "total_fixed_store_cost": fixed_cost,
        "total_cm": total_cm,
        "refund_per_order": refunds / n,
        "cm_per_order_post_refund_22pct": (total_cm - GROSS_MARGIN_RATE * refunds) / n,
        "cm_per_order_full_refund_hit": (total_cm - refunds) / n,
    }


def make_waterfall_chart(night_row: dict, day_row: dict):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.4), sharey=True)
    steps = [
        ("GM goods\n(22%)", "gm_goods_per_order", PALETTE["day"]),
        ("+ Delivery\nfee", "delivery_fee_per_order", PALETTE["accent"]),
        ("− Rider\ncost", "rider_cost_per_order", PALETTE["neg"]),
        ("− Packaging\n(₹7)", "packaging_per_order", PALETTE["neg"]),
        ("− Night store\nfixed cost", "store_cost_per_order", PALETTE["neg"]),
        ("Contribution\nMargin", "cm_per_order", None),
    ]

    for ax, row, title in zip(
        axes,
        [night_row, day_row],
        [
            f"Night Orders (00:00–04:00 IST) · n={row_n:,}"
            for row_n in [night_row["orders"]]
        ] + [f"Day Orders (All Other Hours IST) · n={day_row['orders']:,}"],
    ):
        running = 0.0
        bottoms, heights, colors, labels = [], [], [], []
        for idx, (lbl, key, col) in enumerate(steps):
            val = row[key]
            if idx == 0:
                bottoms.append(0)
                heights.append(val)
                colors.append(col)
                labels.append(f"₹{val:.1f}")
                running = val
            elif idx == 1:
                bottoms.append(running)
                heights.append(val)
                colors.append(col)
                labels.append(f"+₹{val:.1f}")
                running += val
            elif idx in (2, 3, 4):
                bottoms.append(running - val)
                heights.append(val)
                colors.append(col if val > 0 else "#cbd5e1")
                labels.append(f"−₹{val:.1f}" if val > 0 else "₹0")
                running -= val
            else:
                # Final CM bar from 0 to running
                bottoms.append(min(0, running))
                heights.append(abs(running))
                colors.append(PALETTE["pos"] if running >= 0 else PALETTE["neg"])
                labels.append(f"₹{running:.2f}")

        x = np.arange(len(steps))
        bars = ax.bar(x, heights, bottom=bottoms, color=colors, width=0.62, edgecolor="white", linewidth=0.8)
        ax.axhline(0, color="#334155", linewidth=1.0)

        for i, (b, h, txt) in enumerate(zip(bottoms, heights, labels)):
            top_y = b + h
            if i == len(steps) - 1 and row["cm_per_order"] < 0:
                ax.text(i, b - 4, txt, ha="center", va="top", fontsize=9.5, fontweight="bold", color=PALETTE["neg"])
            else:
                ax.text(i, top_y + 3, txt, ha="center", va="bottom", fontsize=9, fontweight="bold", color="#0f172a")

        ax.set_xticks(x)
        ax.set_xticklabels([s[0] for s in steps], fontsize=9)
        ax.set_title(title, fontsize=11.5, fontweight="bold", pad=12)
        ax.set_ylabel("₹ per delivered order" if ax == axes[0] else "")
        ax.set_ylim(-55, 165)
        ax.grid(axis="x", visible=False)

        # Callout for variable CM before fixed store cost
        if row["segment"] == "Night":
            ax.annotate(
                f"Var. CM before\nstore cost: +₹{row['var_cm_per_order']:.2f}",
                xy=(3.5, row["var_cm_per_order"]),
                xytext=(2.35, 132),
                fontsize=8.5,
                fontweight="bold",
                color=PALETTE["pos"],
                bbox=dict(boxstyle="round,pad=0.3", fc="#f0fdf4", ec="#86efac"),
                arrowprops=dict(arrowstyle="->", color=PALETTE["pos"], lw=1.2),
            )

    fig.suptitle(
        "Unit Economics Waterfall per Delivered Order (Since Launch: Weeks 9–16)",
        fontsize=13.5, fontweight="bold", y=1.01
    )
    plt.figtext(
        0.5, -0.02,
        "Source: Cleaned Zippto orders (delivered_orders_clean.csv) & cost_sheet.json. Night store cost = ₹2,300 × 16 stores × 56 nights = ₹20.61L.",
        ha="center", fontsize=8.5, color=PALETTE["muted"]
    )
    plt.tight_layout()
    fig.savefig(CHART_DIR / "m2_margin_waterfall.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_city_hour_chart(city_hb: pd.DataFrame, hourly_night: pd.DataFrame):
    pivot = (
        city_hb.pivot(index="city", columns="hour_band", values="cm_per_order")
        .reindex(columns=HOUR_BAND_ORDER)
        .loc[["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]]
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})

    sns.heatmap(
        pivot, annot=True, fmt=".1f", cmap="RdYlGn", center=0,
        linewidths=0.6, cbar_kws={"label": "CM / order (₹)"},
        ax=ax1, vmin=-110, vmax=110, annot_kws={"fontsize": 9.5, "fontweight": "bold"}
    )
    ax1.set_title("Contribution Margin per Order (₹)\nCity × Hour Band (Since Launch)", fontsize=11.5, fontweight="bold", pad=10)
    ax1.set_xlabel("")
    ax1.set_ylabel("")
    ax1.set_xticklabels([c.replace(" (", "\n(") for c in pivot.columns], rotation=0, fontsize=8.5)

    # Right panel: Hourly night volume vs Variable CM (fixed cost allocated pro-rata by hour volume inside each store-night)
    x = np.arange(len(hourly_night))
    bars = ax2.bar(
        x, hourly_night["cm_per_order"],
        color=[PALETTE["pos"] if v >= 0 else PALETTE["neg"] for v in hourly_night["cm_per_order"]],
        width=0.58, edgecolor="white"
    )
    ax2.axhline(0, color="#334155", linewidth=1)
    for i, r in hourly_night.iterrows():
        y = r["cm_per_order"]
        offset = 3 if y >= 0 else -3
        va = "bottom" if y >= 0 else "top"
        ax2.text(i, y + offset, f"₹{y:.1f}\n(n={int(r['orders']):,})", ha="center", va=va, fontsize=8.5, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{int(h):02d}:00–{int(h)+1:02d}:00" for h in hourly_night["hour_ist"]], fontsize=9)
    ax2.set_ylabel("CM / order (₹, store cost allocated by hour volume)")
    ax2.set_title("Night CM/Order by Single Hour (IST)\nVolume Collapse Drives 02–04 AM Losses", fontsize=11.5, fontweight="bold", pad=10)
    ax2.set_ylim(-145, 70)
    ax2.grid(axis="x", visible=False)

    plt.figtext(
        0.5, -0.02,
        "Note: Fixed night store cost (₹2,300/store-night) is allocated to each night hour strictly in proportion to that hour's order share.",
        ha="center", fontsize=8.5, color=PALETTE["muted"]
    )
    plt.tight_layout()
    fig.savefig(CHART_DIR / "m2_cm_by_hour_city.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_store_breakeven_chart(store_df: pd.DataFrame, avg_breakeven: float):
    s = store_df.sort_values("orders_per_store_night", ascending=True).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(11, 6.2))

    colors = [PALETTE["pos"] if v >= 0 else PALETTE["neg"] for v in s["cm_per_night_order"]]
    ax.barh(s["store_id"], s["orders_per_store_night"], color=colors, height=0.68, edgecolor="white")
    ax.axvline(avg_breakeven, color=PALETTE["night"], linestyle="--", linewidth=1.8,
               label=f"Network breakeven ≈ {avg_breakeven:.1f} orders/store-night")

    for i, r in s.iterrows():
        ax.text(
            r["orders_per_store_night"] + 0.6, i,
            f"{r['orders_per_store_night']:.1f}/night  |  CM: ₹{r['cm_per_night_order']:+.2f}/ord  ({r['city']})",
            va="center", fontsize=8.5, color="#1e293b", fontweight="medium"
        )

    ax.set_xlim(0, s["orders_per_store_night"].max() + 20)
    ax.set_xlabel("Average delivered night orders per store-night (56 nights)")
    ax.set_title(
        "All 16 Night-Enabled Stores: Actual Orders vs Breakeven Threshold",
        fontsize=13, fontweight="bold", pad=12
    )
    ax.legend(loc="lower right", frameon=True)
    ax.grid(axis="y", visible=False)
    plt.tight_layout()
    fig.savefig(CHART_DIR / "m2_store_breakeven.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_weekly_trend_chart(wk_df: pd.DataFrame):
    fig, ax1 = plt.subplots(figsize=(10.5, 4.9))
    x = wk_df["week_num"]

    bars = ax1.bar(x, wk_df["night_orders"], color="#93c5fd", width=0.55, label="Night orders", edgecolor="white")
    for xi, yi in zip(x, wk_df["night_orders"]):
        ax1.text(xi, yi + 90, f"{int(yi):,}", ha="center", va="bottom", fontsize=8.2, color="#1e3a8a")

    ax1.set_xlabel("Week number (Week 9 = Launch week, 28 Sep 2026)")
    ax1.set_ylabel("Night orders", color="#1e3a8a")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"W{int(w)}" for w in x])
    ax1.set_ylim(0, wk_df["night_orders"].max() * 1.22)
    ax1.grid(axis="x", visible=False)

    ax2 = ax1.twinx()
    ax2.plot(x, wk_df["cm_per_night_order"], color=PALETTE["neg"], marker="o", linewidth=2.4, markersize=7, label="Night CM / order (₹)")
    ax2.axhline(0, color="#334155", linestyle="--", linewidth=1.0)
    for xi, yi in zip(x, wk_df["cm_per_night_order"]):
        ax2.text(xi, yi + (3.2 if yi < 0 else 2.5), f"₹{yi:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=PALETTE["neg"])
    ax2.set_ylabel("Contribution Margin / night order (₹)", color=PALETTE["neg"])
    ax2.set_ylim(-55, 20)
    ax2.grid(False)

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

    plt.title("Weekly Night Order Volume & Contribution Margin per Order (Weeks 9–16)", fontsize=12.5, fontweight="bold", pad=12)
    plt.tight_layout()
    fig.savefig(CHART_DIR / "m2_weekly_cm_trend.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    deliv = pd.read_csv(OUT_DIR / "delivered_orders_clean.csv")
    stores = pd.read_csv(ROOT / "stores.csv")
    post = deliv[deliv["since_launch"] == True].copy()
    post["hour_band"] = post["hour_ist"].map(map_hour_band)
    post["goods_rev"] = post["gmv"] - post["discount"]
    post["net_rev"] = GROSS_MARGIN_RATE * post["goods_rev"] + post["delivery_fee"]
    post["var_cost"] = post["rider_cost_per_order"] + PACKAGING_COST
    post["var_cm"] = post["net_rev"] - post["var_cost"]

    night_stores = stores[stores["night_enabled"] == True]
    total_night_store_cost = len(night_stores) * NUM_NIGHTS * NIGHT_STORE_COST  # 16 * 56 * 2300 = 2,060,800

    # 1. Night vs Day waterfall summary
    night_df = post[post["is_night"] == True]
    day_df = post[post["is_night"] == False]
    night_row = compute_waterfall_row(night_df, total_night_store_cost, "Night")
    day_row = compute_waterfall_row(day_df, 0.0, "Day")
    summary_dn = pd.DataFrame([night_row, day_row])
    summary_dn.to_csv(OUT_DIR / "m2_summary_day_night.csv", index=False)

    # 2. Hour-band breakdown (fixed night store cost allocated pro-rata across night orders)
    night_store_cost_per_ord = total_night_store_cost / len(night_df)
    post["alloc_store_cost"] = np.where(post["is_night"], night_store_cost_per_ord, 0.0)
    post["cm_alloc"] = post["var_cm"] - post["alloc_store_cost"]

    hb = (
        post.groupby("hour_band", as_index=False)
        .agg(
            orders=("order_id", "count"),
            aov_gmv=("gmv", "mean"),
            discount_per_order=("discount", "mean"),
            delivery_fee_per_order=("delivery_fee", "mean"),
            net_rev_per_order=("net_rev", "mean"),
            rider_cost_per_order=("rider_cost_per_order", "mean"),
            var_cm_per_order=("var_cm", "mean"),
            alloc_store_cost_per_order=("alloc_store_cost", "mean"),
            cm_per_order=("cm_alloc", "mean"),
            total_cm=("cm_alloc", "sum"),
            on_time_pct=("is_on_time", lambda s: 100 * s.mean()),
            refund_rate_pct=("refund_amount", lambda s: 0.0),  # replaced below
        )
    )
    rr_hb = post.groupby("hour_band").apply(lambda d: 100 * d["refund_amount"].sum() / d["gmv"].sum(), include_groups=False)
    hb["refund_rate_pct"] = hb["hour_band"].map(rr_hb)
    hb["packaging_per_order"] = PACKAGING_COST
    hb["hour_band"] = pd.Categorical(hb["hour_band"], categories=HOUR_BAND_ORDER, ordered=True)
    hb = hb.sort_values("hour_band").reset_index(drop=True)
    hb.to_csv(OUT_DIR / "m2_by_hour_band.csv", index=False)

    # 3. City x Hour band breakdown (within each city, allocate that city's 224 store-nights = Rs 515,200 to its night orders)
    city_night_counts = night_df.groupby("city").size()
    city_fixed_per_ord = (4 * NUM_NIGHTS * NIGHT_STORE_COST) / city_night_counts
    post["city_alloc_store_cost"] = np.where(
        post["is_night"], post["city"].map(city_fixed_per_ord), 0.0
    )
    post["city_cm_alloc"] = post["var_cm"] - post["city_alloc_store_cost"]

    city_hb = (
        post.groupby(["city", "hour_band"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            aov_gmv=("gmv", "mean"),
            net_rev_per_order=("net_rev", "mean"),
            rider_cost_per_order=("rider_cost_per_order", "mean"),
            var_cm_per_order=("var_cm", "mean"),
            store_cost_per_order=("city_alloc_store_cost", "mean"),
            cm_per_order=("city_cm_alloc", "mean"),
            total_cm=("city_cm_alloc", "sum"),
        )
    )
    city_hb["hour_band"] = pd.Categorical(city_hb["hour_band"], categories=HOUR_BAND_ORDER, ordered=True)
    city_hb = city_hb.sort_values(["city", "hour_band"]).reset_index(drop=True)
    city_hb.to_csv(OUT_DIR / "m2_by_city_hour_band.csv", index=False)

    # 4. Single-hour night breakdown (00, 01, 02, 03 IST)
    hourly_night = (
        night_df.groupby("hour_ist", as_index=False)
        .agg(
            orders=("order_id", "count"),
            aov_gmv=("gmv", "mean"),
            net_rev_per_order=("net_rev", "mean"),
            var_cm_per_order=("var_cm", "mean"),
        )
    )
    # Allocate fixed cost per night order using actual store-night fixed cost pool
    hourly_night["store_cost_per_order"] = night_store_cost_per_ord
    # Wait: better check! In a store-night, each open hour actually burns Rs 575 (= 2300 / 4 hours) of store cost!
    hourly_night["cm_per_order_equal_hr"] = (
        hourly_night["var_cm_per_order"]
        - (total_night_store_cost / 4.0) / hourly_night["orders"]
    )
    # For the chart, show EQUAL per-hour fixed cost (Rs 575/store-hour) — true marginal decision view!
    # Wait: also keep pro-rata for reference!
    hourly_night["store_cost_equal_hr_per_ord"] = (total_night_store_cost / 4.0) / hourly_night["orders"]
    hourly_night["cm_per_order"] = hourly_night["cm_per_order_equal_hr"]
    hourly_night["total_cm_equal_hr"] = hourly_night["orders"] * hourly_night["var_cm_per_order"] - (total_night_store_cost / 4.0)
    hourly_night["cm_per_order_prorata"] = hourly_night["var_cm_per_order"] - night_store_cost_per_ord
    hourly_night.to_csv(OUT_DIR / "m2_night_by_hour.csv", index=False)

    # 5. Store-level night profitability (all 16 night-enabled stores)
    st_fixed = NUM_NIGHTS * NIGHT_STORE_COST  # Rs 128,800 per store over 8 weeks
    store_df = (
        night_df.groupby(["store_id", "city"], as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            aov_gmv=("gmv", "mean"),
            net_rev_per_order=("net_rev", "mean"),
            var_cm_per_order=("var_cm", "mean"),
            total_var_cm=("var_cm", "sum"),
        )
    )
    store_df["orders_per_store_night"] = store_df["night_orders"] / NUM_NIGHTS
    store_df["fixed_store_cost"] = st_fixed
    store_df["store_cost_per_order"] = st_fixed / store_df["night_orders"]
    store_df["total_cm"] = store_df["total_var_cm"] - st_fixed
    store_df["cm_per_night_order"] = store_df["total_cm"] / store_df["night_orders"]
    store_df["breakeven_orders_per_night"] = NIGHT_STORE_COST / store_df["var_cm_per_order"]
    store_df = store_df.sort_values("cm_per_night_order", ascending=False).reset_index(drop=True)
    store_df.to_csv(OUT_DIR / "m2_by_store_night.csv", index=False)

    # 6. Weekly night trend (Weeks 9-16)
    weekly_fixed = len(night_stores) * 7 * NIGHT_STORE_COST  # 16 * 7 * 2300 = Rs 257,600 / week
    wk_df = (
        night_df.groupby("week_num", as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            aov_gmv=("gmv", "mean"),
            net_rev_per_order=("net_rev", "mean"),
            var_cm_per_order=("var_cm", "mean"),
            total_var_cm=("var_cm", "sum"),
            avg_delivery_fee=("delivery_fee", "mean"),
        )
    )
    wk_df["orders_per_store_night"] = wk_df["night_orders"] / (len(night_stores) * 7)
    wk_df["fixed_store_cost"] = weekly_fixed
    wk_df["store_cost_per_order"] = weekly_fixed / wk_df["night_orders"]
    wk_df["total_cm"] = wk_df["total_var_cm"] - weekly_fixed
    wk_df["cm_per_night_order"] = wk_df["total_cm"] / wk_df["night_orders"]
    wk_df.to_csv(OUT_DIR / "m2_by_week_night.csv", index=False)

    # 7. Actionable CFO What-If Scenarios (all assuming order demand held constant, explicitly noted!)
    avg_var_cm = night_row["var_cm_per_order"]
    network_breakeven = NIGHT_STORE_COST / avg_var_cm

    # Scenario A: Keep night stores open only 00:00-02:00 IST (cut 02:00-04:00, saving 50% fixed store cost)
    s_a_orders = night_df[night_df["hour_ist"].isin([0, 1])]
    s_a_cm = s_a_orders["var_cm"].sum() - (total_night_store_cost / 2.0)

    # Scenario B: Keep only profitable / near-breakeven cities (Bengaluru + Mumbai, shut down Hyd + Gur)
    s_b_orders = night_df[night_df["city"].isin(["Bengaluru", "Mumbai"])]
    s_b_cm = s_b_orders["var_cm"].sum() - (total_night_store_cost / 2.0)

    # Scenario C: Consolidate Hyderabad & Gurugram from 4 -> 2 night stores each (retain 80% or 100% demand)
    s_c_saved_cost = 4 * NUM_NIGHTS * NIGHT_STORE_COST  # Rs 515,200 saved
    s_c_cm_100 = night_row["total_cm"] + s_c_saved_cost
    s_c_orders_85_hg = (
        night_df[night_df["city"].isin(["Bengaluru", "Mumbai"])]["var_cm"].sum()
        + 0.85 * night_df[night_df["city"].isin(["Hyderabad", "Gurugram"])]["var_cm"].sum()
    )
    s_c_cm_85 = s_c_orders_85_hg - (12 * NUM_NIGHTS * NIGHT_STORE_COST)

    # Scenario D: Restore Rs 25 delivery fee on free_delivery orders (zero demand drop = upper bound)
    zero_fee_night = int((night_df["delivery_fee"] == 0).sum())
    s_d_cm_upper = night_row["total_cm"] + zero_fee_night * 25.0

    # Generate all 4 charts
    make_waterfall_chart(night_row, day_row)
    # Fix subtitle wording on hour chart to match equal-hour cost allocation!
    # Let's update hourly_night chart directly with clear labels:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
    pivot = (
        city_hb.pivot(index="city", columns="hour_band", values="cm_per_order")
        .reindex(columns=HOUR_BAND_ORDER)
        .loc[["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]]
    )
    sns.heatmap(
        pivot, annot=True, fmt=".1f", cmap="RdYlGn", center=0,
        linewidths=0.6, cbar_kws={"label": "CM / order (₹)"},
        ax=ax1, vmin=-110, vmax=110, annot_kws={"fontsize": 9.5, "fontweight": "bold"}
    )
    ax1.set_title("Contribution Margin per Order (₹)\nCity × Hour Band (Since Launch)", fontsize=11.5, fontweight="bold", pad=10)
    ax1.set_xlabel("")
    ax1.set_ylabel("")
    ax1.set_xticklabels([c.replace(" (", "\n(") for c in pivot.columns], rotation=0, fontsize=8.5)

    x = np.arange(len(hourly_night))
    ax2.bar(
        x, hourly_night["cm_per_order_equal_hr"],
        color=[PALETTE["pos"] if v >= 0 else PALETTE["neg"] for v in hourly_night["cm_per_order_equal_hr"]],
        width=0.58, edgecolor="white"
    )
    ax2.axhline(0, color="#334155", linewidth=1)
    for i, r in hourly_night.iterrows():
        y = r["cm_per_order_equal_hr"]
        offset = 3 if y >= 0 else -3.5
        va = "bottom" if y >= 0 else "top"
        ax2.text(i, y + offset, f"₹{y:+.1f}\n(n={int(r['orders']):,})", ha="center", va=va, fontsize=8.5, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{int(h):02d}–{int(h)+1:02d}" for h in hourly_night["hour_ist"]], fontsize=9.5)
    ax2.set_ylabel("CM / order (₹, at ₹575/store-hour fixed cost)")
    ax2.set_title("Night CM/Order by Hour (IST)\n00–01 AM Profitable; 02–04 AM Bleeds Cash", fontsize=11.5, fontweight="bold", pad=10)
    ax2.set_ylim(-155, 45)
    ax2.grid(axis="x", visible=False)
    plt.figtext(
        0.5, -0.02,
        "Left: each city's ₹5.15L night store cost allocated across that city's night orders. Right: ₹2,300/store-night split evenly as ₹575/store-hour.",
        ha="center", fontsize=8.5, color=PALETTE["muted"]
    )
    plt.tight_layout()
    fig.savefig(CHART_DIR / "m2_cm_by_hour_city.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    make_store_breakeven_chart(store_df, network_breakeven)
    make_weekly_trend_chart(wk_df)

    # ------------------------------------------------------------------
    # Write M2 markdown report
    # ------------------------------------------------------------------
    profitable_stores = int((store_df["cm_per_night_order"] >= 0).sum())
    losing_stores = len(store_df) - profitable_stores

    md = [
        "# M2 — Unit Economics Analysis",
        "",
        "**Bottom line: Are night orders margin-positive?**",
        f"> **No — on a fully loaded basis, night orders lose ₹{abs(night_row['cm_per_order']):.2f} per order (−₹{abs(night_row['total_cm']):,.0f} over 8 weeks).** "
        f"However, they are **strongly margin-positive before fixed store cost (+₹{night_row['var_cm_per_order']:.2f}/order)**. "
        f"Night loses money solely because average volume (**{len(night_df) / (16 * NUM_NIGHTS):.1f}** orders/store-night) sits below the breakeven threshold of **{network_breakeven:.1f}** orders/store-night.",
        "",
        "## 1. Per-Order Margin Waterfall (Since Launch: Weeks 9–16)",
        "",
        "| Line Item (₹ / delivered order) | Night (00–04 IST) | Day (All Other Hours) | Gap (Night − Day) |",
        "| :--- | ---: | ---: | ---: |",
        f"| Orders | {night_row['orders']:,} | {day_row['orders']:,} | — |",
        f"| Gross GMV (AOV) | ₹{night_row['gmv_per_order']:.2f} | ₹{day_row['gmv_per_order']:.2f} | ₹{night_row['gmv_per_order'] - day_row['gmv_per_order']:+.2f} |",
        f"| − Discount | −₹{night_row['discount_per_order']:.2f} | −₹{day_row['discount_per_order']:.2f} | ₹{-(night_row['discount_per_order'] - day_row['discount_per_order']):+.2f} |",
        f"| **Gross margin on goods (22%)** | **₹{night_row['gm_goods_per_order']:.2f}** | **₹{day_row['gm_goods_per_order']:.2f}** | ₹{night_row['gm_goods_per_order'] - day_row['gm_goods_per_order']:+.2f} |",
        f"| + Delivery fee collected | +₹{night_row['delivery_fee_per_order']:.2f} | +₹{day_row['delivery_fee_per_order']:.2f} | ₹{night_row['delivery_fee_per_order'] - day_row['delivery_fee_per_order']:+.2f} |",
        f"| **= Net Revenue** | **₹{night_row['net_rev_per_order']:.2f}** | **₹{day_row['net_rev_per_order']:.2f}** | ₹{night_row['net_rev_per_order'] - day_row['net_rev_per_order']:+.2f} |",
        f"| − Rider cost | −₹{night_row['rider_cost_per_order']:.2f} | −₹{day_row['rider_cost_per_order']:.2f} | ₹{-(night_row['rider_cost_per_order'] - day_row['rider_cost_per_order']):+.2f} |",
        f"| − Packaging | −₹{night_row['packaging_per_order']:.2f} | −₹{day_row['packaging_per_order']:.2f} | ₹0.00 |",
        f"| **= Variable CM (before fixed store cost)** | **+₹{night_row['var_cm_per_order']:.2f}** | **+₹{day_row['var_cm_per_order']:.2f}** | ₹{night_row['var_cm_per_order'] - day_row['var_cm_per_order']:+.2f} |",
        f"| − Night store fixed cost (₹2,300/store-night) | −₹{night_row['store_cost_per_order']:.2f} | ₹0.00 | −₹{night_row['store_cost_per_order']:.2f} |",
        f"| **= Contribution Margin / Order** | **₹{night_row['cm_per_order']:+.2f}** | **₹{day_row['cm_per_order']:+.2f}** | **₹{night_row['cm_per_order'] - day_row['cm_per_order']:+.2f}** |",
        f"| **Total Contribution Margin (8 weeks)** | **−₹{abs(night_row['total_cm']):,.2f}** | **+₹{day_row['total_cm']:,.2f}** | — |",
        "",
        "![Margin Waterfall](charts/m2_margin_waterfall.png)",
        "",
        "## 2. Profitability by Hour Band (Since Launch)",
        "",
        "| Hour Band (IST) | Orders | AOV (₹) | Net Rev (₹) | Rider (₹) | Var CM (₹) | Fixed Store (₹) | CM / Order (₹) | Total CM (₹) | On-Time % | Refund % |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for _, r in hb.iterrows():
        md.append(
            f"| {r['hour_band']} | {int(r['orders']):,} | ₹{r['aov_gmv']:.2f} | ₹{r['net_rev_per_order']:.2f} | "
            f"₹{r['rider_cost_per_order']:.2f} | ₹{r['var_cm_per_order']:+.2f} | ₹{r['alloc_store_cost_per_order']:.2f} | "
            f"**₹{r['cm_per_order']:+.2f}** | ₹{r['total_cm']:+,.0f} | {r['on_time_pct']:.1f}% | {r['refund_rate_pct']:.2f}% |"
        )

    md.extend([
        "",
        "## 3. Night Hour-by-Hour View (Equal Fixed Store Cost = ₹575/store-hour)",
        "",
        "| Hour (IST) | Orders | Var CM / Order | Fixed Cost / Order | CM / Order | Total CM (8 wks) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for _, r in hourly_night.iterrows():
        md.append(
            f"| {int(r['hour_ist']):02d}:00–{int(r['hour_ist'])+1:02d}:00 | {int(r['orders']):,} | "
            f"₹{r['var_cm_per_order']:+.2f} | ₹{r['store_cost_equal_hr_per_ord']:.2f} | "
            f"**₹{r['cm_per_order_equal_hr']:+.2f}** | ₹{r['total_cm_equal_hr']:+,.0f} |"
        )

    md.extend([
        "",
        "![City x Hour Band & Night Hours](charts/m2_cm_by_hour_city.png)",
        "",
        "## 4. Store-Level Reality (16 Night-Enabled Stores)",
        f"- **{profitable_stores} of 16** night-enabled stores are already **margin-positive** at night; **{losing_stores} of 16** lose money.",
        f"- Network breakeven is **{network_breakeven:.1f} orders/store-night** (₹2,300 ÷ ₹{avg_var_cm:.2f}).",
        "",
        "| Store | City | Orders | Orders / Night | Breakeven / Night | Var CM / Ord | Fixed / Ord | CM / Order | Total CM (8 wks) |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for _, r in store_df.iterrows():
        md.append(
            f"| `{r['store_id']}` | {r['city']} | {int(r['night_orders']):,} | {r['orders_per_store_night']:.1f} | "
            f"{r['breakeven_orders_per_night']:.1f} | ₹{r['var_cm_per_order']:+.2f} | ₹{r['store_cost_per_order']:.2f} | "
            f"**₹{r['cm_per_night_order']:+.2f}** | ₹{r['total_cm']:+,.0f} |"
        )

    md.extend([
        "",
        "![Store Breakeven](charts/m2_store_breakeven.png)",
        "",
        "## 5. Weekly Night Trend (Weeks 9–16)",
        "",
        "| Week | Night Orders | Orders / Store-Night | Avg Deliv. Fee | Var CM / Ord | Fixed / Ord | CM / Order | Total CM |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for _, r in wk_df.iterrows():
        md.append(
            f"| W{int(r['week_num'])} | {int(r['night_orders']):,} | {r['orders_per_store_night']:.1f} | "
            f"₹{r['avg_delivery_fee']:.2f} | ₹{r['var_cm_per_order']:+.2f} | ₹{r['store_cost_per_order']:.2f} | "
            f"**₹{r['cm_per_night_order']:+.2f}** | ₹{r['total_cm']:+,.0f} |"
        )

    md.extend([
        "",
        "![Weekly Night Trend](charts/m2_weekly_cm_trend.png)",
        "",
        "## 6. High-Level Strategic Levers (8-Week Impact Estimate)",
        "",
        "| Lever | Est. 8-Week Night CM | Change vs Status Quo | Key Caveat |",
        "| :--- | ---: | ---: | :--- |",
        f"| Status quo (16 stores, 00–04 AM, 50% free delivery) | ₹{night_row['total_cm']:+,.0f} | — | Current baseline |",
        f"| **A. Trim hours to 00:00–02:00 IST** (if store cost scales hourly) | **₹{s_a_cm:+,.0f}** | **₹{s_a_cm - night_row['total_cm']:+,.0f}** | Assumes 50% of fixed night cost is saved & no demand shift |",
        f"| **B. Keep Bengaluru + Mumbai only** (close Hyd + Gur night) | **₹{s_b_cm:+,.0f}** | **₹{s_b_cm - night_row['total_cm']:+,.0f}** | Gives up 10,300 orders & potential habit-building |",
        f"| **C. Consolidate Hyd & Gur 4 → 2 stores each** (85% demand retained) | **₹{s_c_cm_85:+,.0f}** | **₹{s_c_cm_85 - night_row['total_cm']:+,.0f}** | Delivery radius & SLA risk; 100% retention gives ₹{s_c_cm_100:+,.0f} |",
        f"| **D. End free-delivery waiver** (upper bound, 0% demand drop) | **₹{s_d_cm_upper:+,.0f}** | **₹{s_d_cm_upper - night_row['total_cm']:+,.0f}** | Real impact depends on M4 price elasticity / lift |",
        "",
        "*Note: Exact net effect of ending free delivery is quantified rigorously in **M4 (Experiment Readout)**.*",
    ])

    (REPORT_DIR / "M2_unit_economics.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # Console print of key highlights
    print("=" * 72)
    print("M2 UNIT ECONOMICS COMPLETE")
    print("=" * 72)
    print(f"Night var CM (before store cost):  +₹{night_row['var_cm_per_order']:.2f}/ord")
    print(f"Night store cost:                  -₹{night_row['store_cost_per_order']:.2f}/ord")
    print(f"Night fully-loaded CM:             ₹{night_row['cm_per_order']:+.2f}/ord (Total: ₹{night_row['total_cm']:+,.2f})")
    print(f"Day fully-loaded CM:               ₹{day_row['cm_per_order']:+.2f}/ord (Total: ₹{day_row['total_cm']:+,.2f})")
    print(f"Network breakeven orders/st-night: {network_breakeven:.1f}")
    print(f"Profitable night stores:           {profitable_stores} / {len(store_df)}")
    print("\nHourly Night (equal ₹575/store-hour fixed cost):")
    print(hourly_night[["hour_ist", "orders", "var_cm_per_order", "store_cost_equal_hr_per_ord", "cm_per_order_equal_hr", "total_cm_equal_hr"]].to_string(index=False))
    print("\nWeekly Night Trend:")
    print(wk_df[["week_num", "night_orders", "orders_per_store_night", "cm_per_night_order", "total_cm"]].to_string(index=False))
    print("\nCharts saved to report/charts/ and report written to report/M2_unit_economics.md")


if __name__ == "__main__":
    main()
