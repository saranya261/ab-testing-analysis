"""
sql_metrics.py
--------------
Loads the experiment into SQLite and computes the same metrics with SQL.
Shows GROUP BY, a CASE expression, a JOIN-style CTE, and a window function.

Run:  python sql_metrics.py
"""
import sqlite3
import pandas as pd

df = pd.read_csv("data/experiment.csv")
con = sqlite3.connect(":memory:")
df.to_sql("experiment", con, index=False)

queries = {
    "1) Conversion rate by group": """
        SELECT "group",
               COUNT(*)                         AS users,
               SUM(converted)                   AS conversions,
               ROUND(AVG(converted) * 100, 2)   AS conv_rate_pct
        FROM experiment
        GROUP BY "group";
    """,
    "2) Lift by device (CTE pivoting the two groups side by side)": """
        WITH rates AS (
            SELECT device,
                   AVG(CASE WHEN "group" = 'control'   THEN converted END) AS control_rate,
                   AVG(CASE WHEN "group" = 'treatment' THEN converted END) AS treat_rate
            FROM experiment
            GROUP BY device
        )
        SELECT device,
               ROUND(control_rate * 100, 2)                 AS control_pct,
               ROUND(treat_rate * 100, 2)                   AS treat_pct,
               ROUND((treat_rate - control_rate) * 100, 2)  AS lift_points
        FROM rates
        ORDER BY lift_points DESC;
    """,
    "3) Cumulative conversions per group over the 14 days (window function)": """
        WITH daily AS (
            SELECT day, "group", SUM(converted) AS conversions
            FROM experiment
            GROUP BY day, "group"
        )
        SELECT day, "group", conversions,
               SUM(conversions) OVER (PARTITION BY "group" ORDER BY day) AS cumulative_conversions
        FROM daily
        WHERE day IN (1, 7, 14)
        ORDER BY "group", day;
    """,
}

for title, sql in queries.items():
    print(title)
    print(pd.read_sql_query(sql, con).to_string(index=False), "\n")
