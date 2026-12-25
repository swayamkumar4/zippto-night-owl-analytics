# Zippto Night Owl – Profitability & Growth Analytics

An end-to-end data analytics and Generative AI project evaluating the profitability, customer behaviour, operational performance and growth potential of Zippto's midnight grocery delivery service.

**India AI Open – Round 2 | Data Analyst (Gen AI) | Build Track**

![Python](https://img.shields.io/badge/Python-Analytics-blue)
![DuckDB](https://img.shields.io/badge/DuckDB-SQL-yellow)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![Gemini](https://img.shields.io/badge/Gemini-Generative_AI-purple)

## Live Demo and Reports

- [Live Streamlit Dashboard](https://zippto-night-owl-analytics-vqurevnwanz7xmmwrxypgn.streamlit.app/)
- [Final Analytical Report](reports/zippto_night_owl_final_report.pdf)
- [CFO Decision Memo](reports/cfo_decision_memo.pdf)
- [12 Business Questions and SQL Queries](reports/business_answers.md)

## 1. Project Overview

Zippto launched Night Owl, a midnight grocery delivery service operating between 12:00 AM and 4:00 AM IST, on 28 September 2026.

The service operates across four cities:

- Bengaluru
- Mumbai
- Gurugram
- Hyderabad

The objective is to determine whether Night Owl can achieve sustainable profitability while maintaining customer engagement and operational reliability.

The project also evaluates a randomized free-delivery experiment to understand whether promotional incentives generate profitable incremental demand.

## 2. Executive Summary

| Metric | Result |
|---|---:|
| Raw order records | 340,249 |
| Cleaned delivered orders | 316,981 |
| Night orders since launch | 29,343 |
| Night share of orders | 16.89% |
| Night net GMV | ₹1.36 crore |
| Night contribution margin | −₹6.32 lakh |
| Night contribution margin per order | −₹21.52 |
| Day contribution margin per order | ₹97.17 |
| Night repeat customer rate | 85.72% |
| Night on-time delivery rate | 80.31% |
| Free-delivery order frequency lift | 14.85% |
| Forecasted four-week contribution loss | ₹3.33 lakh |

**Business recommendation:** Continue Night Owl as a controlled, city-specific pilot, optimize operating costs and reconsider blanket free-delivery incentives before expanding.

## 3. Project Deliverables

### Mandatory Deliverables

| ID | Deliverable | Implementation |
|---|---|---|
| M1 | Data Quality Audit | Cleaning, deduplication, timezone normalization and validation |
| M2 | Unit Economics | City-level and day/night profitability analysis |
| M3 | Business Questions | SQL-based answers to all 12 business questions |
| M4 | Experiment Analysis | Randomization checks, statistical tests and confidence intervals |
| M5 | Interactive Dashboard | Streamlit dashboard with filters, charts and drilldowns |
| M6 | CFO Decision Memo | One-page business recommendation PDF |
| M7 | AI Judgment | AI usage, identified errors, corrections and validation |

### Bonus Deliverables

| ID | Deliverable | Implementation |
|---|---|---|
| B1 | Daytime Behaviour | Pre-launch and post-launch customer behaviour analysis |
| B2 | Demand Forecasting | Four-week forecast and profitability simulator |
| B3 | Ask Your Data | Gemini-powered natural-language analytics chatbot |

## 4. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| SQL Analytics | DuckDB |
| Statistical Analysis | SciPy, Statsmodels |
| Data Storage | CSV, JSON, Apache Parquet |
| Dashboard | Streamlit |
| Visualization | Plotly |
| Generative AI | Google Gemini 2.5 Flash |
| SQL Validation | SQLGlot |
| Version Control | Git, GitHub |
| Development Environment | VS Code |

## 5. Dataset

The project uses the supplied Zippto Night Owl dataset covering 16 weeks from 3 August to 22 November 2026.

| Source File | Description |
|---|---|
| orders.csv | Order transactions, delivery information and refunds |
| customers.csv | Customer information |
| stores.csv | Store information and night-service availability |
| riders.csv | Rider information |
| experiment_assignment.csv | Randomized experiment assignments |
| cost_rider_by_hour.csv | Hourly rider operating costs |
| cost_sheet.json | Business cost and revenue assumptions |
| questions.md | Required business questions |
| README.md | Dataset documentation |

The first eight weeks represent the pre-launch period, while weeks 9–16 represent the post-launch period.

## 6. Project Architecture

```text
Raw Dataset
     |
     v
Data Inspection
     |
     v
Data Cleaning and Validation
     |
     v
Processed Parquet Data
     |
     v
Unit Economics Calculation
     |
     +---- Business Questions
     +---- Experiment Analysis
     +---- Daytime Behaviour
     +---- Demand Forecasting
     |
     v
Streamlit Analytics Dashboard
     |
     +---- Interactive Visualizations
     +---- Profitability Simulator
     +---- Gemini Analytics Chatbot
     |
     v
Business Reports and CFO Recommendations
```

## 7. Repository Structure

```text
zippto-night-owl-analytics/
|
|-- .streamlit/
|   `-- config.toml
|
|-- data/
|   |-- raw/
|   `-- processed/
|
|-- notebooks/
|-- reports/
|-- screenshots/
|-- sql/
|
|-- src/
|   |-- data_inspection.py
|   |-- data_cleaning.py
|   |-- data_validation.py
|   |-- unit_economics.py
|   |-- business_questions.py
|   |-- experiment_analysis.py
|   |-- daytime_analysis.py
|   |-- forecasting.py
|   |-- forecast_dashboard.py
|   |-- data_chatbot.py
|   `-- chatbot_dashboard.py
|
|-- app.py
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## 8. Data Quality and Cleaning

The data preparation pipeline addresses:

- Exact and order-level duplicate records.
- Mixed UTC and IST timestamps.
- Inconsistent city names.
- Test transactions.
- Cancelled orders.
- Refund reconciliation.
- Missing promotional codes.
- Delivery performance calculations.
- Experiment assignment integration.

### Data Quality Results

| Validation Metric | Result |
|---|---:|
| Raw records | 340,249 |
| Exact duplicates removed | 1,133 |
| Additional duplicate records removed | 2,569 |
| Total duplicates removed | 3,702 |
| Raw UTC timestamps | 102,224 |
| Test records removed after deduplication | 900 |
| Refund records retained for reconciliation | 10,005 |
| Cancelled records excluded | 8,661 |
| Final delivered orders | 316,981 |
| Remaining duplicate delivered order IDs | 0 |
| Unmatched refunds | 0 |

## 9. Unit Economics

The supplied business cost model was used to calculate profitability.

```text
Net Revenue =
    22% × (GMV − Discount) + Delivery Fee

Contribution Margin =
    Net Revenue
    − Rider Cost
    − Packaging Cost
    − Allocated Night Store Cost

Contribution Margin per Order =
    Total Contribution Margin / Delivered Orders
```

Packaging cost is ₹7 per order.

Night-store operating cost is ₹2,300 per enabled store per night.

The analysis accounts for all 896 eligible store-nights across the eight-week launch period, representing ₹20,60,800 in fixed night-store costs.

### City-Level Night Profitability

| City | Night Orders | Contribution Margin per Order |
|---|---:|---:|
| Bengaluru | 10,070 | −₹1.77 |
| Mumbai | 8,973 | −₹9.41 |
| Gurugram | 5,239 | −₹50.65 |
| Hyderabad | 5,061 | −₹52.14 |

Bengaluru is closest to break-even, while Hyderabad has the lowest contribution margin per order.

## 10. Business Questions

All 12 required business questions are addressed through reproducible analytical queries.

Key findings include:

| Business Question | Result |
|---|---|
| Total cleaned delivered orders | 316,981 |
| Highest net GMV city since launch | Bengaluru |
| Night share of delivered orders | 16.89% |
| Day average order value | ₹575.30 |
| Night average order value | ₹475.08 |
| Day on-time delivery | 66.58% |
| Night on-time delivery | 80.31% |
| Day contribution margin per order | ₹97.17 |
| Night contribution margin per order | −₹21.52 |
| Lowest night margin city | Hyderabad |
| Night repeat customer rate | 85.72% |
| Day refunded GMV percentage | 1.81% |
| Night refunded GMV percentage | 2.72% |
| Duplicate records removed | 3,702 |
| Raw UTC records | 102,224 |
| Free-delivery frequency lift | 14.85% |

## 11. Free-Delivery Experiment

The randomized experiment includes 42,000 assigned customers.

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned users | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Night conversion rate | 21.18% | 21.53% |
| Night orders per assigned user | 0.6501 | 0.7467 |
| Average order value | ₹474.54 | ₹475.54 |
| Allocated night margin per assigned user | −₹5.41 | −₹24.58 |

### Statistical Findings

- Sample ratio mismatch test: p = 0.338879.
- Order frequency increased by 14.85% (p < 0.001).
- Conversion and average order value differences were not statistically significant.
- Allocated contribution margin decreased by ₹19.17 per assigned user.
- The 95% confidence interval for the allocated margin difference was −₹20.50 to −₹17.84.
- Variable contribution margin also declined under free delivery.
- Weekly frequency uplift declined from 36.57% to approximately zero during the launch period.

The experiment indicates that higher order frequency does not necessarily translate into profitable growth.

## 12. Interactive Dashboard

The dashboard contains eight analytical sections.

### Overview

Business KPIs, order trends, revenue and operational performance.

![Overview](screenshots/overview.png)

### Unit Economics

Revenue, operating costs and contribution margin analysis.

![Unit Economics](screenshots/unit_economics.png)

### City Analysis

City-level profitability and operational comparisons.

![City Analysis](screenshots/city_analysis.png)

### Experiment Analysis

Randomization checks, treatment comparisons, statistical significance and weekly uplift.

![Experiment Analysis](screenshots/experiment.png)

### Daytime Behaviour

Pre-launch and post-launch customer behaviour and potential cannibalization analysis.

![Daytime Behaviour](screenshots/daytime_behaviour.png)

### Demand Forecast

Four-week demand projections, model evaluation and interactive profitability simulation.

![Demand Forecast](screenshots/demand_forecast.png)

### Data Explorer

Interactive exploration and CSV export of aggregated business metrics.

![Data Explorer](screenshots/data_explorer.png)

### Ask Your Data

Natural-language business questions over aggregated data, powered by Gemini and DuckDB.

![Ask Your Data](screenshots/ask_your_data.png)

![Chatbot Response](screenshots/chatbot_response.png)

## 13. Daytime Behaviour Analysis

The analysis examines whether Night Owl demand is associated with changes in daytime ordering.

- Overall daytime orders increased by approximately 0.79% after launch.
- Night adopters recorded a 0.43% decline in daytime orders.
- Night adopters recorded a 94.30% increase in total orders.
- The randomized free-delivery experiment did not show a statistically significant difference in daytime order changes.

Observational comparisons are not interpreted as causal evidence of the Night Owl launch.

## 14. Four-Week Demand Forecast

Three forecasting approaches were evaluated using rolling backtesting:

| Model | MAE | MAPE |
|---|---:|---:|
| Naive Forecast | 55.00 | 1.53% |
| Three-Week Moving Average | 57.25 | 1.62% |
| Linear Trend | 118.14 | 3.29% |

The naive forecasting model was selected based on its lower backtesting error.

### Forecast Results

| Metric | Forecast |
|---|---:|
| Weekly night orders | 3,538 |
| Four-week night orders | 14,152 |
| Four-week gross GMV | ₹67.35 lakh |
| Four-week contribution margin | −₹3.33 lakh |
| Weekly break-even orders | 5,225 |
| Required demand increase | 47.68% |

The dashboard includes a what-if simulator for demand changes and active night-store counts.

Forecasts are conditional on recent operating economics and unchanged baseline assumptions.

## 15. Generative AI – Ask Your Data

The chatbot converts natural-language business questions into validated DuckDB SQL queries over aggregated business data.

```text
User Question
     |
     v
Gemini SQL Generation
     |
     v
SQLGlot Validation
     |
     v
DuckDB Read-Only Analytical Query
     |
     v
Query Results
     |
     v
Gemini Business Explanation
```

### Example Questions

- Which city has the worst night contribution margin?
- How many delivered orders are there across all 16 weeks?
- Compare day and night average order values.
- What is the total night contribution margin?
- Compare free-delivery and control group profitability.

### Security Controls

- SELECT-only query validation.
- Restricted table access.
- Disabled external database access.
- Multiple-statement rejection.
- Protected identifier restrictions.
- Query result limits.
- API key excluded from Git tracking.

The SQL validator passed all 13 targeted security tests.

These controls reduce risk but do not constitute a comprehensive security audit. Public usage requires additional API quota and resource controls.

## 16. Installation and Setup

### Prerequisites

- Python
- Git
- Supplied Zippto dataset
- Gemini API key for the optional chatbot feature

### Clone the Repository

```bash
git clone https://github.com/swayamkumar4/zippto-night-owl-analytics.git
cd zippto-night-owl-analytics
```

### Create a Virtual Environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Prepare the Dataset

Extract the supplied dataset into:

```text
data/raw/
```

Ensure that the CSV and JSON files are directly inside this directory.

### Run the Analytics Pipeline

Execute the following scripts from the project root:

```bash
python src/data_inspection.py
python src/data_cleaning.py
python src/data_validation.py
python src/unit_economics.py
python src/business_questions.py
python src/experiment_analysis.py
python src/daytime_analysis.py
python src/forecasting.py
```

These scripts generate the processed datasets and analytical reports required by the dashboard.

### Configure Gemini API

Create the following local file:

```text
.streamlit/secrets.toml
```

Add your Gemini API key:

```toml
GEMINI_API_KEY = "YOUR_API_KEY"
```

Never commit the actual API key to GitHub.

### Launch the Dashboard

```bash
streamlit run app.py
```

Open the local dashboard at:

```text
http://localhost:8501
```

## 17. Business Reports

- [CFO Decision Memo – PDF](reports/cfo_decision_memo.pdf)
- [CFO Decision Memo – Markdown](reports/cfo_decision_memo.md)
- [AI Usage and Judgment Documentation](reports/ai_judgment.md)
- [Data Quality Audit](reports/data_quality_audit.csv)

## 18. AI Usage and Judgment

ChatGPT was used to assist with development, debugging, analytical methodology and documentation.

Google Gemini was integrated into the dashboard for natural-language SQL generation and business explanations.

Actual AI-generated errors were identified and corrected, including:

- Incorrect rejection of valid SQL logical expressions.
- Incorrect interpretation of allocated fixed operating costs.
- Ranking queries that omitted numerical evidence.

All major analytical conclusions were checked against executed code and validation results.

Detailed examples are available in the AI Judgment Documentation.

## 19. Limitations

- The dataset covers a limited 16-week observation period.
- Forecast evaluation uses a limited post-launch history.
- Forecasts assume stable recent operating economics.
- Observational customer behaviour does not establish causality.
- The chatbot uses aggregated business data rather than individual transactions.
- Unique customer counts, repeat purchases and assigned-user conversion are unavailable through the chatbot.
- Aggregated groups containing fewer than 10 orders are excluded.
- Contribution margin does not represent company-wide net profit.
- AI-generated explanations require verification.

## 20. Final Business Recommendation

Night Owl demonstrates meaningful demand and repeat engagement but remains unprofitable under the current operating model.

The recommended strategy is to:

1. Continue a controlled city-specific pilot.
2. Prioritize Bengaluru and Mumbai for profitability improvements.
3. Review night-store coverage in Hyderabad and Gurugram.
4. Replace blanket free delivery with targeted promotional experiments.
5. Monitor contribution margin, repeat engagement and delivery reliability before expansion.

## 21. Author

**Swayam Kumar**

B.Tech – Computer Science and Engineering

India AI Open – Round 2  
Data Analyst (Gen AI) – Build Track

---

*Developed using Python, DuckDB, Streamlit and Generative AI, with emphasis on reproducible analytics, business decision-making and responsible AI usage.*