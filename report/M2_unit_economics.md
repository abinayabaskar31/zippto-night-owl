# M2 — Unit Economics Analysis

**Bottom line: Are night orders margin-positive?**
> **No — on a fully loaded basis, night orders lose ₹21.52 per order (−₹631,513 over 8 weeks).** However, they are **strongly margin-positive before fixed store cost (+₹48.71/order)**. Night loses money solely because average volume (**32.7** orders/store-night) sits below the breakeven threshold of **47.2** orders/store-night.

## 1. Per-Order Margin Waterfall (Since Launch: Weeks 9–16)

| Line Item (₹ / delivered order) | Night (00–04 IST) | Day (All Other Hours) | Gap (Night − Day) |
| :--- | ---: | ---: | ---: |
| Orders | 29,343 | 144,383 | — |
| Gross GMV (AOV) | ₹475.08 | ₹575.30 | ₹-100.22 |
| − Discount | −₹10.84 | −₹11.73 | ₹+0.89 |
| **Gross margin on goods (22%)** | **₹102.13** | **₹123.99** | ₹-21.85 |
| + Delivery fee collected | +₹11.58 | +₹15.00 | ₹-3.42 |
| **= Net Revenue** | **₹113.71** | **₹138.99** | ₹-25.28 |
| − Rider cost | −₹58.00 | −₹34.81 | ₹-23.19 |
| − Packaging | −₹7.00 | −₹7.00 | ₹0.00 |
| **= Variable CM (before fixed store cost)** | **+₹48.71** | **+₹97.17** | ₹-48.46 |
| − Night store fixed cost (₹2,300/store-night) | −₹70.23 | ₹0.00 | −₹70.23 |
| **= Contribution Margin / Order** | **₹-21.52** | **₹+97.17** | **₹-118.70** |
| **Total Contribution Margin (8 weeks)** | **−₹631,513.43** | **+₹14,030,313.76** | — |

![Margin Waterfall](charts/m2_margin_waterfall.png)

## 2. Profitability by Hour Band (Since Launch)

| Hour Band (IST) | Orders | AOV (₹) | Net Rev (₹) | Rider (₹) | Var CM (₹) | Fixed Store (₹) | CM / Order (₹) | Total CM (₹) | On-Time % | Refund % |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 00-01 (Early Night) | 21,077 | ₹474.73 | ₹113.58 | ₹58.00 | ₹+48.58 | ₹70.23 | **₹-21.65** | ₹-456,377 | 80.6% | 2.66% |
| 02-03 (Late Night) | 8,266 | ₹475.95 | ₹114.04 | ₹58.00 | ₹+49.04 | ₹70.23 | **₹-21.19** | ₹-175,137 | 79.6% | 2.87% |
| 06-11 (Morning) | 30,545 | ₹573.51 | ₹138.61 | ₹34.00 | ₹+97.61 | ₹0.00 | **₹+97.61** | ₹+2,981,613 | 66.5% | 1.88% |
| 12-16 (Afternoon) | 39,435 | ₹579.37 | ₹139.88 | ₹34.00 | ₹+98.88 | ₹0.00 | **₹+98.88** | ₹+3,899,385 | 67.1% | 1.80% |
| 17-21 (Evening Peak) | 59,747 | ₹573.48 | ₹138.58 | ₹34.00 | ₹+97.58 | ₹0.00 | **₹+97.58** | ₹+5,829,943 | 66.1% | 1.77% |
| 22-23 (Late Evening) | 14,656 | ₹575.48 | ₹139.02 | ₹42.00 | ₹+90.02 | ₹0.00 | **₹+90.02** | ₹+1,319,373 | 67.3% | 1.85% |

## 3. Night Hour-by-Hour View (Equal Fixed Store Cost = ₹575/store-hour)

| Hour (IST) | Orders | Var CM / Order | Fixed Cost / Order | CM / Order | Total CM (8 wks) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 00:00–01:00 | 12,281 | ₹+48.85 | ₹41.95 | **₹+6.90** | ₹+84,758 |
| 01:00–02:00 | 8,796 | ₹+48.20 | ₹58.57 | **₹-10.38** | ₹-91,267 |
| 02:00–03:00 | 5,303 | ₹+48.93 | ₹97.15 | **₹-48.22** | ₹-255,710 |
| 03:00–04:00 | 2,963 | ₹+49.24 | ₹173.88 | **₹-124.64** | ₹-369,294 |

![City x Hour Band & Night Hours](charts/m2_cm_by_hour_city.png)

## 4. Store-Level Reality (16 Night-Enabled Stores)
- **1 of 16** night-enabled stores are already **margin-positive** at night; **15 of 16** lose money.
- Network breakeven is **47.2 orders/store-night** (₹2,300 ÷ ₹48.71).

