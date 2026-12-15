# Rita Nguyen: Analytics & Supply Chain Portfolio

Business analytics projects on logistics, carrier performance and delivery operations.
Each one starts with a business question and ends with a recommendation.

## Projects

### [Vetting Illinois Trucking Carriers](https://github.com/ritanguyen2447/fmcsa-carrier-vetting)
**Question:** If a Chicago freight broker vetted every active Illinois carrier, how many would fail a basic screen, and why?
- **36%** of 50,645 active carriers fail. Missing or stale MCS-150 filings are the #1 red flag, ahead of safety ratings (96% of carriers have never been rated).
- One-truck carriers fail about 5x more often than 100+ truck fleets.
- **Data:** real FMCSA registration data, pulled via the U.S. DOT API
- **Tools:** MySQL (load, clean, view pipeline, window functions), Tableau Public · [Dashboard](https://public.tableau.com/views/IllinoisCarrierVettingDashboard/FMCSAVettingDashboard)

### [Late Deliveries in Brazilian E-Commerce](https://github.com/ritanguyen2447/olist-delivery-analysis)
**Question:** Where and when do orders arrive late, and how much does it cost in customer reviews?
- Late orders average **2.3 stars vs. 4.3** for on-time orders.
- The Feb–Mar 2018 spike came from delivery times slowing while promised dates didn't adjust. When the cushion between promised and actual days fell below about 10 days, late % jumped.
- **Data:** 96K real orders (Olist public dataset)
- **Tools:** Excel (XLOOKUP, SUMIFS, pivot tables), Tableau Public · [Dashboard](https://public.tableau.com/views/OlistLateDeliveriesDashboard/OlistDeliveryDashboard)

### [Carrier Performance Scorecard](carrier-scorecard/)
**Question:** The cheapest carrier gets the most freight. Is it actually saving money once service is factored in?
- The cheapest carrier has 20% of volume but causes **38% of late shipments**.
- Moving its problem LTL lanes is almost cost-neutral: about $49 per late load avoided.
- **Data:** synthetic. Real carrier data is proprietary, so the 24K shipments are generated with a documented, seeded script.
- **Tools:** SQL (DuckDB: CTEs, window functions), Python (pandas, matplotlib)

## About me
B.S. Information & Decision Sciences (Supply Chain & Operations Management, Business Analytics), UIC. Former Carrier Performance Analyst Intern at CJ Logistics America.
Chicago-based, open to relocation.

**Skills:** SQL (MySQL, DuckDB) · Excel · Tableau · Power BI · Python · Oracle ERP · VBA
