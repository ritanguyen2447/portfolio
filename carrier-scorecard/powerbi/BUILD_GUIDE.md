# Power BI Build Guide: Carrier Scorecard

3 pages, about 2–3 hours. You load the raw shipments and compute everything in DAX (not the SQL output), so the dashboard also shows DAX skill. When you're done, check your numbers against the **Check your numbers** table at the bottom.

---

## Before you start
- **Power BI Desktop is Windows-only.** On a Mac you need Parallels or a Windows VM, a Windows PC, or a UIC/library lab machine.
- **"Publish to web" needs a work or school account.** A Gmail can't sign in to the Power BI Service. If you don't have one, the fallback is fine: commit the `.pbix` and screenshots to the repo (step 6).

---

## 1. Load data
1. **Get Data → Text/CSV →** `carrier-scorecard/data/shipments.csv`
2. Click **Transform Data** and check the column types:
   - `ship_date`, `promised_delivery`, `actual_delivery` → **Date**
   - `linehaul_cost`, `fuel_surcharge`, `accessorial_cost`, `damage_claim` → **Fixed decimal**
   - `miles`, `weight_lbs`, `tender_accepted` → **Whole number**
3. Rename the query `Shipments`, then **Close & Apply**.
4. Load `output/05_reallocation_whatif.csv` as a second table named `WhatIf` (it's used on page 3).
5. **View → Themes → Browse for themes →** `powerbi/scorecard-theme.json`

## 2. Calculated columns (on `Shipments`)
```DAX
Total Cost = Shipments[linehaul_cost] + Shipments[fuel_surcharge] + Shipments[accessorial_cost]

On Time = IF ( Shipments[actual_delivery] <= Shipments[promised_delivery], 1, 0 )

Days Late = MAX ( 0, INT ( Shipments[actual_delivery] - Shipments[promised_delivery] ) )

Has Claim = IF ( Shipments[damage_claim] > 0, 1, 0 )

Unit Cost =
IF (
    Shipments[mode] = "FTL",
    DIVIDE ( Shipments[Total Cost], Shipments[miles] ),            -- $/mile
    DIVIDE ( Shipments[Total Cost], Shipments[weight_lbs] / 100 )  -- $/cwt
)

Lane Benchmark =
CALCULATE (
    AVERAGE ( Shipments[Unit Cost] ),
    ALLEXCEPT ( Shipments, Shipments[origin], Shipments[destination], Shipments[mode] )
)

Cost Ratio = DIVIDE ( Shipments[Unit Cost], Shipments[Lane Benchmark] )

Ship Month = DATE ( YEAR ( Shipments[ship_date] ), MONTH ( Shipments[ship_date] ), 1 )
```
Format `Ship Month` as `mmm yyyy`.

## 3. Measures
Create an empty table (**Enter Data**, call it `_Measures`) and put all measures in it so they're easy to find.

```DAX
Shipments = COUNTROWS ( Shipments )
Total Spend = SUM ( Shipments[Total Cost] )
OTD % = AVERAGE ( Shipments[On Time] )
Tender Accept % = AVERAGE ( Shipments[tender_accepted] )
Claim Rate % = AVERAGE ( Shipments[Has Claim] )
Cost Index = AVERAGE ( Shipments[Cost Ratio] )
Late Shipments = [Shipments] - SUM ( Shipments[On Time] )
Avg Days Late (Late Loads) = CALCULATE ( AVERAGE ( Shipments[Days Late] ), Shipments[On Time] = 0 )

-- share of volume vs. share of problems: the key visual on page 2
Share of Volume = DIVIDE ( [Shipments], CALCULATE ( [Shipments], ALL ( Shipments[carrier] ) ) )
Share of Late = DIVIDE ( [Late Shipments], CALCULATE ( [Late Shipments], ALL ( Shipments[carrier] ) ) )

Network OTD % = CALCULATE ( [OTD %], ALL ( Shipments[carrier] ) )

-- only show lane OTD when there's enough volume to trust it
OTD % (min 30) = IF ( [Shipments] >= 30, [OTD %] )
```

**Scorecard measures.** Each metric is scaled 0–100 against the best and worst carrier, the same way as `sql/02_scorecard.sql`. Because only the carrier filter is removed, the score still responds to the month and mode slicers.
```DAX
OTD Score =
VAR mn = MINX ( ALL ( Shipments[carrier] ), [OTD %] )
VAR mx = MAXX ( ALL ( Shipments[carrier] ), [OTD %] )
RETURN DIVIDE ( [OTD %] - mn, mx - mn ) * 100

Accept Score =
VAR mn = MINX ( ALL ( Shipments[carrier] ), [Tender Accept %] )
VAR mx = MAXX ( ALL ( Shipments[carrier] ), [Tender Accept %] )
RETURN DIVIDE ( [Tender Accept %] - mn, mx - mn ) * 100

Cost Score =   -- reversed: cheaper is better
VAR mn = MINX ( ALL ( Shipments[carrier] ), [Cost Index] )
VAR mx = MAXX ( ALL ( Shipments[carrier] ), [Cost Index] )
RETURN DIVIDE ( mx - [Cost Index], mx - mn ) * 100

Claim Score =  -- reversed: fewer claims is better
VAR mn = MINX ( ALL ( Shipments[carrier] ), [Claim Rate %] )
VAR mx = MAXX ( ALL ( Shipments[carrier] ), [Claim Rate %] )
RETURN DIVIDE ( mx - [Claim Rate %], mx - mn ) * 100

Composite Score =
0.40 * [OTD Score] + 0.25 * [Cost Score] + 0.20 * [Accept Score] + 0.15 * [Claim Score]

Tier =
SWITCH ( TRUE (),
    [Composite Score] >= 70, "Strategic",
    [Composite Score] >= 45, "Core",
    "Probation"
)
```
Formatting: set `OTD %`, `Tender Accept %`, `Claim Rate %`, `Share of Volume` and `Share of Late` to **Percentage**. Use 1 decimal place, except `Claim Rate %`, which needs 2. Set `Cost Index` to 3 decimals and `Composite Score` to 1.

---

## 4. Pages

### Page 1: Executive Overview
```
┌────────────────────────────────────────────────────────────────────┐
│ Carrier Performance Scorecard: 2025       [Month] [Mode] [Origin]  │  ← slicers
├──────────┬──────────┬──────────┬──────────┬──────────┐             │
│ Spend    │Shipments │  OTD %   │ Tender % │ Claim %  │             │  ← 5 cards
├──────────┴──────────┴─────┬────┴──────────┴──────────┴─────────────┤
│ Cost vs. Service (scatter)│  Scorecard (table)                     │
│ X: Cost Index             │  Carrier | OTD % | Tender % | Claim %  │
│ Y: OTD %                  │  | Cost Index | Composite Score | Tier │
│ Size: Shipments           │  sorted by score, descending           │
│ Legend/Values: carrier    │                                        │
└───────────────────────────┴────────────────────────────────────────┘
```
- **Scatter:** add average lines (Analytics pane): X constant line at 1.0, Y average line. Carrier B should sit alone in the bottom-left: cheap but unreliable.
- **Table:** conditional formatting → background color on `Composite Score` (red to green), and on `OTD %`.
- **Title text box:** state the finding, not the topic: *"Cheapest carrier (B) runs 80% on-time, 10 pts below network."*

### Page 2: Where the problems come from
```
┌────────────────────────────────────────────────────────────────────┐
│ Carrier B: 20% of volume, 38% of late shipments    [Month] [Mode]  │
├────────────────────────────────┬───────────────────────────────────┤
│ Share of Volume vs. Share of   │  OTD % by month (line)            │
│ Late (clustered bar)           │  X: Ship Month   Y: OTD %         │
│ Axis: carrier                  │  Legend: carrier                  │
│ Values: Share of Volume,       │  + Network OTD % as a dashed line │
│         Share of Late          │                                   │
├────────────────────────────────┴───────────────────────────────────┤
│ Carrier detail (table): Shipments | Late Shipments |               │
│ Avg Days Late (Late Loads) | Tender Accept % | Claim Rate %        │
└────────────────────────────────────────────────────────────────────┘
```
- The clustered bar is the strongest visual in the report. Color Share of Late red and Share of Volume grey.
- **Line chart:** 8 lines is too many. Either add a carrier slicer, or grey out every carrier except A and B (Format → Lines → set colors per series).

### Page 3: Lane exceptions & what-if
```
┌────────────────────────────────────────────────────────────────────┐
│ Moving 3,878 shipments avoids ~617 late loads             [Mode]   │
├────────────────────────────────────────────────────────────────────┤
│ Lane heatmap (matrix)                                              │
│ Rows: destination   Columns: carrier   Values: OTD % (min 30)      │
│ Conditional formatting: background color scale, red to green      │
├──────────────────────────────┬─────────────────────────────────────┤
│ Cards: late_shipments_avoided│ What-if table (WhatIf)              │
│ (sum), cost_change (sum)     │ destination | mode | from_carrier | │
│ Split by mode: LTL vs FTL    │ to_carrier | shipments_moved |      │
│                              │ late_shipments_avoided | cost_change│
└──────────────────────────────┴─────────────────────────────────────┘
```
- The heatmap shows Carrier B's red column and Carrier G's red Denver cell at a glance.
- Add a text box with the recommendation: *"LTL moves are almost free (~$49 per late load avoided); FTL moves cost ~$943 each, so move only where a late delivery costs more."*

---

## 5. Check your numbers (full year, no filters)

| Check | Expected |
|---|---|
| Shipments | 24,000 |
| Total Spend | ~$25.8M |
| OTD % (network) | 89.2% |
| Tender Accept % | 92.9% |
| Claim Rate % | 0.66% |
| Cost Index (network) | 1.000 |
| Carrier B: OTD % / Score / Tier | 79.6% / 33.0 / Probation |
| Carrier A: OTD % / Score / Tier | 94.6% / 78.6 / Strategic |
| Carrier B: Share of Volume / Share of Late | 20.0% / 37.9% |

If Carrier B's score is off, the usual cause is a slicer still filtering, or `Cost Score` / `Claim Score` not reversed.

## 6. Ship it
1. Save as `powerbi/carrier-scorecard.pbix`.
2. Export a screenshot of each page to `images/powerbi-page1.png`, `powerbi-page2.png` and `powerbi-page3.png`.
3. If you have a work or school account, publish → **File → Embed report → Publish to web** and copy the link.
4. Tell Claude. It will add the screenshots, the link and a "Power BI" line to both READMEs and push.
