"""
Generate a synthetic shipment dataset for the carrier scorecard project.

Real carrier performance data is proprietary, so this script builds a realistic
stand-in: 12 months of outbound shipments from two Chicago-area DCs to Midwest
and national customers, across 8 carriers with different cost/service profiles.
Seeded, so results are reproducible.
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
N_SHIPMENTS = 24_000
rng = np.random.default_rng(SEED)
OUT = Path(__file__).resolve().parents[1] / "data"

# carrier: (rate per mile index, base on-time prob, tender accept prob, damage rate, modes)
CARRIERS = {
    "Carrier A": dict(rate=1.00, otd=0.95, accept=0.96, damage=0.004, modes=["FTL", "LTL"]),
    "Carrier B": dict(rate=0.88, otd=0.81, accept=0.90, damage=0.011, modes=["FTL", "LTL"]),  # cheap, unreliable
    "Carrier C": dict(rate=1.12, otd=0.97, accept=0.98, damage=0.003, modes=["FTL"]),         # premium
    "Carrier D": dict(rate=0.97, otd=0.92, accept=0.85, damage=0.006, modes=["FTL"]),         # rejects tenders
    "Carrier E": dict(rate=0.94, otd=0.93, accept=0.94, damage=0.005, modes=["LTL"]),
    "Carrier F": dict(rate=1.05, otd=0.90, accept=0.95, damage=0.007, modes=["LTL"]),
    "Carrier G": dict(rate=0.91, otd=0.89, accept=0.92, damage=0.008, modes=["FTL", "LTL"]),
    "Carrier H": dict(rate=1.02, otd=0.94, accept=0.97, damage=0.004, modes=["FTL"]),
}
# volume share (B gets lots of volume because it's cheap -> the story)
SHARE = {"Carrier A": .16, "Carrier B": .20, "Carrier C": .07, "Carrier D": .12,
         "Carrier E": .13, "Carrier F": .09, "Carrier G": .12, "Carrier H": .11}

ORIGINS = ["Joliet, IL", "Elk Grove Village, IL"]
# destination: (miles from Chicago area, transit days FTL)
DESTS = {
    "Milwaukee, WI": (90, 1), "Indianapolis, IN": (185, 1), "Detroit, MI": (285, 1),
    "Columbus, OH": (355, 1), "Minneapolis, MN": (410, 2), "St. Louis, MO": (300, 1),
    "Kansas City, MO": (510, 2), "Nashville, TN": (475, 2), "Atlanta, GA": (720, 2),
    "Dallas, TX": (925, 2), "Denver, CO": (1005, 3), "Charlotte, NC": (760, 2),
    "Philadelphia, PA": (760, 2), "Phoenix, AZ": (1750, 4), "Los Angeles, CA": (2015, 4),
}
# lanes where specific carriers struggle (adds a lane-level story)
BAD_LANES = {("Carrier G", "Denver, CO"): 0.18, ("Carrier B", "Atlanta, GA"): 0.12,
             ("Carrier D", "Dallas, TX"): 0.10}

carrier_names = list(SHARE)
carriers = rng.choice(carrier_names, size=N_SHIPMENTS, p=list(SHARE.values()))
dest_names = list(DESTS)
dest_w = np.array([1 / (1 + DESTS[d][0] / 500) for d in dest_names]); dest_w /= dest_w.sum()
dests = rng.choice(dest_names, size=N_SHIPMENTS, p=dest_w)
origins = rng.choice(ORIGINS, size=N_SHIPMENTS, p=[0.6, 0.4])
ship_dates = pd.Timestamp("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, N_SHIPMENTS), unit="D")
# shift weekend ship dates to Monday
ship_dates = pd.DatetimeIndex([d + pd.Timedelta(days=(7 - d.weekday()) % 7) if d.weekday() >= 5 else d
                               for d in ship_dates])

rows = []
for i in range(N_SHIPMENTS):
    c, d, o, sd = carriers[i], dests[i], origins[i], ship_dates[i]
    p = CARRIERS[c]
    mode = rng.choice(p["modes"])
    base_miles, base_days = DESTS[d]
    miles = int(base_miles * rng.uniform(0.95, 1.08))
    transit = base_days + (1 if mode == "LTL" else 0)
    if mode == "FTL":
        weight = int(rng.uniform(18_000, 44_000))
        linehaul = miles * 2.45 * p["rate"] * rng.normal(1, 0.06) + 150
    else:
        weight = int(rng.uniform(500, 12_000))
        linehaul = (weight / 100) * (0.9 + miles / 400) * p["rate"] * rng.normal(1, 0.08) + 85
    # fuel surcharge varies by month
    fuel_pct = 0.22 + 0.04 * np.sin((sd.month - 3) / 12 * 2 * np.pi)
    fuel = linehaul * fuel_pct

    accepted = rng.random() < p["accept"]
    otd_prob = p["otd"] - BAD_LANES.get((c, d), 0)
    if sd.month in (11, 12):           # peak season squeeze
        otd_prob -= 0.04 if c != "Carrier C" else 0.01
    if base_miles > 900:
        otd_prob -= 0.03
    on_time = rng.random() < otd_prob
    if on_time:
        delay = 0
    else:
        delay = int(rng.choice([1, 1, 1, 2, 2, 3, 4]))
    promised = sd + pd.Timedelta(days=transit)
    actual = promised + pd.Timedelta(days=delay)
    # some on-time loads arrive early
    if on_time and transit > 1 and rng.random() < 0.15:
        actual -= pd.Timedelta(days=1)

    detention = 0.0
    if rng.random() < (0.05 + (0.04 if not on_time else 0)):
        detention = float(rng.choice([75, 150, 225, 300]))
    damage = rng.random() < p["damage"]
    claim = round(float(rng.uniform(250, 4000)), 2) if damage else 0.0

    rows.append(dict(
        shipment_id=f"SHP{100000 + i}", ship_date=sd.date(), carrier=c, mode=mode,
        origin=o, destination=d, miles=miles, weight_lbs=weight,
        tender_accepted=int(accepted), promised_delivery=promised.date(),
        actual_delivery=actual.date(), linehaul_cost=round(linehaul, 2),
        fuel_surcharge=round(fuel, 2), accessorial_cost=detention, damage_claim=claim,
    ))

df = pd.DataFrame(rows).sort_values("ship_date").reset_index(drop=True)
OUT.mkdir(exist_ok=True)
df.to_csv(OUT / "shipments.csv", index=False)
print(f"Wrote {len(df):,} shipments to {OUT / 'shipments.csv'}")