| Store | City | Orders | Orders / Night | Breakeven / Night | Var CM / Ord | Fixed / Ord | CM / Order | Total CM (8 wks) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `SBEN01` | Bengaluru | 2,588 | 46.2 | 46.0 | ₹+50.01 | ₹49.77 | **₹+0.25** | ₹+637 |
| `SBEN03` | Bengaluru | 2,471 | 44.1 | 46.1 | ₹+49.84 | ₹52.12 | **₹-2.28** | ₹-5,644 |
| `SBEN00` | Bengaluru | 2,517 | 44.9 | 47.1 | ₹+48.81 | ₹51.17 | **₹-2.36** | ₹-5,953 |
| `SBEN02` | Bengaluru | 2,494 | 44.5 | 47.0 | ₹+48.90 | ₹51.64 | **₹-2.75** | ₹-6,856 |
| `SMUM02` | Mumbai | 2,311 | 41.3 | 46.5 | ₹+49.44 | ₹55.73 | **₹-6.29** | ₹-14,538 |
| `SMUM01` | Mumbai | 2,248 | 40.1 | 48.4 | ₹+47.51 | ₹57.30 | **₹-9.78** | ₹-21,990 |
| `SMUM00` | Mumbai | 2,169 | 38.7 | 46.6 | ₹+49.32 | ₹59.38 | **₹-10.07** | ₹-21,833 |
| `SMUM03` | Mumbai | 2,245 | 40.1 | 50.3 | ₹+45.76 | ₹57.37 | **₹-11.61** | ₹-26,061 |
| `SHYD03` | Hyderabad | 1,298 | 23.2 | 45.4 | ₹+50.70 | ₹99.23 | **₹-48.53** | ₹-62,992 |
| `SGUR02` | Gurugram | 1,308 | 23.4 | 46.6 | ₹+49.36 | ₹98.47 | **₹-49.11** | ₹-64,235 |
| `SGUR03` | Gurugram | 1,322 | 23.6 | 48.6 | ₹+47.28 | ₹97.43 | **₹-50.14** | ₹-66,292 |
| `SGUR01` | Gurugram | 1,340 | 23.9 | 50.2 | ₹+45.79 | ₹96.12 | **₹-50.33** | ₹-67,437 |
| `SHYD01` | Hyderabad | 1,263 | 22.6 | 46.3 | ₹+49.67 | ₹101.98 | **₹-52.31** | ₹-66,070 |
| `SGUR00` | Gurugram | 1,269 | 22.7 | 47.5 | ₹+48.37 | ₹101.50 | **₹-53.13** | ₹-67,417 |
| `SHYD00` | Hyderabad | 1,260 | 22.5 | 47.5 | ₹+48.40 | ₹102.22 | **₹-53.82** | ₹-67,813 |
| `SHYD02` | Hyderabad | 1,240 | 22.1 | 46.2 | ₹+49.82 | ₹103.87 | **₹-54.05** | ₹-67,021 |

![Store Breakeven](charts/m2_store_breakeven.png)

## 5. Weekly Night Trend (Weeks 9–16)

| Week | Night Orders | Orders / Store-Night | Avg Deliv. Fee | Var CM / Ord | Fixed / Ord | CM / Order | Total CM |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| W9 | 3,946 | 35.2 | ₹10.51 | ₹+46.32 | ₹65.28 | **₹-18.96** | ₹-74,807 |
| W10 | 3,766 | 33.6 | ₹10.95 | ₹+49.31 | ₹68.40 | **₹-19.09** | ₹-71,907 |
| W11 | 3,791 | 33.8 | ₹11.73 | ₹+48.53 | ₹67.95 | **₹-19.42** | ₹-73,619 |
| W12 | 3,560 | 31.8 | ₹11.60 | ₹+48.54 | ₹72.36 | **₹-23.82** | ₹-84,808 |
| W13 | 3,538 | 31.6 | ₹11.84 | ₹+49.09 | ₹72.81 | **₹-23.72** | ₹-83,929 |
| W14 | 3,637 | 32.5 | ₹11.71 | ₹+49.42 | ₹70.83 | **₹-21.40** | ₹-77,843 |
| W15 | 3,567 | 31.8 | ₹11.99 | ₹+48.62 | ₹72.22 | **₹-23.60** | ₹-84,180 |
| W16 | 3,538 | 31.6 | ₹12.44 | ₹+50.08 | ₹72.81 | **₹-22.73** | ₹-80,420 |

![Weekly Night Trend](charts/m2_weekly_cm_trend.png)

## 6. High-Level Strategic Levers (8-Week Impact Estimate)

| Lever | Est. 8-Week Night CM | Change vs Status Quo | Key Caveat |
| :--- | ---: | ---: | :--- |
| Status quo (16 stores, 00–04 AM, 50% free delivery) | ₹-631,513 | — | Current baseline |
| **A. Trim hours to 00:00–02:00 IST** (if store cost scales hourly) | **₹-6,509** | **₹+625,004** | Assumes 50% of fixed night cost is saved & no demand shift |
| **B. Keep Bengaluru + Mumbai only** (close Hyd + Gur night) | **₹-102,237** | **₹+529,276** | Gives up 10,300 orders & potential habit-building |
| **C. Consolidate Hyd & Gur 4 → 2 stores each** (85% demand retained) | **₹-191,482** | **₹+440,031** | Delivery radius & SLA risk; 100% retention gives ₹-116,313 |
| **D. End free-delivery waiver** (upper bound, 0% demand drop) | **₹-237,663** | **₹+393,850** | Real impact depends on M4 price elasticity / lift |

*Note: Exact net effect of ending free delivery is quantified rigorously in **M4 (Experiment Readout)**.*
