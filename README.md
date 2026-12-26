# Zippto Night Owl | Business Performance Analytics

**India AI Open — Round 2 | Data Analyst (Gen AI) — Build**  
**Author:** Y. Sai Abhinav

## 1. Business problem

Zippto introduced late-night delivery to understand whether additional demand could translate into sustainable business value. This project evaluates night delivery profitability, operational performance, customer behavior, and the effectiveness of a free-delivery experiment.

**Business recommendation:** Do not expand blanket free delivery under the current economics. Retain paid delivery as the default, improve night-store utilization, and test targeted incentives using incremental contribution per assigned customer as the primary success metric.

## 2. Interactive dashboard

[Open the Zippto Night Owl Tableau dashboard](https://public.tableau.com/app/profile/yerukonda.sai.abhinav/viz/ZipptoNightOwl-BusinessPerformanceAnalytics/Dashboard1-ExecutiveOverview)

The published workbook contains an executive overview and experiment analysis dashboard, with navigation between views. The dashboard communicates demand, city-level profitability, delivery performance, retention, and experiment trends.

## 3. Technology stack

| Tool | Purpose |
| --- | --- |
| Python | Data cleaning, validation, financial modeling, and experiment analysis |
| pandas, NumPy | Data transformation and numerical analysis |
| SciPy, statsmodels | Statistical hypothesis tests and confidence intervals |
| MySQL 8.0 | Relational storage and business-question queries |
| Tableau Public | Interactive dashboards and visual storytelling |

## 4. Dataset and methodology

The provided Zippto Night Owl v1.1 dataset contains 16 weeks of order data, customer records, store and rider dimensions, experiment assignments, and cost inputs.

| Dataset / entity | Records |
| --- | ---: |
| Raw order rows | 340,249 |
| Excess duplicate order-ID rows | 3,702 |
| Cleaned delivered orders | 316,981 |
| Cleaned refund records | 10,005 |
| Customers / experiment assignments | 42,000 |
| Stores | 28 |
| Night-enabled stores | 16 |
| Riders | 240 |

The analysis performed deduplication, test-order exclusion, city normalization, UTC-to-IST conversion, status separation, refund-to-parent-order matching, and dimension validation.

### Metric definitions

- **Night:** order creation from 00:00 to 03:59 IST; all other hours are classified as day.
- **Post-launch analysis:** 28 September–22 November 2026 (56 days).
- **Net GMV:** delivered GMV plus linked negative refund GMV.
- **AOV:** average delivered-order GMV, before refunds.
- **On-time delivery:** delivered within the promised minutes.
- **Night repeat rate:** share of night customers with at least two night orders over the observation period.
- **Refund rate:** absolute refunded GMV divided by original delivered GMV.
- **Experiment unit:** assigned customer, including customers who placed no night orders.

### Contribution model

Variable contribution per delivered order:

```text
0.22 × (GMV - discount)
+ delivery fee
- hourly rider cost
- INR 7 packaging cost
+ 0.22 × linked signed refund GMV
```

The refund margin adjustment follows the implemented analysis. Fixed night-store cost is INR 2,300 per enabled store per night, including nights without orders. The observed period therefore incurs INR 2,060,800 in night fixed costs (16 × 56 × 2,300).

## 5. Key business findings

All results below refer to the post-launch period unless otherwise indicated. Monetary values are in INR.

| Metric | Day | Night |
| --- | ---: | ---: |
| Delivered orders | 144,383 | 29,343 |
| Average order value | 575.30 | 475.08 |
| On-time delivery | 66.58% | 80.31% |
| GMV refund rate | 1.81% | 2.72% |
| Total contribution after modeled fixed cost | 13,699,481.55 | -714,893.05 |
| Contribution per order | 94.88 | -24.36 |

Night orders account for **16.89%** of post-launch delivered orders. Of 8,968 customers who placed night orders, 7,687 ordered at least twice (**85.72%**).

### Night profitability by city

| City | Night orders | Total contribution | Contribution per order |
| --- | ---: | ---: | ---: |
| Bengaluru | 10,070 | -47,252.86 | -4.69 |
| Mumbai | 8,973 | -110,717.87 | -12.34 |
| Gurugram | 5,239 | -280,221.90 | -53.49 |
| Hyderabad | 5,061 | -276,700.42 | -54.67 |

All four cities have negative modeled night contribution after fixed store costs. Bengaluru is closest to break-even per order; Hyderabad has the largest loss per order, while Gurugram has the largest aggregate city loss.

## 6. Free-delivery A/B experiment

| Metric | Control | Free delivery |
| --- | ---: | ---: |
| Assigned users | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Night orders per assigned user | 0.6501 | 0.7467 |
| Night conversion | 21.18% | 21.53% |
| Night AOV | 474.54 | 475.54 |
| Variable contribution per assigned user | 38.44 | 25.71 |
| Variable contribution per night order | 59.13 | 34.43 |

| Outcome | Effect (free delivery minus control) | p-value |
| --- | --- | ---: |
| Order frequency | +14.85% relative lift; +0.0966 orders/user | 1.661e-10 |
| Conversion | +0.35 percentage points | 0.3773 |
| Variable contribution/user | -12.73 INR (-33.13%) | 7.309e-54 |

Welch's t-tests show statistically significant changes in order frequency and contribution per assigned user. The two-proportion z-test does not establish a significant conversion improvement at the 5% level.

The weekly order-frequency lift decreased from 36.57% in week one to -0.03% in week eight. Free delivery produced lower variable contribution per assigned user in every observed week. This suggests the initial promotion benefit was not sustained.

## 7. Deliverables

| Milestone | Artifact |
| --- | --- |
| M1 | Data Quality Audit |
| M2 | Unit Economics Report |
| M3 | Business Questions and SQL Answers |
| M4 | Experiment Analysis Report |
| M5 | Interactive Tableau dashboard |
| M6 | CFO Decision Memo |
| AI judgment | AI Judgment Report |

The reports explain the evidence, assumptions, methodology, and recommended decision. AI assisted with analytical development, interpretation, debugging and documentation; the recorded query and script outputs underpin the findings.

## 8. Reproducing the analysis

The local development workspace is `D:\Zippto_Night_Owl`. Retain the raw v1.1 dataset separately from generated files and update hard-coded paths if running from another directory.

### A. Python setup

In Windows Command Prompt:

```bat
cd /d D:\Zippto_Night_Owl
py -m pip install pandas numpy scipy statsmodels
dir scripts\*.py
```

Run the existing inspection, cleaning and preprocessing scripts in their intended order before executing analysis scripts. The analysis requires the cleaned CSVs under `data\cleaned\` and the original dimension and cost inputs under `data\raw\`.

### B. MySQL setup and queries

Use the `zippto_night_owl` database, create the required tables using the project's schema setup, and load the cleaned order/refund data plus raw dimensions and hourly rider costs. Ensure CSV booleans, nulls and IST timestamp strings are handled correctly.

The business queries expect these tables: `delivered_orders`, `refunds`, `customers`, `experiment_assignment`, `stores`, `rider_hour_cost`, and `riders`.

Open the MySQL command-line client and execute:

```sql
USE zippto_night_owl;
SOURCE D:/Zippto_Night_Owl/sql/business_analysis.sql;
```

Ensure the query file contains only complete statements. The two raw-data audit questions use the raw orders data rather than the cleaned delivered table; see M3 for the SQL audit queries and their staging-table requirements.

### C. Experiment and financial analysis

After the cleaning and enrichment steps are complete, run the existing analysis scripts:

```bat
py scripts\09_experiment_balance.py
py scripts\11_experiment_significance.py
py scripts\13_refund_financial_impact.py
py scripts\15_weekly_contribution.py
```

Cross-check the resulting metrics against the M2, M3 and M4 reports. Use the appropriate prepared data extracts in the Tableau workbook and confirm the dashboard totals and navigation.

## 9. Limitations and next steps

- The analysis represents the supplied dataset and observation window, not necessarily future business performance.
- The financial model includes the stated cost inputs and the implemented refund margin adjustment; it is not a complete accounting profit-and-loss statement.
- The free-delivery comparison evaluates variable night contribution, not total business contribution after shared fixed costs or possible daytime cannibalization.
- Weekly experiment trends are descriptive; they do not constitute a formal time-interaction test.
- Retain compliant source files and check the competition's submission rules before distributing data or dashboard extracts.

**Recommended action:** preserve fee revenue, pilot more selective incentives, prioritize improvements in low-loss markets, and establish a positive-contribution threshold before scaling night delivery.
