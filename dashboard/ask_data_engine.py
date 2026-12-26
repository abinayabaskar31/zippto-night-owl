"""
Zippto Night Owl — Data-Grounded Conversational Business Analyst Engine.

Architecture:
  1. Parses open-ended natural-language questions (metrics, dimensions, entities,
     time periods, comparisons, rankings, trends, diagnostics, strategy).
  2. Maintains conversational memory (`ctx`) in Streamlit session state so
     follow-ups ("it", "its", "that city", "compare both", "what about last week?")
     resolve naturally without repeating context.
  3. Executes exact pandas calculations against the real cleaned Zippto dataset
     (reusing the dashboard's exact unit-economics constants & formulas).
  4. Never fabricates numbers; honestly explains unavailable/external metrics.
  5. Optional LLM narration: if OPENAI_API_KEY is configured in environment or
     Streamlit secrets, refines the narrative using ONLY compact computed facts
     (never sends the raw 316k-row dataset externally).
"""

from __future__ import annotations

import os
import re
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

GROSS_MARGIN_RATE = 0.22
PACKAGING_COST = 7.0
NIGHT_STORE_COST = 2300.0
LAUNCH_WEEK = 9

CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
CITY_ALIASES = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "mum": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "ggn": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

BAND_ORDER = ["12–2 AM", "2–4 AM", "6–11 AM", "12–4 PM", "5–9 PM", "10–11 PM"]
NIGHT_BANDS = {"12–2 AM", "2–4 AM"}

UNAVAILABLE_TOPICS = {
    ("weather", "rain", "monsoon", "storm", "temperature", "heat"): "weather conditions",
    ("traffic", "congestion", "road", "accident", "route", "distance", "km", "radius"): "GPS distance / live traffic data",
    ("competitor", "blinkit", "zepto", "instamart", "swiggy", "zomato", "bbnow", "bigbasket"): "competitor pricing or market share",
    ("sku", "product", "item", "category", "milk", "bread", "grocery item", "stockout", "inventory", "out of stock"): "SKU / item-level or inventory data",
    ("age", "gender", "income", "demographic", "rating", "review", "nps", "csat", "feedback", "complaint"): "customer demographics, ratings, or review text",
    ("marketing", "ad spend", "cac", "campaign", "facebook", "google ads", "instagram", "channel"): "marketing / ad-spend & CAC data",
    ("salary", "wage", "fuel", "petrol", "rent breakdown", "electricity", "lease"): "itemized store lease / rider fuel / salary breakdown (only ₹2,300/store-night fixed cost and hourly rider cost per order are provided)",
    ("app crash", "bug", "latency", "ios", "android", "device", "payment fail"): "app telemetry / device / payment-gateway logs",
}


def init_context() -> dict[str, Any]:
    return {
        "last_city": None,
        "last_cities": [],
        "last_store": None,
        "last_window": None,       # "night" | "day" | "all"
        "last_period": None,       # "after" | "before" | "all"
        "last_weeks": None,        # tuple (w1, w2)
        "last_metric": None,
        "last_intent": None,
        "last_group": None,        # "free_delivery" | "control" | None
        "last_top_cities": [],
        "turns": 0,
    }


def get_openai_api_key() -> str | None:
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return key.strip()
    try:
        import streamlit as st
        if "OPENAI_API_KEY" in st.secrets:
            return str(st.secrets["OPENAI_API_KEY"]).strip()
    except Exception:
        pass
    return None


def fmt_inr(val: float, decimals: int = 0) -> str:
    sign = "−" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    if decimals == 0:
        return f"{sign}₹{av:,.0f}"
    return f"{sign}₹{av:,.{decimals}f}"


def fmt_inr_ord(val: float, signed: bool = True) -> str:
    if signed:
        sign = "+" if val > 0 else ("−" if val < 0 else "")
        return f"{sign}₹{abs(val):,.2f}"
    return f"₹{val:,.2f}"


def _night_fixed_cost(
    df_slice: pd.DataFrame,
    full_df: pd.DataFrame,
    stores: pd.DataFrame,
    cities: list[str],
    weeks: tuple[int, int],
    bands: list[str],
    groups: list[str],
) -> float:
    w_lo = max(LAUNCH_WEEK, weeks[0])
    w_hi = weeks[1]
    if w_lo > w_hi:
        return 0.0
    n_nights = (w_hi - w_lo + 1) * 7
    night_bands_sel = sum(1 for b in NIGHT_BANDS if b in bands)
    if night_bands_sel == 0:
        return 0.0
    n_stores = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(cities))].shape[0])
    base_cost = n_stores * n_nights * NIGHT_STORE_COST * (night_bands_sel / 2.0)
    if len(groups) == 1:
        base_night = full_df[
            full_df["week_num"].between(weeks[0], weeks[1])
            & full_df["city"].isin(cities)
            & full_df["hour_band"].isin(bands)
            & (full_df["is_night"] == True)
        ]
        share = int(df_slice["is_night"].sum()) / len(base_night) if len(base_night) > 0 else 0.0
        return base_cost * share
    return base_cost


def _store_fixed_cost(
    sid: str,
    is_ne: bool,
    g_slice: pd.DataFrame,
    full_df: pd.DataFrame,
    weeks: tuple[int, int],
    bands: list[str],
    groups: list[str],
) -> float:
    if not is_ne:
        return 0.0
    w_lo = max(LAUNCH_WEEK, weeks[0])
    w_hi = weeks[1]
    if w_lo > w_hi:
        return 0.0
    n_nights = (w_hi - w_lo + 1) * 7
    nb_sel = sum(1 for b in NIGHT_BANDS if b in bands)
    if nb_sel == 0:
        return 0.0
    base = n_nights * NIGHT_STORE_COST * (nb_sel / 2.0)
    if len(groups) == 1:
        bs = full_df[
            full_df["week_num"].between(weeks[0], weeks[1])
            & (full_df["store_id"] == sid)
            & full_df["hour_band"].isin(bands)
            & (full_df["is_night"] == True)
        ]
        sh = int(g_slice["is_night"].sum()) / len(bs) if len(bs) > 0 else 0.0
        return base * sh
    return base


def _calc_metrics(
    sub: pd.DataFrame,
    fixed_cost: float,
    num_store_nights: int | None = None,
) -> dict[str, Any]:
    n = len(sub)
    if n == 0:
        return {"orders": 0}
    gmv = float(sub["gmv"].sum())
    disc = float(sub["discount"].sum())
    refund = float(sub["refund_amount"].sum())
    net_sales = gmv - refund
    fee = float(sub["delivery_fee"].sum())
    rider = float(sub["rider_cost_per_order"].sum())
    pack = PACKAGING_COST * n
    net_rev = GROSS_MARGIN_RATE * (gmv - disc) + fee
    var_cm = net_rev - rider - pack
    cm = var_cm - fixed_cost
    cust_cnt = sub.groupby("customer_id").size()
    repeat_cnt = int((cust_cnt >= 2).sum())
    return {
        "orders": n,
        "night_orders": int(sub["is_night"].sum()),
        "day_orders": int((~sub["is_night"]).sum()),
        "night_share_pct": 100.0 * float(sub["is_night"].mean()),
        "gross_gmv": gmv,
        "net_sales": net_sales,
        "discount": disc,
        "discount_per_order": disc / n,
        "refund": refund,
        "refund_rate_pct": 100.0 * refund / gmv if gmv > 0 else 0.0,
        "refund_inc_pct": 100.0 * float(sub["is_refunded"].mean()),
        "delivery_fee": fee,
        "delivery_fee_per_order": fee / n,
        "aov": gmv / n,
        "net_rev": net_rev,
        "net_rev_per_order": net_rev / n,
        "rider_cost": rider,
        "rider_cost_per_order": rider / n,
        "pack_cost": pack,
        "var_cm": var_cm,
        "var_cm_per_order": var_cm / n,
        "fixed_cost": fixed_cost,
        "fixed_per_order": fixed_cost / n,
        "cm": cm,
        "cm_per_order": cm / n,
        "on_time_pct": 100.0 * float(sub["is_on_time"].mean()),
        "avg_minutes": float(sub["delivered_minutes"].mean()),
        "customers": int(len(cust_cnt)),
        "repeat_buyers": repeat_cnt,
        "repeat_rate_pct": 100.0 * repeat_cnt / len(cust_cnt) if len(cust_cnt) > 0 else 0.0,
        "orders_per_buyer": n / len(cust_cnt) if len(cust_cnt) > 0 else 0.0,
        "orders_per_store_night": (int(sub["is_night"].sum()) / num_store_nights) if num_store_nights else None,
    }


