# M7 — AI Judgment: Where AI Helped, How I Checked It & Where It Was Wrong

This project used AI coding assistance throughout the workflow (profiling, SQL/Python scripts, visualization, and report drafting), paired with strict human verification at every step.

---

## 1. Where AI Helped Most
- **Faster end-to-end engineering:** Built reproducible pipelines (`src/01_profile.py` through `src/06_bonus_analysis.py`), loaded a clean SQLite database (`outputs/zippto.db`), and generated all publication-grade matplotlib charts and the Streamlit dashboard (`dashboard/app.py`) cleanly and consistently.
- **Spotting multi-column data bugs:** Helped systematically test why naive `drop_duplicates()` caught only **1,133** rows while `duplicated('order_id')` found **3,702** — uncovering the **1,022** city-spelling duplicates and **1,547** cross-system UTC/IST duplicates (`app` vs `legacy_pos`).
- **Statistical rigor & formatting:** Implemented pure-Python Welch t-tests, chi-square SRM/balance tests (`df=1` and `df=3`), delta-method 95% CIs for relative lift, a formal Difference-in-Differences novelty-decay test (`z = −7.63, p < 0.0001`), and a Day-of-Week OLS forecast with holdout backtesting (MAPE = **3.70%**).

## 2. How I Verified AI's Output (Never Trusted Blindly)
- **Independent cross-engine checks:** Every single one of the **12 SQL queries** in `sql/12_questions.sql` was cross-checked with an independent pandas calculation in `src/03_answer_12_questions.py` (**12/12 exact match assertions**).
- **Hard data-integrity assertions:** `src/02_clean_data.py` fails immediately if any unmapped city, conflicting duplicate pair, orphan refund, invalid real discount (`discount > gmv`), pre-launch night order, or non-night-store night order slips through.
- **Visual inspection of generated charts:** Visually inspected rendered PNGs directly (caught a red annotation arrow overlapping the `₹27.82` label on `m4_experiment_overview.png` and awkward `"p=<0.0001"` formatting on two charts — fixed and regenerated before finalizing).
- **Out-of-sample holdout validation:** Tested both Trend+DOW and Steady-state DOW forecast models against unseen Weeks 15–16 before choosing the better model (3.70% vs 4.61% MAPE).
- **Sensitivity checks on business definitions:** Tested Q6 contribution margin under **three** refund-handling interpretations (`−₹21.52`, `−₹24.36`, `−₹34.44`) and verified that zero-order store-nights are explicitly modeled via the `store_nights` calendar table (896 store-nights = `₹20.61L`).

## 3. One Specific Place Where AI Was Wrong (Caught & Fixed!)
- **The mistake:** While writing `src/06_bonus_analysis.py` for the **Day Halo bonus analysis**, the AI **pre-wrote the conclusion into the Markdown report template and chart title *before* running the script** — assuming the classic textbook story: *"Yes in correlation, NO causally — most of the gap is selection bias!"*
- **What the data actually showed:** When the script executed, **there was no daytime halo even in the naive comparison** (`+0.002` day orders/user, `p = 0.9602`), pre-launch baseline was already balanced (`+0.055`, `p = 0.1302`), and DiD was `−0.053` (`p = 0.0889`, n.s.).
- **How I caught & fixed it:** Reviewing the script stdout against the draft report text caught the contradiction immediately. I updated the chart title, narrative, and table interpretation in `src/06_bonus_analysis.py` and re-ran it so every single word matches the verified data.
- **Lesson learned:** Never write interpretation text ahead of inspecting computed output — always derive conclusions strictly *after* numbers execute and reconcile.

*(Secondary real catch: the AI's initial draft also wrote a hardcoded placeholder `"SRM χ²=0.91 (p=0.34)"` and an unescaped `\*` markdown string; replaced with dynamic formatted variables `{srm_chi2:.2f}` and `{fmt_p(srm_p)}` so prose can never drift from code.)*
