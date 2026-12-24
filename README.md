# 🦉 Zippto Night Owl — Late-Night Unit Economics & A/B Experiment Analysis

**Submission for Data Analyst (Gen AI) Build Challenge**  
Author: **ABINAYA B** (`https://github.com/abinayabaskar31`)  
**Live Dashboard:** https://zippto-night-owl-zbb9jfhr6yb8ztwed3cxxg.streamlit.app  
**PDF Report:** [`report/Zippto_Night_Owl_Report.pdf`](report/Zippto_Night_Owl_Report.pdf)

---

## Executive Summary (The Verdict)
> **Fix Night Owl — do not shut it down, and end free night delivery immediately.**

- **Night orders lose ₹21.52/order** (`−₹631,513` over 8 weeks) on a fully loaded basis — **but earn `+₹48.71/order` BEFORE the ₹2,300/store-night fixed store cost.**
- **Free delivery destroyed margin & its lift vanished:** Headline lift of `+14.85%` (`p < 0.0001`) collapsed from **+36.6% (W9)** to **−0.03% (W16, `p = 0.994`)**, while costing **−₹12.48 Variable CM/user (`−₹263,248` across 21,098 treated users)**.
- **Losses concentrate in 02:00–04:00 IST & low-density cities:** `00:00–01:00 IST` is **profitable (+₹6.90/order)**, while `03:00–04:00 IST` loses **−₹124.64/order** (**58%** of all night losses). Bengaluru averages **45.0 orders/store-night** (`−₹1.77/ord`; `SBEN01` is already profitable at `+₹0.25/ord`), whereas Hyderabad (`22.6/night`, `−₹52.14/ord`) and Gurugram (`23.4/night`, `−₹50.65/ord`) run at half the density.
- **No daytime halo:** Night users do **not** order more during the day (naive diff `+0.002, p = 0.960`; DiD `−0.053, p = 0.089`).

---

## Deliverables Index

| Requirement | File |
| :--- | :--- |
| **Full Compiled Report PDF** *(incl. 1-page CFO Memo on Page 1)* | [`report/Zippto_Night_Owl_Report.pdf`](report/Zippto_Night_Owl_Report.pdf) |
| **M1 · Data Quality Audit** | [`report/M1_data_quality.md`](report/M1_data_quality.md) · [`src/02_clean_data.py`](src/02_clean_data.py) |
| **M2 · Unit Economics** | [`report/M2_unit_economics.md`](report/M2_unit_economics.md) · [`src/04_unit_economics.py`](src/04_unit_economics.py) |
| **M3 · The 12 Questions + SQL** | [`report/M3_12_questions.md`](report/M3_12_questions.md) · [`sql/12_questions.sql`](sql/12_questions.sql) |
| **M4 · Experiment Readout** | [`report/M4_experiment_readout.md`](report/M4_experiment_readout.md) · [`src/05_experiment_readout.py`](src/05_experiment_readout.py) |
| **M5 · Live Dashboard (+ Bonus Chat)** | [`dashboard/app.py`](dashboard/app.py) *(Streamlit Community Cloud ready)* |
| **M6 · 1-Page CFO Memo** | [`report/M6_cfo_memo.md`](report/M6_cfo_memo.md) |
| **M7 · AI Judgment** | [`report/M7_ai_judgment.md`](report/M7_ai_judgment.md) |
| **Bonus · Day Halo & 4-Wk Forecast** | [`report/Bonus_analysis.md`](report/Bonus_analysis.md) · [`src/06_bonus_analysis.py`](src/06_bonus_analysis.py) |
| **Walkthrough Cheat Sheet** | [`report/Walkthrough_Cheat_Sheet.md`](report/Walkthrough_Cheat_Sheet.md) |

---

## Key Numbers (M3 — 12 Questions Quick Reference)

| # | Metric | Answer |
| :-: | :--- | :--- |
| Q1 | Cleaned delivered orders (16 weeks) | **316,981** |
| Q2 | Net GMV since launch (ranked) | Bengaluru ₹3.21 Cr · Mumbai ₹2.92 Cr · Gurugram ₹1.70 Cr · Hyderabad ₹1.68 Cr |
| Q3 | Night order share since launch | **16.89%** *(29,343 / 173,726)* |
| Q4 | AOV (GMV) since launch | Night **₹475.08** · Day **₹575.30** |
| Q5 | On-time % since launch | Night **80.31%** · Day **66.58%** |
| Q6 | Contribution margin / order since launch | Night **−₹21.52** · Day **+₹97.17** |
| Q7 | Worst city (CM / night order) | **Hyderabad (−₹52.14 / night order)** |
| Q8 | Night repeat rate (2+ night orders) | **85.72%** *(7,687 / 8,968)* |
| Q9 | Refund rate (refunded GMV / GMV) | Night **2.72%** · Day **1.81%** |
| Q10 | Duplicate order rows removed | **3,702** *(naive dedup finds only 1,133)* |
| Q11 | Raw rows stamped in UTC (`legacy_pos`) | **102,224** *(30.04%)* |
| Q12 | Night orders / assigned user (lift) | Free **0.7467** · Control **0.6501** · **+14.85%** |

---

## Run Locally

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

*(Note: `dashboard/data/delivered_orders.csv.gz` (5.8 MB) is committed directly so the Streamlit dashboard runs immediately after cloning or deploying on Streamlit Community Cloud. Raw `orders.csv` (35 MB) and `outputs/zippto.db` (138 MB) are gitignored; download `zippto_night_owl_v1.1.zip` into the repo root to re-run `src/01_profile.py` → `src/07_build_pdf_report.py` end-to-end.)*

---

## Dataset Reference (v1.1)
Original dataset description: ~340,249 raw order rows over 16 weeks (from 3 Aug 2026; Night Owl launched 28 Sep 2026, Week 9), dimensions (`customers.csv`, `stores.csv`, `riders.csv`), `experiment_assignment.csv`, `cost_sheet.json`, `cost_rider_by_hour.csv`, and `questions.md`.