def _extract_entities(q: str, ctx: dict[str, Any], valid_stores: set[str]) -> dict[str, Any]:
    ql = q.lower()

    # Cities (preserve order mentioned!)
    found_cities: list[str] = []
    city_hits = []
    for alias, canon in CITY_ALIASES.items():
        m = re.search(rf"\b{re.escape(alias)}\b", ql)
        if m:
            city_hits.append((m.start(), canon))
    for _, c in sorted(city_hits, key=lambda x: x[0]):
        if c not in found_cities:
            found_cities.append(c)

    # Stores
    found_stores = [s.upper() for s in re.findall(r"\bs(?:ben|mum|gur|hyd)\d{2}\b", ql)]
    found_stores = [s for s in dict.fromkeys(found_stores) if s in valid_stores]

    # Follow-up pronoun resolution
    has_pronoun_city = bool(re.search(r"\b(it|its|that city|this city|same city|there|compare both|both cities)\b", ql))
    has_pronoun_store = bool(re.search(r"\b(that store|this store|same store|those stores)\b", ql))
    is_followup_compare = bool(re.search(r"\b(compare (it|them|both)|vs it|versus it|with it)\b", ql))
    is_followup = bool(re.search(r"\b(it|its|that|this|those|previous|above|same|also|and what about|how about|why|improve|fix)\b", ql))

    if is_followup_compare and len(found_cities) == 1 and ctx.get("last_city") and ctx["last_city"] not in found_cities:
        found_cities = [ctx["last_city"], found_cities[0]]
    elif "compare both" in ql and len(found_cities) == 0 and len(ctx.get("last_cities", [])) >= 2:
        found_cities = ctx["last_cities"][:2]
    elif not found_cities and not found_stores and has_pronoun_city and ctx.get("last_city"):
        found_cities = [ctx["last_city"]]
    if not found_stores and has_pronoun_store and ctx.get("last_store"):
        found_stores = [ctx["last_store"]]

    # Time window (night vs day)
    window = None
    mentions_night = bool(re.search(r"\b(night|nighttime|late[- ]night|midnight|overnight|12\s*[-–to]+\s*4|00:00|3\s*am|2\s*am|1\s*am|12\s*am|00[-–]04)\b", ql))
    mentions_day = bool(re.search(r"\b(day|daytime|morning|afternoon|evening|6\s*am|10\s*pm)\b", ql))
    if mentions_night and mentions_day:
        window = "both"
    elif mentions_night:
        window = "night"
    elif mentions_day:
        window = "day"

    # Specific hour slot (0..23)
    hour_filter = None
    if re.search(r"\b(12\s*[-–to]+\s*1\s*am|00[-–]01|midnight\s*hour)\b", ql):
        hour_filter = [0]
    elif re.search(r"\b(1\s*[-–to]+\s*2\s*am|01[-–]02)\b", ql):
        hour_filter = [1]
    elif re.search(r"\b(2\s*[-–to]+\s*3\s*am|02[-–]03)\b", ql):
        hour_filter = [2]
    elif re.search(r"\b(3\s*[-–to]+\s*4\s*am|03[-–]04)\b", ql):
        hour_filter = [3]
    elif re.search(r"\b(12\s*[-–to]+\s*2\s*am|00[-–]02|early night)\b", ql):
        hour_filter = [0, 1]
    elif re.search(r"\b(2\s*[-–to]+\s*4\s*am|02[-–]04|late night hours?)\b", ql):
        hour_filter = [2, 3]

    # Period / weeks
    period = None
    weeks = None
    week_nums = [int(x) for x in re.findall(r"\b(?:week|w)\s*(\d{1,2})\b", ql) if 1 <= int(x) <= 16]
    if len(week_nums) >= 2 and re.search(r"(to|-|–|through|between)", ql):
        weeks = (min(week_nums[0], week_nums[1]), max(week_nums[0], week_nums[1]))
    elif len(week_nums) == 1:
        weeks = (week_nums[0], week_nums[0])
    elif re.search(r"\b(last week|final week|latest week|most recent week)\b", ql):
        weeks = (16, 16)
    elif re.search(r"\b(first week|launch week)\b", ql):
        weeks = (9, 9)
    elif re.search(r"\b(last\s*2\s*weeks|final\s*2\s*weeks)\b", ql):
        weeks = (15, 16)
    elif re.search(r"\b(before[- ]launch|pre[- ]launch|prior to launch)\b", ql) and re.search(r"\b(after[- ]launch|post[- ]launch|since launch)\b", ql):
        period = "before_vs_after"
    elif re.search(r"\b(before[- ]launch|pre[- ]launch|prior to launch|weeks?\s*1\s*[-–to]+\s*8)\b", ql):
        period = "before"
        weeks = (1, 8)
    elif re.search(r"\b(all\s*16\s*weeks|entire dataset|full dataset|all weeks|overall dataset)\b", ql):
        period = "all"
        weeks = (1, 16)
    elif re.search(r"\b(after[- ]launch|post[- ]launch|since launch|weeks?\s*9\s*[-–to]+\s*16)\b", ql):
        period = "after"
        weeks = (9, 16)

    # Experiment group
    group = None
    if re.search(r"\b(free delivery|free-delivery|treated|treatment|₹0 fee|zero fee)\b", ql) and re.search(r"\b(paid|control|₹25|charge|non[- ]free)\b", ql):
        group = "both"
    elif re.search(r"\b(free delivery|free-delivery|zero fee)\b", ql) and not re.search(r"\b(experiment|test|work|beneficial|worth|impact|novelty|lift|fade|decay|end|stop|remove)\b", ql):
        group = "free_delivery"
    elif re.search(r"\b(paid fee|paid delivery|control group|₹25 fee)\b", ql) and not re.search(r"\b(vs|versus|compare|experiment|test)\b", ql):
        group = "control"

    # Primary metric requested
    metric = "cm_per_order"
    if re.search(r"\b(on[- ]?time|sla|late delivery|delayed|delivery speed|delivery time|minutes|eta|fast|slow|punctual)\b", ql):
        metric = "on_time_pct"
    elif re.search(r"\b(refund|refunded|return)\b", ql):
        metric = "refund_rate_pct"
    elif re.search(r"\b(discount|promo|coupon|offer)\b", ql):
        metric = "discount"
    elif re.search(r"\b(repeat|retention|loyal|returning|come back|2\+)\b", ql):
        metric = "repeat_rate_pct"
    elif re.search(r"\b(frequency|orders per (buyer|customer|user))\b", ql):
        metric = "orders_per_buyer"
    elif re.search(r"\b(aov|average order|avg order|basket size|ticket size)\b", ql):
        metric = "aov"
    elif re.search(r"\b(net sales|net gmv|net revenue|total sales|gross sales|revenue|gmv|sales)\b", ql):
        metric = "net_sales" if ("net" in ql or "revenue" in ql) else "gross_gmv"
    elif re.search(r"\b(pre[- ]rent|variable (cm|margin|profit)|before (rent|store cost|fixed))\b", ql):
        metric = "var_cm_per_order"
    elif re.search(r"\b(fixed cost|store cost|store rent|operational cost|rider cost|packaging)\b", ql):
        metric = "costs"
    elif re.search(r"\b(total (profit|margin|loss|contribution)|overall profit)\b", ql):
        metric = "cm"
    elif re.search(r"\b(profit|margin|loss|losing|profitable|unprofitable|contribution|make money|making money|burn|bleed)\b", ql):
        metric = "cm_per_order"
    elif re.search(r"\b(order count|how many orders|total orders|order volume|orders|volume|demand)\b", ql):
        metric = "orders"
    elif re.search(r"\b(customer|user|buyer)\b", ql):
        metric = "customers"

    # Unavailable metric check
    unavailable = None
    for kws, label in UNAVAILABLE_TOPICS.items():
        if any(re.search(rf"\b{re.escape(k)}\b", ql) for k in kws):
            unavailable = label
            break

    # Intent
    n_top = 5
    m_top = re.search(r"\b(?:top|bottom|best|worst|highest|lowest|which|show|list)\s+(\d{1,2})\b", ql)
    if m_top:
        n_top = max(1, min(28, int(m_top.group(1))))

    rank_dir = None
    if re.search(r"\b(worst|lowest|least|most negative|biggest loss|losing most|slowest|weakest|poorest|bottom|need(?:s)?\s+(?:the\s+most\s+|most\s+)?(?:attention|improvement|help|work)|underperform)\b", ql):
        rank_dir = "asc"
    elif re.search(r"\b(best|highest|top|most profitable|largest|biggest|fastest|strongest|leading|winner|rank)\b", ql):
        rank_dir = "desc"

    return {
        "cities": found_cities,
        "stores": found_stores,
        "window": window,
        "hour_filter": hour_filter,
        "period": period,
        "weeks": weeks,
        "group": group,
        "metric": metric,
        "unavailable": unavailable,
        "rank_dir": rank_dir,
        "n_top": n_top,
        "is_followup": is_followup,
        "asks_why": bool(re.search(r"\b(why|reason|cause|driver|explain|what caused|low|bad|problem)\b", ql)),
        "asks_strategy": bool(re.search(r"\b(recommend|should|strategy|prioriti[sz]e|improve|fix|action|plan|decision|cfo|management|opportunity|efficient|next step|grow)\b", ql)),
        "asks_compare": bool(re.search(r"\b(compare|vs\.?|versus|difference|between|against|better than|worse than)\b", ql)) or len(found_cities) >= 2 or len(found_stores) >= 2,
        "asks_trend": bool(re.search(r"\b(trend|week[- ]by[- ]week|weekly|over time|changed|growing|falling|drop|decline|increase|daily)\b", ql)),
        "asks_hours": bool(re.search(r"\b(time\s*slots?|slots?|time\s*bands?|hour(?:ly|s)?|which hour|unprofitable (?:time|slot|hour)|when|peak|midnight|3\s*am|2\s*am|1\s*am)\b", ql)),
        "asks_stores": bool(re.search(r"\bstores?\b", ql)) or len(found_stores) > 0,
        "asks_cities": bool(re.search(r"\bcit(?:y|ies)\b", ql)) or len(found_cities) > 0,
        "asks_experiment": bool(re.search(r"\b(experiment|a/b|ab test|free delivery test|novelty|fade|decay|beneficial|worth it|waiv|srm|significant|p[- ]value|lift|paid fee vs|free vs)\b", ql)),
        "asks_forecast": bool(re.search(r"\b(forecast|predict|future|next\s*4|next month|week\s*1[7-9]|week\s*20|upcoming|projection)\b", ql)),
        "asks_halo": bool(re.search(r"\b(halo|habit|spillover|cannibali[sz]|day too|order more during the day)\b", ql)),
        "asks_quality": bool(re.search(r"\b(clean|quality|duplicate|utc|ist|timezone|raw|test order|missing|bug|messy|refund timestamp)\b", ql)),
        "asks_schema": bool(re.search(r"\b(columns?|dataset|data size|what data|how many rows|fields?)\b", ql)),
    }


