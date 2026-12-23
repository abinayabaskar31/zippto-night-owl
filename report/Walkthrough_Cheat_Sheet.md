# Walkthrough Prep Cheat Sheet (3 Likely Interview Questions)

The brief tells you exactly what reviewers will ask in the live walkthrough. Keep these 3 crisp answers ready in your own words:

---

### 1. "Walk me through a data cleaning decision you made."
- **Best story — Hidden duplicate `order_id` rows (3,702, NOT 1,133!):**
  - On raw `orders.csv`, `df.drop_duplicates()` catches only **1,133** exact duplicates.
  - Why? Because **1,022** duplicates differ in city spelling (e.g., `Mumbai` vs `Bombay`), and **1,547** duplicates were ingested from two systems (`app` in IST vs `legacy_pos` in UTC — same moment in time, different string format!).
  - Once I standardized all **13 city spellings → 4 cities** and converted all **102,224 `legacy_pos` UTC rows → IST (+05:30)**, **all 3,702 duplicate pairs were 100% identical (0 conflicts)**.
- **Backup gem — Refund timestamp trap:**
  - Every `-R` refund row is stamped **exactly +6 hours (360 min)** after its parent order!
  - If you filter refunds on their own timestamp, **4,303 refunds** land in the wrong day/night window and **33** leak from pre-launch into post-launch. Joining via `parent_order_id` fixes it completely.

---

### 2. "How did you compute contribution margin?"
- From `cost_sheet.json` and `cost_rider_by_hour.csv`:
  1. **Net Revenue** = `22% × (GMV − discount) + delivery_fee`
  2. **Variable Costs** = hourly rider cost (`₹58` at 00–03 IST, `₹42` at 04–05/22–23, `₹34` at 06–21) + `₹7` packaging
  3. **Variable CM (before fixed store cost)** = **`+₹48.71/order` at night** (vs `+₹97.17` day)
  4. **Fixed Night Store Cost** = `₹2,300 × 16 night-enabled stores × 56 nights` = **`₹2,060,800`** (explicitly modeled via a `store_nights` calendar table of **896 store-nights**, including any zero-order store-nights — actual minimum was 10 orders/night).
  5. **Fully Loaded CM / Night Order** = `+₹48.71 − ₹70.23` = **`−₹21.52/order`** (`−₹631,513` total).
- **Refund sensitivity check:** Per `cost_sheet.json` verbatim = **−₹21.52**; if 22% applies after refunds = **−₹24.36**; worst-case 100% refund hit = **−₹34.44**. Conclusion never changes!

---

### 3. "Could the experiment result be wrong?"
- **Short answer: Yes — for 4 honest reasons (and the biggest one is novelty decay!):**
  1. **Novelty effect already reversed the headline:** The 8-week average lift is **+14.85%**, but week-by-week it dropped from **+36.6% (W9)** → **−0.03% (W16, p = 0.994)** (DiD decay `p < 0.0001`). Treating +14.85% as permanent would be a huge mistake!
  2. **Shared rider capacity / SUTVA interference:** Both arms share the same 60 riders/city. Free-delivery demand could congest riders slightly and affect control ETAs/cancellations.
  3. **Unobserved post-promo retention:** If free delivery built sticky habits beyond Week 16, only a post-experiment **holdback test** (remove free delivery for 90% of treated users, keep 10% free for 4 weeks) can measure it directly.
  4. **Minor baseline tenure flag:** `free_delivery` users signed up **2.95 days** later on average (`253.6` vs `256.6`, `p = 0.0088`) — tiny (~1%) and pre-launch orders/GMV/AOV were all perfectly balanced (`p > 0.13`), so almost certainly random chance, though worth verifying hash logic.
