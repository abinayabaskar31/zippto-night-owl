# M4 — Experiment Readout: Night Free Delivery vs Control

**Executive Verdict:**
> Free delivery **statistically increases night orders/user by +14.85%** (95% CI: [+9.99%, +19.72%], p=<0.0001), **BUT:**
> 1. **It destroys contribution margin:** Variable CM per assigned user falls **₹-12.48** (-30.96%, p=<0.0001), costing **₹263,248** over 8 weeks across the 21,098 treated users.
> 2. **Strong novelty decay:** Order lift drops from **+31.9% in Weeks 9–10** to **+3.7% in Weeks 15–16** (DiD decay p=<0.0001).
> 3. **No day-order cannibalization** (or halo from the free-delivery arm): Day orders/user diff is +0.95% (p=0.2752, n.s.).

## 1. Randomization & Integrity Checks

| Check | Result | Test Stat & p-value | Pass? |
| :--- | :--- | :--- | :-: |
| **Sample Ratio Mismatch (SRM)** | Free: **21,098** (50.23%) vs Control: **20,902** (49.77%) | χ²=0.91, p=0.3389 | PASS |
| **City balance (4 cities)** | All 4 cities ~50.0%–50.5% split | χ²=2.41 (df=3), p=0.4925 | PASS |
| **Tenure at launch (days)** | Free: 253.617 vs Ctrl: 256.569 (diff -2.952) | z=-2.62, p=0.0088 | FLAG |
| **Pre-launch orders / user (W1–W8)** | Free: 3.408 vs Ctrl: 3.414 (diff -0.007) | z=-0.22, p=0.8257 | PASS |
| **Pre-launch GMV / user (₹, W1–W8)** | Free: 1961.779 vs Ctrl: 1972.911 (diff -11.131) | z=-0.62, p=0.5337 | PASS |
| **Pre-launch Var CM / user (₹, W1–W8)** | Free: 331.398 vs Ctrl: 333.569 (diff -2.171) | z=-0.70, p=0.4845 | PASS |
| **Pre-launch AOV (₹/order, W1–W8)** | Free: 575.711 vs Ctrl: 577.867 (diff -2.156) | z=-1.48, p=0.1381 | PASS |

### Treatment Fee Compliance Check (Post-launch Night Orders)

| Experiment Group | ₹0 Fee Orders | ₹25 Fee Orders | Total |
| :--- | ---: | ---: | ---: |
| `control` | 0 | 13,589 | 13,589 |
| `free_delivery` | 15,754 | 0 | 15,754 |

*(100% clean treatment delivery: zero fee leakage across arms, and 100% of day orders paid ₹15 delivery fee in both arms.)*

![A/A and Cannibalization Check](charts/m4_aa_and_cannibalization.png)

## 2. Primary, Secondary & Guardrail Metrics (Post-launch W9–W16)

| Metric | Free Delivery | Control | Abs Diff [95% CI] | Rel Lift % [95% CI] | p-value | Sig? |
| :--- | ---: | ---: | ---: | ---: | ---: | :-: |
| **Night orders / assigned user (Q12)** | 0.7467 | 0.6501 | +0.0966 [+0.0670, +0.1262] | +14.85% [+9.99%, +19.72%] | <0.0001 | Yes |
| **Night conversion rate (%)** | 21.5281 | 21.1750 | +0.3531 [-0.4307, +1.1369] | +1.67% [-2.06%, +5.40%] | 0.3773 | No |
| **Night GMV / assigned user (₹)** | 355.0855 | 308.5141 | +46.5714 [+32.0310, +61.1118] | +15.10% [+10.05%, +20.14%] | <0.0001 | Yes |
| **Night Var CM / assigned user (₹)** | 27.8211 | 40.2984 | -12.4774 [-14.1554, -10.7994] | -30.96% [-34.36%, -27.56%] | <0.0001 | Yes |
| **Night orders / night buyer (frequency)** | 3.4685 | 3.0703 | +0.3982 [+0.3291, +0.4673] | +12.97% [+10.58%, +15.36%] | <0.0001 | Yes |
| **Night repeat rate among buyers (%)** | 88.1110 | 83.2580 | +4.8529 [+3.4053, +6.3006] | +5.83% [+4.03%, +7.63%] | <0.0001 | Yes |
| **Night AOV (₹ / night order)** | 475.5359 | 474.5427 | +0.9932 [-4.1889, +6.1754] | +0.21% [-0.88%, +1.30%] | 0.7072 | No |
| **Night Var CM / night order (₹)** | 37.2584 | 61.9853 | -24.7269 [-25.8626, -23.5911] | -39.89% [-41.38%, -38.40%] | <0.0001 | Yes |
| **Day orders / assigned user** | 3.4539 | 3.4213 | +0.0326 [-0.0260, +0.0912] | +0.95% [-0.77%, +2.67%] | 0.2752 | No |
| **Day Var CM / assigned user (₹)** | 336.5496 | 331.5372 | +5.0124 [-1.0686, +11.0933] | +1.51% [-0.34%, +3.36%] | 0.1062 | No |
| **Total (Night+Day) orders / assigned user** | 4.2006 | 4.0714 | +0.1292 [+0.0635, +0.1949] | +3.17% [+1.54%, +4.81%] | 0.0001 | Yes |
| **Total (Night+Day) Var CM / assigned user (₹)** | 364.3706 | 371.8357 | -7.4650 [-13.7719, -1.1581] | -2.01% [-3.69%, -0.33%] | 0.0203 | Yes |
| **Night on-time rate (%)** | 80.3605 | 80.2561 | +0.1045 [-0.8081, +1.0170] | +0.13% [-1.01%, +1.27%] | 0.8225 | No |
| **Night refund order incidence (%)** | 4.6845 | 4.5552 | +0.1294 [-0.3521, +0.6108] | +2.84% [-7.89%, +13.57%] | 0.5988 | No |
| **Night cancellation rate (%)** | 4.2368 | 3.9307 | +0.3061 [-0.1381, +0.7503] | +7.79% [-3.98%, +19.55%] | 0.1780 | No |