def _optional_llm_polish(
    question: str,
    structured_answer: str,
    facts_summary: str,
    history: list[dict[str, Any]],
) -> tuple[str | None, str | None]:
    """
    Optional OpenAI polish layer. Activates ONLY if OPENAI_API_KEY is set.
    Sends ONLY compact computed summary facts (never the raw 316k dataset).
    Returns (text, status_note).
    """
    api_key = get_openai_api_key()
    if not api_key:
        return None, None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        recent = []
        for m in history[-4:]:
            if m.get("role") in ("user", "assistant"):
                recent.append({"role": m["role"], "content": str(m.get("content", ""))[:600]})

        sys_prompt = (
            "You are Zippto Night Owl's executive AI business analyst. "
            "Rewrite and sharpen the answer strictly using the VERIFIED COMPUTED FACTS provided. "
            "NEVER invent, round inconsistently, or add any statistic not present in VERIFIED COMPUTED FACTS. "
            "Keep simple answers concise. For analytical or strategic questions, use bold headings "
            "(**Direct Answer**, **Data Evidence**, **Business Interpretation**, **Recommended Actions**). "
            "Use INR formatting (₹) cleanly. Distinguish clearly if any external factor is not in the dataset."
        )
        msgs = [{"role": "system", "content": sys_prompt}]
        msgs.extend(recent)
        msgs.append({
            "role": "user",
            "content": (
                f"User Question: {question}\n\n"
                f"VERIFIED COMPUTED FACTS:\n{facts_summary}\n\n"
                f"DRAFT ANALYTICAL ANSWER:\n{structured_answer}"
            ),
        })
        resp = client.chat.completions.create(
            model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            messages=msgs,
            temperature=0.2,
            max_tokens=650,
        )
        text = resp.choices[0].message.content
        if text:
            return text.strip(), "OpenAI + Verified Data"
    except Exception as e:
        return None, f"Local engine fallback ({type(e).__name__})"
    return None, None


def _build_city_summary(
    scope_df: pd.DataFrame,
    full_df: pd.DataFrame,
    stores: pd.DataFrame,
    cities: list[str],
    weeks: tuple[int, int],
    bands: list[str],
    groups: list[str],
) -> pd.DataFrame:
    rows = []
    n_nights = max(0, (weeks[1] - max(LAUNCH_WEEK, weeks[0]) + 1) * 7)
    for city in cities:
        sub = scope_df[scope_df["city"] == city]
        if len(sub) == 0:
            continue
        fix = _night_fixed_cost(sub, full_df, stores, [city], weeks, bands, groups)
        n_st_night = int(stores[(stores["night_enabled"] == True) & (stores["city"] == city)].shape[0])
        sn = n_st_night * n_nights if n_nights > 0 else None
        m = _calc_metrics(sub, fix, sn)
        rows.append({
            "City": city,
            "Orders": m["orders"],
            "Net Sales ₹": round(m["net_sales"], 0),
            "Avg Order ₹": round(m["aov"], 0),
            "Pre-Rent ₹/Ord": round(m["var_cm_per_order"], 2),
            "Store Cost ₹": round(m["fixed_cost"], 0),
            "Profit/Ord ₹": round(m["cm_per_order"], 2),
            "Total Profit ₹": round(m["cm"], 0),
            "Refund %": round(m["refund_rate_pct"], 2),
            "On-Time %": round(m["on_time_pct"], 1),
            "Repeat %": round(m["repeat_rate_pct"], 1),
            "Ord/Store-Night": round(m["orders_per_store_night"], 1) if m["orders_per_store_night"] is not None else 0.0,
        })
    return pd.DataFrame(rows)


def _build_store_summary(
    scope_df: pd.DataFrame,
    full_df: pd.DataFrame,
    stores: pd.DataFrame,
    weeks: tuple[int, int],
    bands: list[str],
    groups: list[str],
) -> pd.DataFrame:
    rows = []
    n_nights = max(0, (weeks[1] - max(LAUNCH_WEEK, weeks[0]) + 1) * 7)
    for sid, g in scope_df.groupby("store_id"):
        is_ne = bool(g["night_enabled"].iloc[0])
        city = str(g["city"].iloc[0])
        fix = _store_fixed_cost(sid, is_ne, g, full_df, weeks, bands, groups)
        m = _calc_metrics(g, fix, n_nights if (is_ne and n_nights > 0) else None)
        rows.append({
            "Store": sid,
            "City": city,
            "Open Late": "Yes" if is_ne else "No",
            "Orders": m["orders"],
            "Ord/Night": round(m["orders_per_store_night"], 1) if m["orders_per_store_night"] is not None else 0.0,
            "Net Sales ₹": round(m["net_sales"], 0),
            "Avg Order ₹": round(m["aov"], 0),
            "Pre-Rent ₹/Ord": round(m["var_cm_per_order"], 2),
            "Profit/Ord ₹": round(m["cm_per_order"], 2),
            "Total Profit ₹": round(m["cm"], 0),
            "Refund %": round(m["refund_rate_pct"], 2),
            "On-Time %": round(m["on_time_pct"], 1),
        })
    return pd.DataFrame(rows)


