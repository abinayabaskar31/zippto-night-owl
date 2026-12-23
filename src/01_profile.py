"""Step 1: Exhaustive profiling of all Zippto Night Owl raw dataset files."""
import json
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"E:\Hackthon")
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

print("=" * 80)
print("ZIPPTO NIGHT OWL — RAW DATA PROFILING")
print("=" * 80)

# Load all files as raw strings first for orders to catch formatting quirks
orders_str = pd.read_csv(ROOT / "orders.csv", dtype=str, keep_default_na=False)
orders = pd.read_csv(ROOT / "orders.csv")
customers = pd.read_csv(ROOT / "customers.csv")
stores = pd.read_csv(ROOT / "stores.csv")
riders = pd.read_csv(ROOT / "riders.csv")
exp = pd.read_csv(ROOT / "experiment_assignment.csv")
rider_cost = pd.read_csv(ROOT / "cost_rider_by_hour.csv")
cost_sheet = json.loads((ROOT / "cost_sheet.json").read_text())

print("\n--- 1. TABLE SHAPES & DUPLICATES ---")
for name, df in [
    ("orders", orders),
    ("customers", customers),
    ("stores", stores),
    ("riders", riders),
    ("experiment_assignment", exp),
    ("cost_rider_by_hour", rider_cost),
]:
    print(f"{name:25s} shape={str(df.shape):16s} exact_dup_rows={df.duplicated().sum()}")

print("\n--- 2. COST SHEET ---")
print(json.dumps(cost_sheet, indent=2))

print("\n--- 3. DIMENSIONS CHECK ---")
print("\ncustomers:")
print(f"  unique customer_id: {customers['customer_id'].nunique()} / {len(customers)}")
print(f"  nulls:\n{customers.isna().sum().to_dict()}")
print(f"  cities: {customers['city'].value_counts(dropna=False).to_dict()}")
print(f"  signup_date min={customers['signup_date'].min()} max={customers['signup_date'].max()}")

print("\nstores:")
print(f"  unique store_id: {stores['store_id'].nunique()} / {len(stores)}")
print(stores.groupby(["city", "night_enabled"]).size().unstack(fill_value=0))

print("\nriders:")
print(f"  unique rider_id: {riders['rider_id'].nunique()} / {len(riders)}")
print(f"  cities: {riders['city'].value_counts(dropna=False).to_dict()}")

print("\nexperiment_assignment:")
print(f"  unique customer_id: {exp['customer_id'].nunique()} / {len(exp)}")
print(f"  nulls: {exp.isna().sum().to_dict()}")
print(f"  groups: {exp['experiment_group'].value_counts(dropna=False).to_dict()}")
print(f"  assigned_at: {exp['assigned_at'].value_counts(dropna=False).to_dict()}")
print(f"  in exp not in customers: {len(set(exp['customer_id']) - set(customers['customer_id']))}")
print(f"  in customers not in exp: {len(set(customers['customer_id']) - set(exp['customer_id']))}")

print("\n--- 4. ORDERS.CSV DEEP DIVE ---")
print("dtypes:\n", orders.dtypes.to_dict())
print("\nnull counts:\n", orders.isna().sum().to_dict())
print("\nexact duplicate rows (all cols):", orders.duplicated().sum())
print("duplicate order_id rows (keep=first):", orders.duplicated(subset=["order_id"]).sum())
print("unique order_id:", orders["order_id"].nunique())

print("\nstatus value counts:")
print(orders["status"].value_counts(dropna=False))

print("\nis_test value counts:")
print(orders["is_test"].value_counts(dropna=False))

print("\nsource_system value counts:")
print(orders["source_system"].value_counts(dropna=False))

print("\nsource_system vs timestamp format check:")
has_t = orders_str["created_at"].str.contains("T", na=False)
has_z = orders_str["created_at"].str.endswith("Z", na=False)
has_plus = orders_str["created_at"].str.contains(r"\+", na=False)
print(pd.crosstab(
    orders_str["source_system"],
    [has_t.rename("has_T"), has_z.rename("ends_Z"), has_plus.rename("has_plus")]
))