*(GMV-weighted night refund rate check: Free Delivery **2.70%** vs Control **2.73%**.)*

![Experiment Overview](charts/m4_experiment_overview.png)

## 3. Novelty Effect Analysis (Week-by-Week W9–W16)

| Week | Free Ord/User | Ctrl Ord/User | Rel Lift % [95% CI] | p-value (Ord) | Free Var CM/User | Ctrl Var CM/User | Diff CM/User | p-value (CM) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| W9 | 0.1084 | 0.0794 | **+36.6%** [+26.6%, +46.5%] | <0.0001 | ₹3.97 | ₹4.74 | ₹-0.77 | 0.0006 |
| W10 | 0.1003 | 0.0789 | **+27.2%** [+17.9%, +36.5%] | <0.0001 | ₹3.84 | ₹5.01 | ₹-1.18 | <0.0001 |
| W11 | 0.0954 | 0.0851 | **+12.0%** [+3.8%, +20.2%] | 0.0023 | ₹3.51 | ₹5.26 | ₹-1.76 | <0.0001 |
| W12 | 0.0904 | 0.0790 | **+14.4%** [+5.9%, +22.9%] | 0.0004 | ₹3.37 | ₹4.87 | ₹-1.50 | <0.0001 |
| W13 | 0.0883 | 0.0801 | **+10.2%** [+1.9%, +18.5%] | 0.0112 | ₹3.31 | ₹4.96 | ₹-1.65 | <0.0001 |
| W14 | 0.0917 | 0.0815 | **+12.5%** [+4.2%, +20.8%] | 0.0017 | ₹3.47 | ₹5.10 | ₹-1.63 | <0.0001 |
| W15 | 0.0880 | 0.0819 | **+7.5%** [-0.7%, +15.6%] | 0.0619 | ₹3.22 | ₹5.05 | ₹-1.83 | <0.0001 |
| W16 | 0.0842 | 0.0843 | **-0.0%** [-7.5%, +7.4%] | 0.9940 | ₹3.14 | ₹5.31 | ₹-2.17 | <0.0001 |

**Pooled Period Check:**
- **Early (W9–W10):** +31.90% orders/user lift (p=<0.0001) · CM/user diff: ₹-1.94
- **Mid (W11–W14):** +12.28% orders/user lift (p=<0.0001) · CM/user diff: ₹-6.53
- **Late (W15–W16):** +3.67% orders/user lift (p=0.2287) · CM/user diff: ₹-4.00 (8-week equiv ≈ ₹-16.00/user)
- **Formal DiD decay test (W15–16 minus W9–10):** -0.0444 orders/user (z=-7.63, **p=<0.0001**)

![Novelty Effect](charts/m4_novelty_effect.png)

## 4. City-Level Heterogeneity

| City | n (Free / Ctrl) | Free Ord/User | Ctrl Ord/User | Order Lift % [95% CI] | Var CM/User Diff [95% CI] | p (CM) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bengaluru | 7,255 / 7,119 | 0.7359 | 0.6646 | +10.7% [+2.7%, +18.7%] | ₹-12.85 [₹-15.73, ₹-9.98] | <0.0001 |
| Mumbai | 6,387 / 6,254 | 0.7681 | 0.6503 | +18.1% [+9.1%, +27.2%] | ₹-12.26 [₹-15.31, ₹-9.22] | <0.0001 |
| Gurugram | 3,729 / 3,798 | 0.7654 | 0.6280 | +21.9% [+9.5%, +34.2%] | ₹-10.43 [₹-14.38, ₹-6.47] | <0.0001 |
| Hyderabad | 3,727 / 3,731 | 0.7124 | 0.6449 | +10.5% [-0.8%, +21.7%] | ₹-14.23 [₹-18.24, ₹-10.22] | <0.0001 |

![City Heterogeneity](charts/m4_city_heterogeneity.png)

## 5. Honest Uncertainty: Could the Experiment Result Be Wrong?
1. **Novelty effect dominates the headline (+14.85%):** Using the 8-week average lift hides severe decay from W9–10 down to W15–16 — projecting steady-state demand with +14.85% would overstate free delivery's volume upside.
2. **Shared rider capacity / SUTVA interference:** Both arms share the same 60 riders per city. Incremental free-delivery orders may slightly degrade ETA/on-time SLA for control users, biasing the treatment lift slightly upward or hurting guardrails.
3. **Fixed store cost isn't causal per user:** Because night stores stay open for both groups simultaneously, the true *unit decision* compares **variable CM** (which already drops sharply under free delivery). Closing/consolidating stores must be evaluated at the *store-market* level, not user level.
4. **8-week horizon vs long-term habit/retention:** If free delivery converts first-time night users who later stay *even after paying ₹25*, the experiment cannot observe post-removal retention yet. A follow-up **holdback test** (remove free delivery for a slice of currently-treated users) would verify true habit stickiness.
5. **Borderline SRM watch item:** While χ²=0.91 (p=0.3389) is comfortably clean, teams should always verify hashing logic when group sizes differ by ~196 users.
