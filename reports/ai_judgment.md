# AI Usage and Judgment Documentation

## 1. Overview

Generative AI was used as a development and analytical assistant throughout the Zippto Night Owl Analytics project. AI-assisted outputs were reviewed through code execution, data validation, statistical checks and dashboard testing.

## 2. AI Tools Used

| Tool | Purpose |
|---|---|
| ChatGPT | Code generation, debugging, analytical methodology, dashboard development and documentation |
| Google Gemini 2.5 Flash | Natural-language-to-SQL generation and business answer generation within the dashboard |

## 3. AI-Assisted Development

AI assisted with the following project activities:

- Data inspection, cleaning and timestamp normalization.
- Duplicate identification and refund reconciliation.
- Unit economics and contribution margin calculations.
- SQL-based business question analysis.
- Statistical testing and experiment evaluation.
- Daytime behaviour analysis and demand forecasting.
- Streamlit dashboard development.
- Natural-language analytics chatbot development.
- CFO decision memo and project documentation.

## 4. Actual AI Errors Identified and Corrected

### Error 1: Incorrect SQL Validation

**Problem:** An AI-generated SQL validation function incorrectly rejected a valid SELECT query containing the AND logical operator.

**Cause:** The function-validation logic treated certain SQLGlot logical expressions as unsupported functions.

**Detection:** A legitimate profitability query failed during chatbot backend testing.

**Correction:** The redundant function-validation block was removed. Subsequent improvements introduced explicit SQL expression validation, table restrictions and identifier protection.

**Verification:** The corrected query successfully returned the following city-level night contribution margins per order:

| City | Margin per Order |
|---|---:|
| Hyderabad | −₹52.14 |
| Gurugram | −₹50.65 |
| Mumbai | −₹9.41 |
| Bengaluru | −₹1.77 |

The final validator passed all 13 targeted SQL validation tests.

### Error 2: Incorrect Financial Interpretation

**Problem:** The AI chatbot interpreted negative night contribution margin as evidence that variable costs alone were not covered.

**Cause:** The generated explanation failed to distinguish variable operating costs from allocated fixed night-store costs.

**Detection:** The chatbot's explanation was compared against the project's unit economics definitions.

**Correction:** The SQL-generation and answer-generation prompts were updated to explicitly distinguish allocated contribution margin, variable contribution margin and net profit.

**Lesson:** Correct numerical results do not automatically guarantee correct business interpretations. Financial definitions must be checked independently.

### Error 3: Incomplete Analytical SQL Output

**Problem:** Gemini generated a ranking query that returned the lowest-performing city but omitted its numerical contribution margin.

**Correction:** The SQL-generation prompt was updated to require both the category and its calculated metric for ranking questions.

**Lesson:** Business answers should provide measurable evidence rather than unsupported conclusions.

## 5. Independent Validation

| Validation Check | Result |
|---|---|
| Raw order records | 340,249 |
| Duplicate records removed | 3,702 |
| Cleaned delivered orders | 316,981 |
| Remaining duplicate delivered order IDs | 0 |
| Remaining test orders | 0 |
| Unmatched refund records | 0 |
| Night-store operating cost reconciliation | ₹20,60,800 |
| Experiment sample ratio mismatch test | p = 0.338879 |
| SQL validation tests | 13/13 passed |

The project also used confidence intervals, significance tests, rolling forecast backtesting and dashboard verification to evaluate analytical outputs.

## 6. Analytical Judgment

The following methodological decisions were applied to avoid misleading conclusions:

- Retained refunds for financial reconciliation rather than treating them as delivered orders.
- Normalized timestamps to IST before classifying day and night orders.
- Included fixed night-store costs in profitability calculations.
- Distinguished statistical significance from business profitability.
- Avoided interpreting observational daytime behaviour as causal evidence.
- Selected the forecasting model using backtesting performance.
- Restricted chatbot SQL execution to permitted read-only operations.

## 7. Responsible AI Usage and Limitations

AI-generated outputs may contain incorrect assumptions, unsupported interpretations or invalid code.

The chatbot uses SQL validation, restricted table access, disabled external database access and protected identifier rules. However, the targeted tests do not constitute a comprehensive security audit.

The Gemini API key is stored separately from the source code and excluded from Git tracking. Public deployment requires appropriate API usage controls.

Forecasts are conditional on recent operating assumptions and should not be interpreted as guaranteed future outcomes.

## 8. Conclusion

AI accelerated development and supported analytical problem-solving, but project conclusions were based on executed code, validated data and statistical evidence rather than AI-generated claims alone.

The project demonstrates the importance of combining generative AI capabilities with verification, financial reasoning and responsible analytical judgment.