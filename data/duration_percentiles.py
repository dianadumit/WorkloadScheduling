import numpy as np

def compute_percentiles(db):
    cursor = db.connection.cursor()
    cursor.execute("""
        SELECT endtime - starttime AS duration
        FROM vm
        WHERE endtime IS NOT NULL
        ORDER BY RANDOM()
        LIMIT 100000
    """)
    rows = cursor.fetchall()
    durations = [row["duration"] for row in rows if row["duration"] is not None]
    durations = np.array(durations)

    p50 = np.percentile(durations, 50)
    p90 = np.percentile(durations, 90)

    print("\n---- PERCENTILES ----")
    print(f"P50: {p50:.4f}")
    print(f"P90: {p90:.4f}")

    return p50, p90