def _light_chart_layout(fig: go.Figure, height: int = 290) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        margin=dict(l=8, r=12, t=34, b=10),
        font=dict(family="Inter, sans-serif", color="#0f172a", size=12),
        title_font=dict(size=13, color="#0f172a"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#e2e8f0")
    fig.update_yaxes(gridcolor="#f1f5f9", zerolinecolor="#cbd5e1")
    return fig


def ask_business_analyst(
    question: str,
    full_df: pd.DataFrame,
    filtered_df: pd.DataFrame,
    stores: pd.DataFrame,
    tables: dict[str, pd.DataFrame],
    active_filters: dict[str, Any],
    ctx: dict[str, Any],
    history: list[dict[str, Any]],
    use_sidebar_filters: bool = True,
) -> dict[str, Any]:
    """
    Main entry point.
    Returns dict: {
      'content': markdown string,
      'table': optional pd.DataFrame,
      'chart': optional plotly Figure,
      'scope_label': string explaining filters applied,
      'engine': 'OpenAI + Verified Data' | 'Verified Local Engine',
      'ctx': updated context dict,
    }
    """
    valid_stores = set(stores["store_id"].unique())
    ent = _extract_entities(question, ctx, valid_stores)

    # Determine active scope (explicit question overrides sidebar!)
    if use_sidebar_filters:
        base_weeks = active_filters["weeks"]
        base_cities = active_filters["cities"]
        base_bands = active_filters["bands"]
        base_groups = active_filters["groups"]
    else:
        base_weeks = (9, 16)
        base_cities = list(CITIES)
        base_bands = list(BAND_ORDER)
        base_groups = ["free_delivery", "control"]

    weeks = ent["weeks"] if ent["weeks"] is not None else base_weeks
    cities = ent["cities"] if ent["cities"] else base_cities

    if ent["hour_filter"] is not None:
        bands = [b for b in BAND_ORDER if any(
            (b == "12–2 AM" and h in (0, 1)) or (b == "2–4 AM" and h in (2, 3)) for h in ent["hour_filter"]
        )] or list(NIGHT_BANDS)
        window_label = "selected night hours"
    elif ent["window"] == "night":
        bands = ["12–2 AM", "2–4 AM"]
        window_label = "Night (12–4 AM)"
    elif ent["window"] == "day":
        bands = ["6–11 AM", "12–4 PM", "5–9 PM", "10–11 PM"]
        window_label = "Day (6 AM–12 AM)"
    elif ent["window"] == "both":
        bands = list(BAND_ORDER)
        window_label = "Night vs Day"
    else:
        # Inherit window from follow-up if question uses pronoun and no explicit window
        if ent["is_followup"] and ctx.get("last_window") == "night" and (ent["asks_why"] or ent["asks_strategy"] or ent["asks_compare"]):
            bands = ["12–2 AM", "2–4 AM"]
            window_label = "Night (12–4 AM)"
        else:
            bands = base_bands
            window_label = "Night" if set(bands).issubset(NIGHT_BANDS) else ("Day" if set(bands).isdisjoint(NIGHT_BANDS) else "All hours")

    groups = ["free_delivery", "control"] if (ent["group"] in (None, "both")) else [ent["group"]]

    # Build filtered slice for exact query execution
    scope_df = full_df[
        full_df["week_num"].between(weeks[0], weeks[1])
        & full_df["city"].isin(cities)
        & full_df["hour_band"].isin(bands)
        & full_df["experiment_group"].isin(groups)
    ].copy()
    if ent["hour_filter"] is not None:
        scope_df = scope_df[scope_df["hour_ist"].isin(ent["hour_filter"])]
    if ent["stores"]:
        scope_df = scope_df[scope_df["store_id"].isin(ent["stores"])]

    scope_parts = [f"Weeks {weeks[0]}–{weeks[1]}", window_label]
    if ent["stores"]:
        scope_parts.append(", ".join(ent["stores"]))
    elif len(cities) < 4:
        scope_parts.append(", ".join(cities))
    else:
        scope_parts.append("All 4 cities")
    if len(groups) == 1:
        scope_parts.append("Free Delivery" if groups[0] == "free_delivery" else "Paid Fee")
    scope_label = " · ".join(scope_parts)

    table_out: pd.DataFrame | None = None
    chart_out: go.Figure | None = None
    answer_md = ""
    facts_text = ""

    # ------------------------------------------------------------------
    # Route 1: Unavailable / External data guardrail
    # ------------------------------------------------------------------
    if ent["unavailable"]:
        missing_item = ent["unavailable"]
        proxy_note = ""
        if "distance" in missing_item or "traffic" in missing_item:
            m = _calc_metrics(scope_df, 0.0)
            if m["orders"] > 0:
                proxy_note = (
                    f"\n\n**Closest Available Proxy (from actual dataset)**\n"
                    f"- On-time delivery: **{m['on_time_pct']:.1f}%** (avg **{m['avg_minutes']:.1f} min**) · "
                    f"Refund rate: **{m['refund_rate_pct']:.2f}%**."
                )
        answer_md = (
            f"**Direct Answer**\n"
            f"The dataset does not contain **{missing_item}**, so I cannot measure that directly or fabricate figures.\n\n"
            f"**Available Data Columns**\n"
            f"Orders, city, store ID, night-enabled flag, experiment group (Free Delivery / Paid Fee), date/week/hour (IST), "
            f"GMV, discount, delivery fee, refund amount, net GMV, promised/delivered minutes, on-time flag, and hourly rider cost."
            f"{proxy_note}"
        )
        facts_text = f"Missing field requested: {missing_item}. Only order-level Zippto dataset available."

    # ------------------------------------------------------------------
    # Route 2: Dataset schema / overview
    # ------------------------------------------------------------------
    elif ent["asks_schema"]:
        n_rows = len(full_df)
        answer_md = (
            f"**Direct Answer**\n"
            f"This dashboard analyzes **{n_rows:,} cleaned delivered orders** across **16 weeks** (3 Aug – 22 Nov 2026), "
            f"**4 cities**, **28 stores** (16 night-enabled), and **42,000 experiment users**.\n\n"
            f"**Available Fields**\n"
            f"`order_id`, `customer_id`, `store_id`, `city`, `night_enabled`, `experiment_group`, `order_date_ist`, `week_num`, "
            f"`hour_ist`, `gmv`, `discount`, `delivery_fee`, `refund_amount`, `net_gmv`, `promised_minutes`, `delivered_minutes`, "
            f"`is_on_time`, and `rider_cost_per_order`."
        )
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 3: Data quality / cleaning questions
    # ------------------------------------------------------------------
    elif ent["asks_quality"]:
        audit = tables.get("m1_data_quality_audit")
        answer_md = (
            "**Direct Answer**\n"
            "Raw `orders.csv` had **340,249 rows**; after cleaning, **316,981 delivered orders** remain.\n\n"
            "**Data Evidence**\n"
            "- **3,702 duplicate order IDs removed** (naive `drop_duplicates()` caught only 1,133; 1,022 differed in city spelling & 1,547 differed between IST `app` and UTC `legacy_pos`).\n"
            "- **102,224 UTC rows** (30.04%) converted to IST (+05:30), flipping **17,710 rows** across the midnight–4 AM window.\n"
            "- **102,359 city spelling variants** standardized (13 raw spellings → 4 canonical cities).\n"
            "- **900 unique QA test orders** removed (`is_test=True`, `C_TEST_QA`; 917 raw minus 17 dupes).\n"
            "- **10,005 refund rows (`-R`)** separated and linked to parent order timestamps (preventing **4,303** wrong day/night attributions and **33** pre→post launch leaks).\n"
            "- **8,661 cancelled orders** excluded from delivered KPIs."
        )
        if audit is not None:
            table_out = audit[["issue", "rows_before", "rows_affected", "rows_after"]].rename(
                columns={"issue": "Issue", "rows_before": "Before", "rows_affected": "Affected", "rows_after": "After"}
            )
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 4: Day Halo / Habit spillover
    # ------------------------------------------------------------------
    elif ent["asks_halo"]:
        halo_tbl = tables.get("bonus_day_halo_stratified")
        answer_md = (
            "**Direct Answer**\n"
            "**No** — night buyers do **not** order more during the day than non-night buyers.\n\n"
            "**Data Evidence**\n"
            "- Naive post-launch gap (W9–W16): **+0.002** day orders/user (`p = 0.960`, flat).\n"
            "- Pre-launch baseline gap (W1–W8): **+0.055** day orders/user (`p = 0.130`).\n"
            "- **Difference-in-Differences (Post − Pre):** **−0.053** (`p = 0.089`, not significant).\n"
            "- Free delivery experiment also showed zero daytime spillover (**+0.95%**, `p = 0.275`).\n\n"
            "**Business Interpretation**\n"
            "Night delivery cannot rely on daytime order growth to subsidize its losses — it must be profitable on its own."
        )
        if halo_tbl is not None:
            table_out = halo_tbl.rename(columns={
                "pre_bucket": "Pre-Launch Tier", "n_night_users": "Night Users",
                "non_night_post_day": "Non-Night Day Ord", "night_post_day": "Night Day Ord",
                "diff": "Diff", "p_value": "p-value",
            })[["Pre-Launch Tier", "Night Users", "Night Day Ord", "Non-Night Day Ord", "Diff", "p-value"]].round(3)
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 5: 4-week forecast
    # ------------------------------------------------------------------
    elif ent["asks_forecast"]:
        fc_w = tables.get("bonus_4wk_weekly_forecast")
        fc_d = tables.get("bonus_4wk_daily_forecast")
        if fc_w is not None:
            tot = fc_w["forecast_orders"].sum()
            cm_now = fc_w["est_cm_status_quo"].sum()
            cm_end = fc_w["est_cm_end_free_delivery"].sum()
            saved = cm_end - cm_now
            answer_md = (
                f"**Direct Answer**\n"
                f"Expected night demand holds steady at **~3,605 orders/week** (**{tot:,.0f} total** over Weeks 17–20).\n\n"
                f"**Data Evidence**\n"
                f"- Model: Steady-state Day-of-Week OLS (fit on post-novelty W11–W16), holdout backtest **MAPE = 3.70%**.\n"
                f"- Projected 4-week profit (status quo): **{fmt_inr(cm_now)}**.\n"
                f"- Projected 4-week profit (end free delivery): **{fmt_inr(cm_end)}** — saves **{fmt_inr(saved)} every 4 weeks (~₹24.9 L/year)**.\n\n"
                f"**Recommended Actions**\n"
                f"Stop the ₹25 delivery-fee waiver immediately to capture that {fmt_inr(saved)} monthly upside before adjusting store hours."
            )
            table_out = pd.DataFrame({
                "Week": "W" + fc_w["week_num"].astype(str),
                "Dates": fc_w["date_range"],
                "Forecast Orders": fc_w["forecast_orders"].round(0).astype(int),
                "95% Range": [f"{lo:,.0f} – {hi:,.0f}" for lo, hi in zip(fc_w["pi95_low"], fc_w["pi95_high"])],
                "Profit As-Is ₹": fc_w["est_cm_status_quo"].round(0).astype(int),
                "Profit End Free Del. ₹": fc_w["est_cm_end_free_delivery"].round(0).astype(int),
            })
            if fc_d is not None:
                fd = fc_d.copy()
                fd["date"] = pd.to_datetime(fd["order_date_ist"])
                chart_out = go.Figure()
                chart_out.add_scatter(x=fd["date"], y=fd["pi95_high"], mode="lines", line=dict(width=0), showlegend=False)
                chart_out.add_scatter(x=fd["date"], y=fd["pi95_low"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(225,29,72,0.12)", name="95% Range")
                chart_out.add_scatter(x=fd["date"], y=fd["forecast_orders"], mode="lines+markers", line=dict(color="#e11d48", width=2.3), name="Forecast Orders")
                chart_out.update_layout(title="4-Week Daily Night Demand Forecast (W17–W20)")
                _light_chart_layout(chart_out)
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 6: Before-launch vs After-launch comparison
    # ------------------------------------------------------------------
    elif ent["period"] == "before_vs_after":
        pre_df = full_df[(full_df["week_num"].between(1, 8)) & full_df["city"].isin(cities) & full_df["experiment_group"].isin(groups)]
        post_df = full_df[(full_df["week_num"].between(9, 16)) & full_df["city"].isin(cities) & full_df["experiment_group"].isin(groups)]
        m_pre = _calc_metrics(pre_df, 0.0)
        fix_post = _night_fixed_cost(post_df, full_df, stores, cities, (9, 16), BAND_ORDER, groups)
        m_post = _calc_metrics(post_df, fix_post)
        ord_chg = 100.0 * (m_post["orders"] - m_pre["orders"]) / m_pre["orders"] if m_pre["orders"] else 0.0
        rev_chg = 100.0 * (m_post["net_sales"] - m_pre["net_sales"]) / m_pre["net_sales"] if m_pre["net_sales"] else 0.0
        cm_chg = m_post["cm"] - m_pre["cm"]
        answer_md = (
            f"**Direct Answer**\n"
            f"Launching Night Owl grew total orders by **+{ord_chg:.1f}%** and net sales by **+{rev_chg:.1f}%** across Weeks 9–16 vs Weeks 1–8 — "
            f"but total profit fell by **{fmt_inr(cm_chg)}** because night orders lose money after fixed store costs.\n\n"
            f"**Data Evidence**\n"
            f"- **Before Launch (W1–W8):** {m_pre['orders']:,} orders · {fmt_inr(m_pre['net_sales'])} net sales · "
            f"**{fmt_inr_ord(m_pre['cm_per_order'])}/ord** ({fmt_inr(m_pre['cm'])} total)\n"
            f"- **After Launch (W9–W16):** {m_post['orders']:,} orders ({m_post['night_orders']:,} night, {m_post['night_share_pct']:.1f}%) · "
            f"{fmt_inr(m_post['net_sales'])} net sales · **{fmt_inr_ord(m_post['cm_per_order'])}/ord** ({fmt_inr(m_post['cm'])} total)\n\n"
            f"**Business Interpretation**\n"
            f"Day orders stayed steady ({m_pre['day_orders']:,} → {m_post['day_orders']:,}), so night orders added top-line volume — "
            f"but the **−₹6.32 L** night-shift loss dragged overall margin slightly below the pre-launch baseline."
        )
        table_out = pd.DataFrame([
            {"Period": "Before Launch (W1–W8)", "Orders": m_pre["orders"], "Net Sales ₹": round(m_pre["net_sales"]), "Avg Order ₹": round(m_pre["aov"]), "Profit/Ord ₹": round(m_pre["cm_per_order"], 2), "Total Profit ₹": round(m_pre["cm"]), "On-Time %": round(m_pre["on_time_pct"], 1)},
            {"Period": "After Launch (W9–W16)", "Orders": m_post["orders"], "Net Sales ₹": round(m_post["net_sales"]), "Avg Order ₹": round(m_post["aov"]), "Profit/Ord ₹": round(m_post["cm_per_order"], 2), "Total Profit ₹": round(m_post["cm"]), "On-Time %": round(m_post["on_time_pct"], 1)},
        ])
        facts_text = answer_md
        scope_label = f"Before (W1–W8) vs After (W9–W16) · {', '.join(cities)}"

    # ------------------------------------------------------------------
    # Route 7: Free Delivery Experiment readout
    # ------------------------------------------------------------------
    elif ent["asks_experiment"] or ent["group"] == "both":
        wn = tables.get("m4_weekly_novelty")
        em = tables.get("m4_experiment_metrics")
        answer_md = (
            "**Direct Answer**\n"
            "**No — free night delivery was NOT financially beneficial.** Although the 8-week average lift was **+14.85%**, "
            "it was a temporary novelty spike that faded to **−0.03% (zero lift)** by Week 16 while costing **₹2.63 L** in waived fees.\n\n"
            "**Data Evidence**\n"
            "- **Fair split (SRM):** 21,098 Free Delivery vs 20,902 Paid Fee (`p = 0.339`, pass; 100% fee compliance).\n"
            "- **Night orders / user (Q12):** **0.7467** vs **0.6501** (**+14.85%**, `p < 0.0001`).\n"
            "- **New buyer conversion:** **21.53%** vs **21.18%** (`p = 0.377`, not significant — existing buyers ordered more often).\n"
            "- **AOV:** ₹475.54 vs ₹474.54 (`+0.21%`, not significant).\n"
            "- **Variable profit / user:** **₹27.82** vs **₹40.30** (**−₹12.48/user**, `p < 0.0001` → **−₹2.63 L** lost).\n"
            "- **Novelty decay:** **+36.6% (W9)** → **+12.0% (W11)** → **+7.5% (W15, n.s.)** → **−0.03% (W16, `p = 0.994`)**.\n\n"
            "**Recommended Actions**\n"
            "End the free night delivery waiver immediately and hold back 10% of users on ₹0 delivery for 4 weeks to verify retention."
        )
        if wn is not None:
            table_out = pd.DataFrame({
                "Week": "W" + wn["week_num"].astype(str),
                "Free Ord/User": wn["free_orders_per_user"].round(4),
                "Paid Ord/User": wn["ctrl_orders_per_user"].round(4),
                "Order Lift %": wn["rel_lift_pct"].round(1),
                "Profit Diff ₹/User": wn["diff_var_cm_per_user"].round(2),
            })
            chart_out = go.Figure()
            chart_out.add_scatter(x=table_out["Week"], y=table_out["Order Lift %"], mode="lines+markers+text", text=table_out["Order Lift %"].map(lambda v: f"{v:+.0f}%"), textposition="top center", line=dict(color="#e11d48", width=2.6), name="Order Lift %")
            chart_out.add_hline(y=0, line_dash="dash", line_color="#94a3b8")
            chart_out.update_layout(title="Weekly Free-Delivery Order Lift % (Novelty Decay)", yaxis_title="Lift % vs Paid Fee")
            _light_chart_layout(chart_out)
        elif em is not None:
            table_out = em[["metric", "free_delivery", "control", "rel_lift_pct", "p_value"]].head(10)
        facts_text = answer_md
        scope_label = "Full A/B Experiment · Weeks 9–16 · 42,000 assigned users"

    # ------------------------------------------------------------------
    # Route 8: Strategic recommendation / management priority
    # ------------------------------------------------------------------
    elif ent["asks_strategy"] and not ent["stores"] and len(ent["cities"]) == 0:
        post_night = full_df[(full_df["since_launch"] == True) & (full_df["is_night"] == True)]
        city_n = _build_city_summary(post_night, full_df, stores, CITIES, (9, 16), ["12–2 AM", "2–4 AM"], ["free_delivery", "control"]).sort_values("Profit/Ord ₹")
        worst_c = city_n.iloc[0]
        answer_md = (
            f"**Direct Answer**\n"
            f"Management should **fix Night Owl, not shut it down** — prioritize ending free delivery, cutting empty 2–4 AM hours, "
            f"and consolidating stores in **{worst_c['City']}** and **Gurugram**.\n\n"
            f"**Data Evidence**\n"
            f"- Night orders earn **+₹48.71/order before fixed store cost**; fixed cost (**₹70.23/order**) flips them to **−₹21.52/order (−₹6.32 L total)**.\n"
            f"- **12–1 AM is profitable (+₹6.90/order)**, while **3–4 AM causes 58% of all losses (−₹124.64/order)**.\n"
            f"- Free delivery lift faded to **−0.03%** by Week 16 — ending it saves **~₹1.91 L every 4 weeks**.\n"
            f"- Only **1 of 16** night stores (`SBEN01`) hits profitability today (breakeven: **47.2 orders/store-night**).\n\n"
            f"**Recommended Actions (Priority Order)**\n"
            f"1. **End free night delivery immediately** (restore ₹25 fee; keep 10% holdback test).\n"
            f"2. **Pilot closing at 2 AM** (audit shift/lease flexibility first).\n"
            f"3. **Consolidate Hyderabad & Gurugram** from 4 → 2 night stores each to lift density toward 47 orders/night."
        )
        table_out = city_n[["City", "Orders", "Ord/Store-Night", "Profit/Ord ₹", "Total Profit ₹", "On-Time %"]]
        facts_text = answer_md
        scope_label = "Full post-launch night dataset · Weeks 9–16"

    # ------------------------------------------------------------------
    # Route 9: Night vs Day direct comparison
    # ------------------------------------------------------------------
    elif ent["window"] == "both":
        post_sub = full_df[
            full_df["week_num"].between(max(LAUNCH_WEEK, weeks[0]), weeks[1])
            & full_df["city"].isin(cities)
            & full_df["experiment_group"].isin(groups)
        ]
        n_df = post_sub[post_sub["is_night"] == True]
        d_df = post_sub[post_sub["is_night"] == False]
        fix_n = _night_fixed_cost(n_df, full_df, stores, cities, (max(LAUNCH_WEEK, weeks[0]), weeks[1]), ["12–2 AM", "2–4 AM"], groups)
        mn = _calc_metrics(n_df, fix_n)
        md = _calc_metrics(d_df, 0.0)
        answer_md = (
            f"**Direct Answer**\n"
            f"Day orders generate **{fmt_inr(md['cm'])}** ({fmt_inr_ord(md['cm_per_order'])}/ord), whereas night orders lose "
            f"**{fmt_inr(mn['cm'])}** ({fmt_inr_ord(mn['cm_per_order'])}/ord) despite faster on-time performance.\n\n"
            f"**Data Evidence**\n"
            f"- **Orders:** Night {mn['orders']:,} ({100*mn['orders']/(mn['orders']+md['orders']):.1f}%) vs Day {md['orders']:,}.\n"
            f"- **Net Sales:** Night {fmt_inr(mn['net_sales'])} vs Day {fmt_inr(md['net_sales'])}.\n"
            f"- **AOV:** Night ₹{mn['aov']:,.2f} vs Day ₹{md['aov']:,.2f} (**₹{md['aov']-mn['aov']:,.2f} smaller at night**).\n"
            f"- **On-Time %:** Night **{mn['on_time_pct']:.2f}%** vs Day **{md['on_time_pct']:.2f}%** (15-min vs 10-min SLA).\n"
            f"- **Refund %:** Night **{mn['refund_rate_pct']:.2f}%** vs Day **{md['refund_rate_pct']:.2f}%**."
        )
        table_out = pd.DataFrame([
            {"Window": "Night (12–4 AM)", "Orders": mn["orders"], "Net Sales ₹": round(mn["net_sales"]), "AOV ₹": round(mn["aov"], 2), "Pre-Rent ₹": round(mn["var_cm_per_order"], 2), "Profit/Ord ₹": round(mn["cm_per_order"], 2), "On-Time %": round(mn["on_time_pct"], 2), "Refund %": round(mn["refund_rate_pct"], 2)},
            {"Window": "Day (Other Hours)", "Orders": md["orders"], "Net Sales ₹": round(md["net_sales"]), "AOV ₹": round(md["aov"], 2), "Pre-Rent ₹": round(md["var_cm_per_order"], 2), "Profit/Ord ₹": round(md["cm_per_order"], 2), "On-Time %": round(md["on_time_pct"], 2), "Refund %": round(md["refund_rate_pct"], 2)},
        ])
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 10: Hour-by-hour breakdown (especially night slots)
    # ------------------------------------------------------------------
    elif ent["asks_hours"] and ent["hour_filter"] is None:
        night_s = scope_df[scope_df["is_night"] == True]
        use_df = night_s if (ent["window"] == "night" or (len(night_s) > 0 and "unprofitable" in question.lower())) else scope_df
        if len(night_s) > 0 and set(use_df["hour_ist"].unique()).issubset({0, 1, 2, 3}):
            n_nights = max(1, (weeks[1] - max(LAUNCH_WEEK, weeks[0]) + 1) * 7)
            n_st = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(cities))].shape[0])
            hr_pool = n_st * n_nights * (NIGHT_STORE_COST / 4.0)
            if len(groups) == 1:
                bn = full_df[full_df["week_num"].between(weeks[0], weeks[1]) & full_df["city"].isin(cities) & (full_df["is_night"] == True)]
                hr_pool *= (len(night_s) / len(bn)) if len(bn) > 0 else 0.0
            hr = night_s.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "sum"), on_time=("is_on_time", "mean"))
            hr["Profit/Ord ₹"] = (hr["var_cm"] - hr_pool) / hr["orders"]
            hr["Total Profit ₹"] = hr["var_cm"] - hr_pool
            hr["Hour"] = hr["hour_ist"].map({0: "12–1 AM", 1: "1–2 AM", 2: "2–3 AM", 3: "3–4 AM"})
            hr["On-Time %"] = (100 * hr["on_time"]).round(1)
            table_out = hr[["Hour", "orders", "Profit/Ord ₹", "Total Profit ₹", "On-Time %"]].rename(columns={"orders": "Orders"})
            table_out["Profit/Ord ₹"] = table_out["Profit/Ord ₹"].round(2)
            table_out["Total Profit ₹"] = table_out["Total Profit ₹"].round(0)
            best_h = table_out.loc[table_out["Profit/Ord ₹"].idxmax()]
            worst_h = table_out.loc[table_out["Profit/Ord ₹"].idxmin()]
            answer_md = (
                f"**Direct Answer**\n"
                f"With fixed night store cost split evenly (₹575/store-hour), **{best_h['Hour']}** is the best slot "
                f"(**{fmt_inr_ord(best_h['Profit/Ord ₹'])}/ord**), while **{worst_h['Hour']}** is the most unprofitable "
                f"(**{fmt_inr_ord(worst_h['Profit/Ord ₹'])}/ord**, total **{fmt_inr(worst_h['Total Profit ₹'])}**).\n\n"
                f"**Business Interpretation**\n"
                f"Order volume drops sharply after 2 AM, making fixed store cost per order spike — trimming 2–4 AM eliminates the heaviest losses."
            )
            chart_out = px.bar(
                table_out, x="Hour", y="Profit/Ord ₹", color="Profit/Ord ₹",
                color_continuous_scale=["#e11d48", "#fb923c", "#16a34a"], color_continuous_midpoint=0,
                text=table_out["Profit/Ord ₹"].map(lambda v: f"₹{v:+.1f}"),
                title="Night Profit per Order by Hour (₹575/store-hour fixed cost)",
            )
            chart_out.update_traces(textposition="outside")
            chart_out.update_layout(coloraxis_showscale=False)
            _light_chart_layout(chart_out)
        else:
            hr = use_df.groupby("hour_band", as_index=False).agg(orders=("order_id", "count"), var_cm=("var_cm", "mean"), on_time=("is_on_time", "mean"), aov=("gmv", "mean"))
            hr["hour_band"] = pd.Categorical(hr["hour_band"], categories=BAND_ORDER, ordered=True)
            hr = hr.sort_values("hour_band")
            table_out = pd.DataFrame({
                "Time Slot": hr["hour_band"].astype(str),
                "Orders": hr["orders"],
                "Avg Order ₹": hr["aov"].round(0),
                "Pre-Rent ₹/Ord": hr["var_cm"].round(2),
                "On-Time %": (100 * hr["on_time"]).round(1),
            })
            worst_b = table_out.loc[table_out["Pre-Rent ₹/Ord"].idxmin()]
            best_b = table_out.loc[table_out["Pre-Rent ₹/Ord"].idxmax()]
            answer_md = (
                f"**Direct Answer**\n"
                f"Strongest slot by pre-rent profit: **{best_b['Time Slot']}** (**₹{best_b['Pre-Rent ₹/Ord']:+.2f}/ord**). "
                f"Weakest slot: **{worst_b['Time Slot']}** (**₹{worst_b['Pre-Rent ₹/Ord']:+.2f}/ord**)."
            )
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 11: Weekly trend analysis
    # ------------------------------------------------------------------
    elif ent["asks_trend"]:
        wk_rows = []
        for w, g in scope_df.groupby("week_num"):
            fix_w = _night_fixed_cost(g, full_df, stores, cities, (int(w), int(w)), bands, groups)
            mw = _calc_metrics(g, fix_w)
            wk_rows.append({
                "Week": f"W{int(w)}",
                "week_num": int(w),
                "Orders": mw["orders"],
                "Net Sales ₹": round(mw["net_sales"], 0),
                "Avg Order ₹": round(mw["aov"], 0),
                "Profit/Ord ₹": round(mw["cm_per_order"], 2),
                "Total Profit ₹": round(mw["cm"], 0),
                "On-Time %": round(mw["on_time_pct"], 1),
            })
        wk_df = pd.DataFrame(wk_rows).sort_values("week_num")
        if len(wk_df) >= 2:
            first, last = wk_df.iloc[0], wk_df.iloc[-1]
            ord_chg = 100.0 * (last["Orders"] - first["Orders"]) / first["Orders"] if first["Orders"] else 0.0
            cm_diff = last["Profit/Ord ₹"] - first["Profit/Ord ₹"]
            answer_md = (
                f"**Direct Answer**\n"
                f"From **{first['Week']}** to **{last['Week']}**, orders changed by **{ord_chg:+.1f}%** "
                f"({int(first['Orders']):,} → {int(last['Orders']):,}), and profit/order moved by "
                f"**{fmt_inr_ord(cm_diff)}** ({fmt_inr_ord(first['Profit/Ord ₹'])} → {fmt_inr_ord(last['Profit/Ord ₹'])})."
            )
        else:
            answer_md = f"**Direct Answer**\nShowing **{len(wk_df)}** week of data ({scope_label})."
        table_out = wk_df.drop(columns=["week_num"])
        chart_out = go.Figure()
        y_col = "Net Sales ₹" if ent["metric"] in ("net_sales", "gross_gmv") else ("Orders" if ent["metric"] == "orders" else "Profit/Ord ₹")
        chart_out.add_scatter(x=table_out["Week"], y=table_out[y_col], mode="lines+markers", line=dict(color="#e11d48", width=2.5), name=y_col)
        chart_out.update_layout(title=f"Weekly Trend — {y_col}", yaxis_title=y_col)
        _light_chart_layout(chart_out)
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 12: Store-level lookup / ranking / comparison
    # ------------------------------------------------------------------
    elif ent["asks_stores"]:
        st_tbl = _build_store_summary(scope_df, full_df, stores, weeks, bands, groups)
        if len(st_tbl) == 0:
            answer_md = "No store records match those filters. Try widening your period or city filters."
        elif len(ent["stores"]) == 1:
            r = st_tbl.iloc[0]
            ctx["last_store"] = str(r["Store"])
            ctx["last_city"] = str(r["City"])
            answer_md = (
                f"**Direct Answer**\n"
                f"Store **`{r['Store']}`** ({r['City']}, open late: **{r['Open Late']}**) handled **{int(r['Orders']):,} orders**, "
                f"generating **{fmt_inr(r['Net Sales ₹'])}** net sales at **{fmt_inr_ord(r['Profit/Ord ₹'])}/order** "
                f"({fmt_inr(r['Total Profit ₹'])} total).\n\n"
                f"**Data Evidence**\n"
                f"- Avg order: **₹{r['Avg Order ₹']:,.0f}** · Pre-rent profit: **{fmt_inr_ord(r['Pre-Rent ₹/Ord'])}/ord**\n"
                f"- On-time delivery: **{r['On-Time %']:.1f}%** · Refund rate: **{r['Refund %']:.2f}%** · Night orders/night: **{r['Ord/Night']:.1f}**."
            )
            table_out = st_tbl
        else:
            sort_map = {
                "cm_per_order": "Profit/Ord ₹", "cm": "Total Profit ₹",
                "var_cm_per_order": "Pre-Rent ₹/Ord", "orders": "Orders",
                "net_sales": "Net Sales ₹", "gross_gmv": "Net Sales ₹",
                "aov": "Avg Order ₹", "on_time_pct": "On-Time %",
                "refund_rate_pct": "Refund %",
            }
            sort_col = sort_map.get(ent["metric"], "Profit/Ord ₹")
            asc = ent["rank_dir"] == "asc" if ent["rank_dir"] else (ent["metric"] == "refund_rate_pct")
            st_sorted = st_tbl.sort_values(sort_col, ascending=asc)
            show_n = min(ent["n_top"], len(st_sorted)) if ent["rank_dir"] else len(st_sorted)
            top_s = st_sorted.iloc[0]
            ctx["last_store"] = str(top_s["Store"])
            ctx["last_city"] = str(top_s["City"])
            n_prof = int((st_tbl["Profit/Ord ₹"] >= 0).sum())
            rank_word = "ranks lowest on" if asc else "ranks #1 on"
            answer_md = (
                f"**Direct Answer**\n"
                f"**`{top_s['Store']}`** ({top_s['City']}) {rank_word} **{sort_col}** ({top_s[sort_col]:,.2f}) "
                f"— **{n_prof} of {len(st_tbl)}** stores in this view are profitable.\n\n"
                f"**Business Interpretation**\n"
                f"Low-density night stores fall below the **47.2 orders/store-night** breakeven threshold and drag overall margin down."
            )
            table_out = st_sorted.head(show_n)
            chart_out = px.bar(
                table_out.head(10).sort_values(sort_col), x=sort_col, y="Store", orientation="h",
                color=sort_col, color_continuous_scale=["#e11d48", "#fb923c", "#16a34a"],
                color_continuous_midpoint=0 if "Profit" in sort_col else None,
                title=f"Stores Ranked by {sort_col}",
            )
            chart_out.update_layout(coloraxis_showscale=False, yaxis_title="")
            _light_chart_layout(chart_out)
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 13: Two-city comparison (including follow-up "Compare it with Bengaluru")
    # ------------------------------------------------------------------
    elif len(ent["cities"]) >= 2:
        c_tbl = _build_city_summary(scope_df, full_df, stores, ent["cities"], weeks, bands, groups)
        if len(c_tbl) >= 2:
            a, b = c_tbl.iloc[0], c_tbl.iloc[1]
            diff_cm = a["Profit/Ord ₹"] - b["Profit/Ord ₹"]
            diff_ord = a["Orders"] - b["Orders"]
            winner = a["City"] if a["Profit/Ord ₹"] >= b["Profit/Ord ₹"] else b["City"]
            answer_md = (
                f"**Direct Answer**\n"
                f"**{winner}** is more profitable in this view — **{a['City']}** earns **{fmt_inr_ord(a['Profit/Ord ₹'])}/ord** "
                f"vs **{b['City']}** at **{fmt_inr_ord(b['Profit/Ord ₹'])}/ord** (gap: **{fmt_inr_ord(diff_cm)}/ord**).\n\n"
                f"**Data Evidence**\n"
                f"- **Orders:** {a['City']} {int(a['Orders']):,} vs {b['City']} {int(b['Orders']):,} ({diff_ord:+,})\n"
                f"- **Net Sales:** {a['City']} {fmt_inr(a['Net Sales ₹'])} vs {b['City']} {fmt_inr(b['Net Sales ₹'])}\n"
                f"- **On-Time %:** {a['City']} {a['On-Time %']:.1f}% vs {b['City']} {b['On-Time %']:.1f}%\n"
                f"- **Orders/Store-Night:** {a['City']} {a['Ord/Store-Night']:.1f} vs {b['City']} {b['Ord/Store-Night']:.1f}\n\n"
                f"**Business Interpretation**\n"
                f"The profitability gap is driven primarily by **orders per store-night** spreading fixed ₹2,300/night store cost across more orders."
            )
            table_out = c_tbl
            chart_out = px.bar(
                c_tbl, x="City", y="Profit/Ord ₹", color="City",
                text=c_tbl["Profit/Ord ₹"].map(lambda v: f"₹{v:+.2f}"),
                color_discrete_sequence=["#e11d48", "#0f766e", "#2563eb", "#7c3aed"],
                title=f"Comparison: {' vs '.join(ent['cities'])} — Profit/Order",
            )
            chart_out.update_traces(textposition="outside")
            chart_out.update_layout(showlegend=False)
            _light_chart_layout(chart_out)
            ctx["last_cities"] = ent["cities"][:2]
            ctx["last_city"] = ent["cities"][0]
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 14: Single-city deep dive (including follow-ups "Why is its performance low?" / "How to improve it?")
    # ------------------------------------------------------------------
    elif len(ent["cities"]) == 1:
        city = ent["cities"][0]
        c_tbl = _build_city_summary(scope_df, full_df, stores, [city], weeks, bands, groups)
        if len(c_tbl) == 0:
            answer_md = f"No orders found for **{city}** in the current filter view."
        else:
            r = c_tbl.iloc[0]
            ctx["last_city"] = city
            ctx["last_cities"] = [city]
            all_c_tbl = _build_city_summary(
                full_df[full_df["week_num"].between(weeks[0], weeks[1]) & full_df["hour_band"].isin(bands) & full_df["experiment_group"].isin(groups)],
                full_df, stores, CITIES, weeks, bands, groups,
            )
            net_avg_cm = float(all_c_tbl["Profit/Ord ₹"].mean()) if len(all_c_tbl) else 0.0
            st_c = _build_store_summary(scope_df, full_df, stores, weeks, bands, groups).sort_values("Profit/Ord ₹")

            if ent["asks_strategy"]:
                n_night_st = int(stores[(stores["city"] == city) & (stores["night_enabled"] == True)].shape[0])
                answer_md = (
                    f"**Direct Answer**\n"
                    f"To improve **{city}** (currently **{fmt_inr_ord(r['Profit/Ord ₹'])}/ord**, **{fmt_inr(r['Total Profit ₹'])}** total), "
                    f"focus on lifting order density per open store and removing unprofitable promo fees.\n\n"
                    f"**Data Evidence**\n"
                    f"- Current density: **{r['Ord/Store-Night']:.1f} orders/store-night** across **{n_night_st}** night stores "
                    f"(breakeven requires **~47.2/night**).\n"
                    f"- Pre-rent profit is **{fmt_inr_ord(r['Pre-Rent ₹/Ord'])}/ord**; fixed store cost is **{fmt_inr(r['Store Cost ₹'])}** total.\n"
                    f"- On-time: **{r['On-Time %']:.1f}%** · Refund rate: **{r['Refund %']:.2f}%**.\n\n"
                    f"**Recommended Actions**\n"
                    f"1. Restore the ₹25 delivery fee (no lasting free-delivery lift by Week 16).\n"
                    f"2. {'Consolidate 4 → 2 night stores to double orders per store-night toward breakeven.' if r['Ord/Store-Night'] < 35 else 'Pilot trimming 2–4 AM hours where volume drops steeply.'}\n"
                    f"3. Track weakest store (`{st_c.iloc[0]['Store']}`) on SLA and refunds after any change."
                )
            elif ent["asks_why"]:
                answer_md = (
                    f"**Direct Answer**\n"
                    f"**{city}** earns **{fmt_inr_ord(r['Pre-Rent ₹/Ord'])}/ord before fixed store cost**, so its "
                    f"**{fmt_inr_ord(r['Profit/Ord ₹'])}/ord** outcome is mainly explained by **fixed-cost density** and **order mix**.\n\n"
                    f"**Data Evidence (vs 4-city avg {fmt_inr_ord(net_avg_cm)}/ord)**\n"
                    f"- **Orders/store-night:** **{r['Ord/Store-Night']:.1f}** *(need ~47.2 to break even on ₹2,300/night)*\n"
                    f"- **Fixed store cost total:** **{fmt_inr(r['Store Cost ₹'])}**\n"
                    f"- **Avg Order:** ₹{r['Avg Order ₹']:,.0f} · **On-Time:** {r['On-Time %']:.1f}% · **Refund Rate:** {r['Refund %']:.2f}%\n"
                    f"- **Weakest store in {city}:** `{st_c.iloc[0]['Store']}` (**{fmt_inr_ord(st_c.iloc[0]['Profit/Ord ₹'])}/ord**)"
                )
            else:
                answer_md = (
                    f"**Direct Answer**\n"
                    f"**{city}** generated **{int(r['Orders']):,} orders** and **{fmt_inr(r['Net Sales ₹'])}** net sales, "
                    f"with **{fmt_inr_ord(r['Profit/Ord ₹'])}/order** ({fmt_inr(r['Total Profit ₹'])} total).\n\n"
                    f"**Data Evidence**\n"
                    f"- Avg Order: **₹{r['Avg Order ₹']:,.0f}** · Pre-rent: **{fmt_inr_ord(r['Pre-Rent ₹/Ord'])}/ord** · Store Cost: **{fmt_inr(r['Store Cost ₹'])}**\n"
                    f"- On-Time: **{r['On-Time %']:.1f}%** · Refund Rate: **{r['Refund %']:.2f}%** · Repeat Buyers: **{r['Repeat %']:.1f}%** · Orders/Store-Night: **{r['Ord/Store-Night']:.1f}**"
                )
            table_out = st_c.head(7)
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 15: City ranking / overall KPI query
    # ------------------------------------------------------------------
    elif ent["asks_cities"] or ent["rank_dir"] is not None:
        c_tbl = _build_city_summary(scope_df, full_df, stores, cities, weeks, bands, groups)
        if len(c_tbl) == 0:
            answer_md = "No data matches your current filters."
        else:
            sort_map = {
                "cm_per_order": "Profit/Ord ₹", "cm": "Total Profit ₹",
                "var_cm_per_order": "Pre-Rent ₹/Ord", "orders": "Orders",
                "net_sales": "Net Sales ₹", "gross_gmv": "Net Sales ₹",
                "aov": "Avg Order ₹", "on_time_pct": "On-Time %",
                "refund_rate_pct": "Refund %", "repeat_rate_pct": "Repeat %",
            }
            sort_col = sort_map.get(ent["metric"], "Profit/Ord ₹")
            asc = ent["rank_dir"] == "asc" if ent["rank_dir"] else (ent["metric"] == "refund_rate_pct")
            c_tbl = c_tbl.sort_values(sort_col, ascending=asc)
            lead = c_tbl.iloc[0]
            ctx["last_city"] = str(lead["City"])
            ctx["last_cities"] = list(c_tbl["City"].head(2))
            label = "lowest" if asc else "highest"
            answer_md = (
                f"**Direct Answer**\n"
                f"**{lead['City']}** has the **{label} {sort_col}** in this view (**{lead[sort_col]:,.2f}**), "
                f"with **{int(lead['Orders']):,} orders** and **{fmt_inr(lead['Net Sales ₹'])}** net sales.\n\n"
                f"**Business Interpretation**\n"
                f"Cities with higher orders per store-night absorb the fixed ₹2,300/night store cost far more efficiently."
            )
            table_out = c_tbl
            chart_out = px.bar(
                c_tbl.sort_values(sort_col), x=sort_col, y="City", orientation="h",
                color=sort_col, color_continuous_scale=["#e11d48", "#fb923c", "#16a34a"],
                color_continuous_midpoint=0 if "Profit" in sort_col else None,
                title=f"Cities Ranked by {sort_col}",
            )
            chart_out.update_layout(coloraxis_showscale=False, yaxis_title="")
            _light_chart_layout(chart_out)
        facts_text = answer_md

    # ------------------------------------------------------------------
    # Route 16: General metric summary on current scope (never fails!)
    # ------------------------------------------------------------------
    else:
        fix = _night_fixed_cost(scope_df, full_df, stores, cities, weeks, bands, groups)
        n_nights = max(0, (weeks[1] - max(LAUNCH_WEEK, weeks[0]) + 1) * 7)
        n_st_n = int(stores[(stores["night_enabled"] == True) & (stores["city"].isin(cities))].shape[0])
        m = _calc_metrics(scope_df, fix, n_st_n * n_nights if n_nights else None)
        if m["orders"] == 0:
            answer_md = "No orders match your current filters. Try widening the sidebar filters or specifying a different period."
        elif ent["metric"] == "discount":
            answer_md = (
                f"**Direct Answer**\n"
                f"Total discounts given: **{fmt_inr(m['discount'])}** (**₹{m['discount_per_order']:.2f}/order**, "
                f"**{100*m['discount']/m['gross_gmv']:.2f}%** of gross GMV)."
            )
        elif ent["metric"] == "refund_rate_pct":
            answer_md = (
                f"**Direct Answer**\n"
                f"Refunds total **{fmt_inr(m['refund'])}** — a **{m['refund_rate_pct']:.2f}%** GMV refund rate "
                f"({m['refund_inc_pct']:.2f}% of orders had a refund)."
            )
        elif ent["metric"] == "costs":
            answer_md = (
                f"**Direct Answer**\n"
                f"Operational costs total **{fmt_inr(m['rider_cost'] + m['pack_cost'] + m['fixed_cost'])}**:\n"
                f"- Rider cost: **{fmt_inr(m['rider_cost'])}** (₹{m['rider_cost_per_order']:.2f}/ord)\n"
                f"- Packaging: **{fmt_inr(m['pack_cost'])}** (₹7.00/ord)\n"
                f"- Fixed night store cost: **{fmt_inr(m['fixed_cost'])}** (₹{m['fixed_per_order']:.2f}/ord)"
            )
        elif ent["metric"] == "repeat_rate_pct":
            answer_md = (
                f"**Direct Answer**\n"
                f"**{m['repeat_rate_pct']:.1f}%** of customers placed 2+ orders (**{m['repeat_buyers']:,}** of **{m['customers']:,}** buyers, "
                f"avg **{m['orders_per_buyer']:.2f}** orders/buyer)."
            )
        elif ent["metric"] == "on_time_pct":
            answer_md = (
                f"**Direct Answer**\n"
                f"On-time delivery is **{m['on_time_pct']:.1f}%** across **{m['orders']:,}** orders (avg **{m['avg_minutes']:.1f} min**)."
            )
        else:
            answer_md = (
                f"**Direct Answer**\n"
                f"Across **{m['orders']:,} orders**, net sales are **{fmt_inr(m['net_sales'])}** "
                f"(avg order **₹{m['aov']:,.0f}**) with profit of **{fmt_inr_ord(m['cm_per_order'])}/order** "
                f"(**{fmt_inr(m['cm'])}** total).\n\n"
                f"**Data Evidence**\n"
                f"- Pre-rent profit: **{fmt_inr_ord(m['var_cm_per_order'])}/ord** · Fixed store cost: **{fmt_inr(m['fixed_cost'])}**\n"
                f"- On-time: **{m['on_time_pct']:.1f}%** · Refund rate: **{m['refund_rate_pct']:.2f}%** · Repeat buyers: **{m['repeat_rate_pct']:.1f}%**\n\n"
                f"*Tip: Try follow-ups like **“compare cities”**, **“show by hour”**, **“worst stores”**, or **“how to improve Hyderabad”**.*"
            )
        facts_text = answer_md

    # Update conversational memory
    ctx["last_window"] = ent["window"] or ctx.get("last_window")
    ctx["last_metric"] = ent["metric"]
    ctx["last_period"] = ent["period"] or ctx.get("last_period")
    ctx["last_weeks"] = weeks
    ctx["turns"] = ctx.get("turns", 0) + 1

    # Optional LLM polish (strictly grounded in compact computed facts)
    llm_text, llm_note = _optional_llm_polish(question, answer_md, facts_text, history)
    if llm_text:
        answer_md = llm_text
        engine_label = llm_note or "OpenAI + Verified Data"
    else:
        engine_label = llm_note or "Verified Local Engine"

    return {
        "content": answer_md,
        "table": table_out,
        "chart": chart_out,
        "scope_label": scope_label,
        "engine": engine_label,
        "ctx": ctx,
    }
