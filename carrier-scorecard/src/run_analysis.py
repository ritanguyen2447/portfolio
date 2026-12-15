"""
Run the SQL analysis with DuckDB, save result tables to output/ and charts to images/.

Usage:  python src/generate_data.py   # once, builds data/shipments.csv
        python src/run_analysis.py
"""
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SQL, OUT, IMG = ROOT / "sql", ROOT / "output", ROOT / "images"
OUT.mkdir(exist_ok=True); IMG.mkdir(exist_ok=True)

con = duckdb.connect()
con.execute(f"CREATE VIEW shipments AS SELECT * FROM read_csv_auto('{ROOT / 'data' / 'shipments.csv'}')")
con.execute((SQL / "00_base_view.sql").read_text())

results = {}
for f in sorted(SQL.glob("0[1-9]_*.sql")):
    df = con.execute(f.read_text()).df()
    df.to_csv(OUT / f"{f.stem}.csv", index=False)
    results[f.stem] = df
    print(f"\n=== {f.stem} ({len(df)} rows) ===")
    print(df.head(12).to_string(index=False))

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
GREY, RED, BLUE = "#9aa0a6", "#c0392b", "#1f5fa8"

# 1. Cost vs service quadrant
k = results["01_carrier_kpis"]
fig, ax = plt.subplots(figsize=(8, 5.5))
ax.scatter(k.cost_index, k.otd_pct, s=k.shipments / 12, color=BLUE, alpha=0.6, edgecolor="white")
for _, r in k.iterrows():
    ax.annotate(r.carrier, (r.cost_index, r.otd_pct), xytext=(7, 4), textcoords="offset points")
ax.axvline(1.0, color=GREY, ls="--", lw=1); ax.axhline(k.otd_pct.mean(), color=GREY, ls="--", lw=1)
ax.set_xlabel("Cost index (1.00 = lane average; lower is cheaper)")
ax.set_ylabel("On-time delivery %")
ax.set_title("Cost vs. service by carrier (bubble size = shipment volume)", loc="left")
fig.tight_layout(); fig.savefig(IMG / "cost_vs_service.png", dpi=150); plt.close(fig)

# 2. Scorecard bar
s = results["02_scorecard"].sort_values("composite_score")
colors = {"Strategic": BLUE, "Core": GREY, "Probation": RED}
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(s.carrier, s.composite_score, color=[colors[t] for t in s.tier])
for y, (v, t) in enumerate(zip(s.composite_score, s.tier)):
    ax.text(v + 1, y, f"{v:.0f}  {t}", va="center")
ax.set_xlim(0, 115); ax.set_xlabel("Composite score (0-100)")
ax.set_title("Carrier scorecard: OTD 40% / cost 25% / tender 20% / claims 15%", loc="left")
fig.tight_layout(); fig.savefig(IMG / "scorecard.png", dpi=150); plt.close(fig)

# 3. Monthly OTD trend
m = results["04_monthly_trend"]
fig, ax = plt.subplots(figsize=(9, 4.8))
worst = s.carrier.iloc[0]; best = s.carrier.iloc[-1]
for c, g in m.groupby("carrier"):
    color, lw, z = (RED, 2.5, 3) if c == worst else (BLUE, 2.5, 3) if c == best else (GREY, 1, 1)
    ax.plot(g.month, g.otd_pct, color=color, lw=lw, zorder=z, alpha=1 if lw > 1 else 0.6)
    if lw > 1:
        ax.text(g.month.iloc[-1], g.otd_pct.iloc[-1], f"  {c}", color=color, va="center")
ax.set_ylabel("On-time delivery %"); ax.set_title(f"Monthly on-time %: {worst} trails {best} by ~15 pts every month", loc="left")
fig.tight_layout(); fig.savefig(IMG / "monthly_otd.png", dpi=150); plt.close(fig)

print("\nSaved tables to output/ and charts to images/")
