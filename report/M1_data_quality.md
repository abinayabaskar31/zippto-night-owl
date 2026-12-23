# M1 — Data Quality & Cleaning Audit

All raw files in the repo root were left untouched. Cleaning runs end-to-end via `src/02_clean_data.py`.

## Before & After Summary

| # | Issue | Scope | Rows Before | Rows Affected | Rows After | Fix Applied |
| :-: | :--- | :--- | ---: | ---: | ---: | :--- |
| 1 | **City spelling & whitespace variants** | All raw rows | 340,249 | 102,359 | 340,249 | Mapped 13 raw variants (case, trailing spaces, Bangalore/BLR, Bombay, Gurgaon, Hyd) to 4 canonical cities. |
| 2 | **Mixed UTC and IST timestamps** | All raw rows (source_system = 'legacy_pos') | 340,249 | 102,224 | 340,249 | Parsed all legacy_pos timestamps as UTC and converted to Asia/Kolkata (+05:30). Kept app timestamps as IST. |
| 3 | **Duplicate order_id rows** | All raw rows | 340,249 | 3,702 | 336,547 | Deduplicated by order_id after normalizing city spellings and UTC->IST timestamps (kept 1 row per order_id, preferring app). |
| 4 | **Test / QA orders (is_test = True)** | Deduplicated rows | 336,547 | 900 | 335,647 | Removed rows where is_test = True (all belong to customer_id = 'C_TEST_QA'). |
| 5 | **Refunds stored as negative '-R' rows** | Unique non-test rows | 335,647 | 10,005 | 325,642 | Separated REFUNDED rows into refunds_clean.csv, linked via parent_order_id (stripped '-R'), and aggregated positive refund_amount onto parent delivered order. |
| 6 | **Cancelled orders (null delivered_minutes)** | Unique non-test order rows | 325,642 | 8,661 | 316,981 | Kept in orders_all_clean.csv for cancellation tracking; excluded from delivered_orders_clean.csv (used for all business questions). |

## Key Details & Why Each Decision Matters

### 1. City spelling variants (13 raw spellings → 4 cities)

| Canonical City | Raw Spelling | Raw Rows |
| :--- | :--- | ---: |
| Bengaluru | `Bengaluru` | 80,300 |
| Bengaluru | `bengaluru ` | 11,624 |
| Bengaluru | `Bangalore` | 11,578 |
| Bengaluru | `BLR` | 11,501 |
| Gurugram | `Gurugram` | 42,640 |
| Gurugram | `Gurgaon` | 9,228 |
| Gurugram | `gurugram` | 9,088 |
| Hyderabad | `Hyderabad` | 42,111 |
| Hyderabad | `hyderabad ` | 9,041 |
| Hyderabad | `Hyd` | 9,035 |
| Mumbai | `Mumbai` | 72,839 |
| Mumbai | `Bombay` | 15,687 |
| Mumbai | `mumbai` | 15,577 |

### 2. Mixed UTC and IST timestamps (`legacy_pos`)
- **102,224** raw rows come from `source_system = 'legacy_pos'` and are stamped in UTC (`...T...Z`).
- All **238,025** `app` rows are stamped in IST.
- Converting UTC → IST (+05:30) flips **17,710** raw rows across the midnight–4 AM window (**7,504** night→day, **10,206** day→night).
- Without this fix, night order volume, rider costs, and unit economics are severely distorted.

### 3. Duplicate `order_id` rows (3,702 removed — not 1,133!)
- A naive `df.drop_duplicates()` on raw data catches only **1,133** exact duplicates.
- After standardizing city spellings, exact duplicates rise to **2,155** (e.g. same order listed under `Mumbai` and `Bombay`).
- After also converting `legacy_pos` UTC timestamps to IST, **all 3,702 duplicate `order_id` rows are 100% identical** across every business field (0 conflicting pairs).
- Breakdown of removed duplicates: **3,477** `DELIVERED`, **123** `REFUNDED`, **102** `CANCELLED` (includes **17** test rows).

### 4. Test / QA orders
- **917** raw rows have `is_test = True` (all linked to `customer_id = 'C_TEST_QA'`).
- After deduplication, **900** unique test rows remain and are removed (**870** `DELIVERED`, **30** `CANCELLED`).
- All **168** rows where `discount > gmv` (`gmv = ₹1.00`) are inside these QA test rows — zero real orders have invalid discounts.

### 5. Refund rows (`-R` suffix, negative GMV)
- **10,005** unique `REFUNDED` rows are stored as separate negative rows with `-R` appended to `order_id`.
- Every refund matches a real `DELIVERED` parent order (0 orphans, 0 exceeding parent GMV, 66 full refunds, 9,939 partial refunds).
- **Important catch:** every refund row is timestamped **exactly 6 hours (360 minutes) after its parent order**. Filtering refunds on their own timestamp misattributes **4,303** refunds to the wrong day/night window and pulls **33** pre-launch refunds into post-launch.
- Fix: store refunds separately in `outputs/refunds_clean.csv` linked via `parent_order_id`, and attach positive `refund_amount` directly onto the parent delivered order in `outputs/delivered_orders_clean.csv`.

### 6. Reconciliation Check

| Stage | Row Count |
| :--- | ---: |
| Raw `orders.csv` | 340,249 |
| Minus duplicate `order_id` rows | −3,702 |
| Minus unique QA test rows (`is_test = True`) | −900 |
| Minus separated refund rows (`-R`) | −10,005 |
| **Clean unique order rows (`orders_all_clean.csv`)** | **325,642** |
| Minus `CANCELLED` orders | −8,661 |
| **Clean delivered orders (`delivered_orders_clean.csv`)** | **316,981** |

## Post-Cleaning Integrity Checks (All Passed)
- 0 unmapped cities; 0 city mismatches vs `stores.csv`, `riders.csv`, or `customers.csv`.
- 0 unparseable timestamps; delivered dates cover exact 16 weeks (**2026-08-03** to **2026-11-22**, 56 post-launch nights).
- 0 pre-launch night orders; 0 night orders placed at `night_enabled = False` stores.
- 0 null `delivered_minutes`, `experiment_group`, `night_enabled`, or `rider_cost_per_order` in `delivered_orders_clean.csv`.
- 0 real orders with `discount > gmv` or `refund_amount > parent_gmv`.

## Clean Output Files
- `outputs/delivered_orders_clean.csv` — 1 row per cleaned delivered order, enriched with refunds, IST fields, week/night flags, experiment group, and hourly rider cost.
- `outputs/orders_all_clean.csv` — delivered + cancelled unique non-test orders (for cancellation rate checks).
- `outputs/refunds_clean.csv` — unique refund events linked to parent order metadata.
- `outputs/m1_data_quality_audit.csv` — machine-readable before/after audit log.
- `outputs/m1_city_spellings.csv` — raw-to-canonical city mapping counts.
