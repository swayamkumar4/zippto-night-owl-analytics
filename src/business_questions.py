from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "reports"
SQL = ROOT / "sql"

# 1. Connect to DuckDB
con = duckdb.connect(database=":memory:")

# 2. Register datasets
con.read_parquet(
    str(PROCESSED / "orders_with_economics.parquet")
).create_view("orders")

con.read_parquet(
    str(PROCESSED / "store_nights.parquet")
).create_view("store_nights")

con.read_csv(
    str(RAW / "orders.csv"),
    dtype={"created_at": "VARCHAR"}
).create_view("raw_orders")

con.read_csv(
    str(RAW / "experiment_assignment.csv")
).create_view("experiment")

# 3. Read SQL file
sql_text = (
    SQL / "business_questions.sql"
).read_text(encoding="utf-8")

queries = [
    query.strip()
    for query in sql_text.split(";")
    if query.strip()
]

assert len(queries) == 12

# 4. Business question descriptions
questions = [
    "Total cleaned delivered orders",
    "Net GMV by city since launch, ranked",
    "Night order share since launch",
    "Average order value by hour band",
    "On-time delivery percentage",
    "Contribution margin per order",
    "City with worst night margin per order",
    "Night customer repeat rate",
    "Refund rate by hour band",
    "Duplicate rows removed",
    "Raw UTC timestamp rows",
    "Experiment orders per user and lift"
]

answers = []

# 5. Execute each SQL query
for i, query in enumerate(queries):

    result = con.execute(query).fetchdf()

    print("\n" + "=" * 65)
    print(f"Q{i + 1}: {questions[i]}")
    print("=" * 65)

    print(result.to_string(index=False))

    # Store question, answer and SQL
    answers.append({
        "question_number": i + 1,
        "question": questions[i],
        "answer": result.to_string(index=False),
        "sql_query": query + ";"
    })

    # Save individual result
    result.to_csv(
        REPORTS / f"q{i + 1:02d}_result.csv",
        index=False
    )

# 6. Save combined answer table
answer_table = pd.DataFrame(answers)

answer_table.to_csv(
    REPORTS / "business_answers.csv",
    index=False
)

# 7. Generate Markdown answer report
with open(
    REPORTS / "business_answers.md",
    "w",
    encoding="utf-8"
) as file:

    file.write("# Zippto: 12 Business Questions\n\n")

    for answer in answers:

        file.write(
            f"## Q{answer['question_number']}: "
            f"{answer['question']}\n\n"
        )

        file.write("### Answer\n\n")
        file.write("```text\n")
        file.write(answer["answer"])
        file.write("\n```\n\n")

        file.write("### SQL Query\n\n")
        file.write("```sql\n")
        file.write(answer["sql_query"])
        file.write("\n```\n\n")

# 8. Close connection
con.close()

print("\nAll 12 business questions answered successfully!")