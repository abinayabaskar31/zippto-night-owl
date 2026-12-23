# CFO Decision Memo — Zippto Night Owl

**To:** CFO, CEO & VP Growth | **From:** Data Analytics | **Date:** 24 November 2026  
**Subject:** Recommendation on Late-Night (00:00–04:00 IST) Delivery & Free-Delivery Promo

---

## Decision: **Fix Night Owl — Do Not Shut It Down (End Free Delivery Immediately)**

Night Owl **currently loses ₹21.52 per order (−₹631,513 over 8 weeks)**, so the CFO is right that the *current setup* burns cash. However, **unit economics before fixed store cost are positive (+₹48.71/order)** — this is a **fixed-cost density & promo-pricing problem**, not a broken product.

Execute three targeted changes in Week 17:
1. **End free night delivery immediately** (restore ₹25 delivery fee across all users).
2. **Pilot trimming hours to 00:00–02:00 IST** (cut 02:00–04:00 IST, *subject to hourly lease/staffing flexibility*).
3. **Consolidate Hyderabad & Gurugram** from **4 → 2 night-enabled stores each** to push store density toward the **47.2 orders/store-night** breakeven.

*Expected impact: Ending free delivery alone saves **~₹1.91L every 4 weeks (~₹24.9L/year)**. Combining all three levers moves Night Owl from **−₹6.3L/8 weeks** to **approximately breakeven / margin-positive** without abandoning Bengaluru (nearly breakeven at −₹1.77/order) or Mumbai (−₹9.41/order).*

---

## 3 Pieces of Evidence

1. **Free delivery destroys margin and its order lift collapsed to zero (M4 Experiment):**
   - Headline 8-week lift (`+14.85%` night orders/user, `0.7467` vs `0.6501`, `p < 0.0001`) hides a **severe novelty effect**: weekly lift decayed from **+36.6% (W9)** → **+12.0% (W11)** → **−0.03% (W16, `p = 0.994`)** *(DiD decay `p < 0.0001`)*.
   - Free delivery did **not** grow new-user conversion (`21.53%` vs `21.18%`, `p = 0.377`) or AOV (`+0.21%`, `p = 0.707`).
   - Instead, it cut Variable CM/order by **−₹24.73** (`₹37.26` vs `₹61.99`) and destroyed **−₹12.48 Variable CM/user (−₹263,248 over 8 weeks across 21,098 treated users)**.

2. **Losses are concentrated in low-volume hours (02–04 AM) and low-density cities (M2):**
   - Variable economics are **healthy (+₹48.71/order)**; fixed cost of **₹2,300/store-night** (`₹20.61L` over 8 weeks) creates the loss.
   - At ₹575/store-hour fixed cost: **00:00–01:00 IST is profitable (+₹6.90/order, +₹84.8K)**, whereas **03:00–04:00 IST loses −₹124.64/order (−₹369.3K — 58% of all night losses!)**.
   - **Bengaluru** averages **45.0 orders/store-night** (`−₹1.77/order`; `SBEN01` is already profitable at `+₹0.25/order`), while **Hyderabad** (`22.6/night`, `−₹52.14/order`) and **Gurugram** (`23.4/night`, `−₹50.65/order`) run at half the density.

3. **Growth's "daytime habit halo" is not supported by the data (Bonus 1 & M3):**
   - Night repeat rate is strong (**85.72%** placed 2+ night orders), showing genuine niche late-night demand.
   - However, night buyers do **not** order more during the day: naive post-launch diff is `+0.002` orders/user (`p = 0.960`), and Difference-in-Differences (Post − Pre) is **`−0.053` (`p = 0.089`, n.s.)**. The free-delivery experiment also showed zero day spillover (`+0.95%`, `p = 0.275`).

---

## Key Risks & Mitigations

| Risk | Mitigation |
| :--- | :--- |
| **Longer delivery radius when consolidating Hyd/Gur (4 → 2 stores)** could hurt the 15-min SLA (currently 80.3% on-time) and raise refunds (currently 2.72% vs 1.81% day). | Track on-time % & refund rate weekly; run a 2-week pilot in **one** city (Hyderabad) before rolling out to Gurugram. |
| **Fixed night store cost may not scale down hourly** (minimum shift / lease commitments). | Audit staffing contracts before cutting 02:00–04:00 IST; if shifts are locked at 4 hours, focus on store consolidation + ending free delivery first. |
| **Unexpected churn after removing free delivery** (if some users anchored on ₹0). | Hold back a **10% control cohort** on ₹0 delivery for 4 weeks post-change to verify zero retention loss vs the W16 baseline (`−0.03%`). |

**Next 30-Day Scorecard:** Night CM/order `≥ ₹0` (up from `−₹21.52`), Orders/store-night `≥ 47`, On-time SLA `≥ 80%`, Night refund rate `< 2.5%`.
