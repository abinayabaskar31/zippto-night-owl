# Bonus Analyses (+30 pts) — Day Halo Effect & 4-Week Demand Forecast

## Bonus 1: Do Night Users Order More During the Day Too?

**Short answer: NO — night users do NOT order more during the day, either naively or causally.**

Checking both post-launch averages and pre-launch history (Weeks 1–8) shows virtually identical daytime ordering between night buyers and non-night buyers — debunking the idea that late-night orders automatically generate a daytime habit halo:

| Comparison Method | Night Users (n=8,968) | Non-Night Users (n=33,032) | Diff (Night − Non-Night) | p-value | Interpretation |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Naive post-launch day orders (W9–W16)** | 3.439 | 3.437 | **+0.002** | 0.9602 | Essentially zero gap |
| **Pre-launch day orders (W1–W8 baseline)** | 3.454 | 3.399 | **+0.055** | 0.1302 | Balanced before launch |
| **Difference-in-Differences (Post − Pre)** | -0.015 | +0.038 | **-0.053** | **0.0889** | No significant halo (n.s.) |

- **Who adopts night delivery?** **86.7%** of night buyers were already active daytime customers pre-launch (vs **86.2%** of non-night users).
- **Causal cross-check from the A/B experiment (M4):** Free night delivery caused `+0.95%` day orders/user (`p = 0.275`, n.s.) — zero statistically significant spillover into daytime.

### Matched Comparison by Pre-launch Order Tier

| Pre-launch Day Orders (W1–W8) | Night Users | Non-Night Users | Night Post Day | Non-Night Post Day | Diff [95% CI] | p-value |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1,193 | 4,563 | 1.21 | 1.28 | -0.07 [-0.16, +0.03] | 0.1577 |
| 1–2 | 2,998 | 11,166 | 2.20 | 2.21 | -0.01 [-0.09, +0.06] | 0.7606 |
| 3–5 | 2,894 | 10,633 | 3.68 | 3.72 | -0.04 [-0.14, +0.06] | 0.4536 |
| 6–10 | 1,589 | 5,619 | 5.94 | 5.93 | +0.02 [-0.16, +0.20] | 0.8420 |
| 11+ | 294 | 1,051 | 9.22 | 9.68 | -0.47 [-0.99, +0.06] | 0.0814 |

![Day Halo Analysis](charts/bonus_day_halo.png)

### Dose-Response Among Night Buyers

| Night Orders (W9–W16) | Users | Pre-launch Day Avg | Post-launch Day Avg | Change (Post − Pre) |
| :--- | ---: | ---: | ---: | ---: |
| 1 | 1,281 | 3.34 | 3.43 | +0.09 |
| 2 | 2,056 | 3.46 | 3.44 | -0.01 |
| 3–4 | 3,660 | 3.50 | 3.44 | -0.06 |
| 5+ | 1,971 | 3.44 | 3.44 | +0.00 |

---

## Bonus 2: 4-Week Night Demand Forecast (Weeks 17–20)

- **Selected model:** Steady-state Day-of-Week OLS (fit on W11–W16, post-novelty)
- **Backtest accuracy (train → holdout W15–W16, 14 days):**
  - Trend + DOW model (W9–W14 train): MAE = **23.6** orders/day, MAPE = **4.6%**
  - Steady-state DOW model (W11–W14 train): MAE = **18.3** orders/day, MAPE = **3.7%**

### Weekly Forecast Table (23 Nov – 20 Dec 2026)

| Week | Dates | Forecast Orders | 95% PI | Orders / Store-Night | Est. CM (Status Quo) | Est. CM (End Free Delivery*) |
| :--- | :--- | ---: | :--- | ---: | ---: | ---: |
| W17 | 23 Nov–29 Nov | **3,605** | [3,489, 3,721] | 32.2 | ₹-81,994 | ₹-34,133 |
| W18 | 30 Nov–06 Dec | **3,605** | [3,489, 3,721] | 32.2 | ₹-81,994 | ₹-34,133 |
| W19 | 07 Dec–13 Dec | **3,605** | [3,489, 3,721] | 32.2 | ₹-81,994 | ₹-34,133 |
| W20 | 14 Dec–20 Dec | **3,605** | [3,489, 3,721] | 32.2 | ₹-81,994 | ₹-34,133 |
| **4-Wk Total** | **23 Nov – 20 Dec** | **14,421** | — | — | **₹-327,975** | **₹-136,531** |

*\*Assumes zero demand loss when removing free delivery, directly supported by Week 16's **−0.03% (p=0.994)** steady-state lift. Ending free delivery alone saves **~₹191,444 every 4 weeks** (~₹2,488,769/year run-rate) before any store or hour optimization!*

![4-Week Night Demand Forecast](charts/bonus_4wk_forecast.png)

### Day-of-Week Seasonality (W9–W16)

| Day | Avg Night Orders | Std Dev |
| :--- | ---: | ---: |
| Mon | 516.8 | 31.5 |
| Tue | 530.0 | 15.3 |
| Wed | 538.5 | 42.7 |
| Thu | 509.5 | 37.8 |
| Fri | 526.2 | 15.2 |
| Sat | 520.8 | 33.7 |
| Sun | 526.1 | 29.8 |
