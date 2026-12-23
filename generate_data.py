"""
generate_data.py
----------------
Creates a fake marketing A/B experiment, similar in shape to the public
"Marketing A/B Testing" dataset on Kaggle.

THE STORY:
  A payments app tests a new checkout banner.
    control   = old banner
    treatment = new banner
  Metric: did the user convert (complete a purchase)? 1 = yes, 0 = no.

HIDDEN TRUTH (the analysis has to discover this):
  * Overall the new banner lifts conversion a little (mobile users benefit,
    desktop users see no change).
  * Users are split about 50/50 at random.

Run:  python generate_data.py   ->  data/experiment.csv
"""
import os
import numpy as np
import pandas as pd

SEED = 7
N_USERS = 60_000
BASE_RATE = {"mobile": 0.100, "desktop": 0.120, "tablet": 0.090}   # control conversion rates
LIFT = {"mobile": 0.015, "desktop": 0.000, "tablet": 0.000}        # true absolute lift from new banner


def main():
    rng = np.random.default_rng(SEED)
    device = rng.choice(["mobile", "desktop", "tablet"], N_USERS, p=[0.60, 0.30, 0.10])
    group = rng.choice(["control", "treatment"], N_USERS)          # random 50/50 assignment
    day = rng.integers(1, 15, N_USERS)                             # 14-day experiment

    p = np.array([BASE_RATE[d] + (LIFT[d] if g == "treatment" else 0.0)
                  for d, g in zip(device, group)])
    converted = rng.binomial(1, p)

    df = pd.DataFrame({"user_id": np.arange(1, N_USERS + 1), "group": group,
                       "device": device, "day": day, "converted": converted})
    os.makedirs("data", exist_ok=True)
    df.to_csv("data/experiment.csv", index=False)
    print(f"Saved {len(df):,} rows to data/experiment.csv")
    print(df.groupby("group")["converted"].agg(["count", "mean"]).round(4))


if __name__ == "__main__":
    main()