print("\nSample created_at per source_system:")
for ss in orders_str["source_system"].unique():
    print(f"  {ss}: {orders_str.loc[orders_str['source_system'] == ss, 'created_at'].head(5).tolist()}")

print("\nraw city spellings (exact repr & count):")
vc_city = orders_str["city"].value_counts(dropna=False)
for k, v in vc_city.items():
    print(f"  {k!r:20s} : {v}")

print("\npromo_code value counts:")
print(orders_str["promo_code"].value_counts(dropna=False))

print("\npromised_minutes value counts:")
print(orders["promised_minutes"].value_counts(dropna=False).sort_index())

print("\ndelivery_fee value counts:")
print(orders["delivery_fee"].value_counts(dropna=False).sort_index())

print("\nNumeric summaries (all raw rows):")
print(orders[["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]].describe(percentiles=[0.001, 0.01, 0.05, 0.5, 0.95, 0.99, 0.999]))

print("\n--- 5. SPECIAL ANOMALY CHECKS ---")
print("gmv < 0 by status:", orders.loc[orders["gmv"] < 0, "status"].value_counts(dropna=False).to_dict())
print("gmv == 0 by status:", orders.loc[orders["gmv"] == 0, "status"].value_counts(dropna=False).to_dict())
print("discount < 0:", (orders["discount"] < 0).sum())
print("discount > gmv (excluding gmv<0):", ((orders["discount"] > orders["gmv"]) & (orders["gmv"] >= 0)).sum())
print("delivery_fee < 0:", (orders["delivery_fee"] < 0).sum())
print("delivered_minutes <= 0:", (orders["delivered_minutes"] <= 0).sum())
print("delivered_minutes > 60:", (orders["delivered_minutes"] > 60).sum())
print("delivered_minutes null by status:", orders.loc[orders["delivered_minutes"].isna(), "status"].value_counts(dropna=False).to_dict())

print("\nDuplicate order_id breakdown by status & is_test & source_system:")
dup_mask = orders.duplicated(subset=["order_id"], keep=False)
print(f"Total rows involved in duplicate order_ids: {dup_mask.sum()}")
dup_df = orders.loc[dup_mask].copy()
dup_exact_mask = orders.duplicated(keep=False)
print(f"Total rows involved in EXACT duplicate rows: {dup_exact_mask.sum()}")
print(f"order_ids with conflicting non-identical duplicate rows: "
      f"{orders.loc[dup_mask & ~dup_exact_mask, 'order_id'].nunique()}")
print("Sample duplicate order_ids (if any non-exact):")
non_exact_ids = orders.loc[dup_mask & ~dup_exact_mask, "order_id"].unique()[:5]
for oid in non_exact_ids:
    print(orders.loc[orders["order_id"] == oid].to_string())

print("\nDuplicate order_id count distribution (how many copies?):")
print(orders["order_id"].value_counts().value_counts().sort_index())

print("\nCheck duplicates with status=REFUNDED or is_test=True or source_system=legacy_pos:")
dup_extra = orders[orders.duplicated(subset=["order_id"], keep="first")]
print("  extra dup by status:", dup_extra["status"].value_counts(dropna=False).to_dict())
print("  extra dup by is_test:", dup_extra["is_test"].value_counts(dropna=False).to_dict())
print("  extra dup by source_system:", dup_extra["source_system"].value_counts(dropna=False).to_dict())

print("\nCheck refund order_id pattern:")
ref = orders[orders["status"] == "REFUNDED"]
print(f"  total REFUNDED rows: {len(ref)}")
print(f"  REFUNDED order_id ending with '-R': {ref['order_id'].str.endswith('-R').sum()}")
print(f"  REFUNDED order_id NOT ending with '-R': {ref[~ref['order_id'].str.endswith('-R')]['order_id'].head(10).tolist()}")
non_ref_r = orders[(orders["status"] != "REFUNDED") & (orders["order_id"].str.endswith("-R"))]
print(f"  non-REFUNDED ending with '-R': {len(non_ref_r)}")

# Check if base order_id of REFUNDED exists in orders
ref_base_ids = ref["order_id"].str.replace(r"-R$", "", regex=True)
all_ids = set(orders["order_id"])
print(f"  REFUNDED base_ids matching an order_id: {ref_base_ids.isin(all_ids).sum()} / {len(ref)}")
print(f"  Unique REFUNDED base_ids: {ref_base_ids.nunique()}")
matched_status = orders.loc[orders["order_id"].isin(set(ref_base_ids)), "status"].value_counts().to_dict()
print(f"  Status of matched parent orders: {matched_status}")
print(f"  Parent orders with is_test=True: {orders.loc[orders['order_id'].isin(set(ref_base_ids)), 'is_test'].sum()}")

print("\nCheck referential integrity:")
print(f"  orders.customer_id not in customers: {(~orders['customer_id'].isin(set(customers['customer_id']))).sum()}")
print(f"  orders.store_id not in stores: {(~orders['store_id'].isin(set(stores['store_id']))).sum()}")
print(f"  orders.rider_id not in riders: {(~orders['rider_id'].isin(set(riders['rider_id']))).sum()}")
missing_cust = orders.loc[~orders["customer_id"].isin(set(customers["customer_id"])), "customer_id"].unique()[:10]
print(f"  sample missing customer_ids: {missing_cust.tolist()}")
missing_store = orders.loc[~orders["store_id"].isin(set(stores["store_id"])), "store_id"].unique()[:10]
print(f"  sample missing store_ids: {missing_store.tolist()}")
missing_rider = orders.loc[~orders["rider_id"].isin(set(riders["rider_id"])), "rider_id"].unique()[:10]
print(f"  sample missing rider_ids: {missing_rider.tolist()}")

print("\nis_test=True breakdown:")
t_df = orders[orders["is_test"] == True]
print(f"  count: {len(t_df)}")
print(f"  status: {t_df['status'].value_counts(dropna=False).to_dict()}")
print(f"  source_system: {t_df['source_system'].value_counts(dropna=False).to_dict()}")
print(f"  sample test customer_ids: {t_df['customer_id'].value_counts().head(5).to_dict()}")

print("\nCheck non-test orders with suspicious customer_id patterns (TEST, etc.):")
non_t = orders[orders["is_test"] == False]
for pat in ["TEST", "DEMO", "INTERNAL", "BOT", "DUMMY"]:
    m = non_t["customer_id"].str.contains(pat, case=False, na=False) | non_t["order_id"].str.contains(pat, case=False, na=False)
    if m.sum() > 0:
        print(f"  pattern {pat}: {m.sum()} rows")
print("  customer_id prefix counts:", orders["customer_id"].str[:4].value_counts().head(10).to_dict())
print("  store_id city mismatch check (after strip+title):")
merged_store = orders[["store_id", "city"]].merge(stores[["store_id", "city"]], on="store_id", suffixes=("_ord", "_store"))
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai", "mum": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram", "ggn": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
norm_ord = merged_store["city_ord"].astype(str).str.strip().str.lower().map(lambda x: city_map.get(x, x.title()))
mismatch = merged_store[norm_ord != merged_store["city_store"]]
print(f"  store city mismatches: {len(mismatch)}")
if len(mismatch) > 0:
    print(mismatch.head(10))

print("\nCheck timestamp parsing in IST:")
raw_ts = orders_str["created_at"]
is_utc = orders_str["source_system"] == "legacy_pos"
parsed_ist = pd.Series(pd.NaT, index=orders.index, dtype="datetime64[ns]")
parsed_utc = pd.to_datetime(raw_ts[is_utc], utc=True, errors="coerce")
parsed_ist.loc[is_utc] = parsed_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
parsed_ist.loc[~is_utc] = pd.to_datetime(raw_ts[~is_utc], errors="coerce")
print(f"  unparseable timestamps: {parsed_ist.isna().sum()}")
print(f"  min IST: {parsed_ist.min()} | max IST: {parsed_ist.max()}")

# Also check if any non-legacy_pos rows look like UTC/ISO
other_iso = (~is_utc) & (raw_ts.str.contains("T|Z", regex=True))
print(f"  non-legacy_pos with T/Z: {other_iso.sum()}")

# Check night_enabled=False stores having night orders (before vs after UTC->IST conversion!)
orders_chk = orders.copy()
orders_chk["ts_ist"] = parsed_ist
orders_chk["hour_ist"] = orders_chk["ts_ist"].dt.hour
orders_chk["is_night_ist"] = orders_chk["hour_ist"] < 4
orders_chk["ts_raw_hour"] = pd.to_datetime(raw_ts.str.replace("Z", "", regex=False).str.replace("T", " ", regex=False)).dt.hour
orders_chk["is_night_raw"] = orders_chk["ts_raw_hour"] < 4
orders_chk = orders_chk.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")

since_launch = orders_chk["ts_ist"] >= pd.Timestamp("2026-09-28 00:00:00")
print("\nNight orders (00:00-03:59 IST) before vs after launch (DELIVERED, non-test, deduped):")
ded = orders_chk[~orders_chk.duplicated(subset=["order_id"], keep="first") & (~orders_chk["is_test"]) & (orders_chk["status"] == "DELIVERED")]
print(pd.crosstab(ded["ts_ist"] >= pd.Timestamp("2026-09-28 00:00:00"), ded["is_night_ist"], margins=True))

print("\nNight orders by night_enabled store flag (since launch):")
print(pd.crosstab(ded.loc[ded["ts_ist"] >= pd.Timestamp("2026-09-28 00:00:00"), "night_enabled"],
                  ded.loc[ded["ts_ist"] >= pd.Timestamp("2026-09-28 00:00:00"), "is_night_ist"], margins=True))

print("\nNight orders by hour_ist (pre-launch vs post-launch):")
print(pd.crosstab(ded["hour_ist"], ded["ts_ist"] >= pd.Timestamp("2026-09-28 00:00:00")))

print("\nRows whose day/night flips when converting legacy_pos UTC -> IST:")
leg = orders_chk[orders_chk["source_system"] == "legacy_pos"]
print(f"  legacy_pos total raw rows: {len(leg)}")
print(f"  flipped from night->day: {(leg['is_night_raw'] & ~leg['is_night_ist']).sum()}")
print(f"  flipped from day->night: {(~leg['is_night_raw'] & leg['is_night_ist']).sum()}")
print(f"  pre-launch night orders from legacy_pos (IST): {((leg['ts_ist'] < '2026-09-28') & leg['is_night_ist']).sum()}")
print(f"  post-launch night orders from legacy_pos (IST): {((leg['ts_ist'] >= '2026-09-28') & leg['is_night_ist']).sum()}")

print("\nCheck raw orders with created_at >= 2026-09-28 vs UTC-converted >= 2026-09-28:")
print(f"  legacy_pos pre-launch vs post-launch (IST): "
      f"pre={(leg['ts_ist'] < '2026-09-28').sum()}, post={(leg['ts_ist'] >= '2026-09-28').sum()}")
print(f"  legacy_pos min={leg['ts_ist'].min()} max={leg['ts_ist'].max()}")
print(f"  app min={orders_chk.loc[orders_chk['source_system']=='app', 'ts_ist'].min()} "
      f"max={orders_chk.loc[orders_chk['source_system']=='app', 'ts_ist'].max()}")

print("\nDONE PROFILING.")
