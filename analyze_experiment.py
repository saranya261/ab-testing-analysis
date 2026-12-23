"""
analyze_experiment.py
---------------------
Analyses a finished A/B test the way a data scientist would:

  Step 1  Sanity check the split (Sample Ratio Mismatch).
  Step 2  Compute the metric and the lift.
  Step 3  Test it (two-proportion z-test) and give a 95% confidence interval.
  Step 4  Double-check the interval with a bootstrap.
  Step 5  Look at segments (device) - carefully, with a multiple-testing correction.
  Step 6  Write a decision.

Run:  python analyze_experiment.py
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import chisquare
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep

DATA_PATH = "data/experiment.csv"
GROUP, METRIC, SEGMENT = "group", "converted", "device"
ALPHA = 0.05
rng = np.random.default_rng(0)


def compare(control, treatment):
    """Return lift, p-value and 95% CI for treatment vs control (binary metric)."""
    c_n, t_n = len(control), len(treatment)
    c_x, t_x = control.sum(), treatment.sum()
    z, p = proportions_ztest([t_x, c_x], [t_n, c_n])
    low, high = confint_proportions_2indep(t_x, t_n, c_x, c_n, compare="diff", method="wald")
    return {"control_rate": c_x / c_n, "treat_rate": t_x / t_n,
            "lift": t_x / t_n - c_x / c_n, "p": p, "ci_low": low, "ci_high": high,
            "n_control": c_n, "n_treat": t_n}


def bootstrap_ci(control, treatment, reps=5000):
    """Resample both groups many times; the middle 95% of lifts is the interval."""
    c, t = control.values, treatment.values
    lifts = [rng.choice(t, len(t)).mean() - rng.choice(c, len(c)).mean() for _ in range(reps)]
    return np.percentile(lifts, [2.5, 97.5])


def main():
    os.makedirs("results", exist_ok=True)
    df = pd.read_csv(DATA_PATH)
    control = df[df[GROUP] == "control"][METRIC]
    treat = df[df[GROUP] == "treatment"][METRIC]

    # ---- Step 1: Sample Ratio Mismatch ----
    counts = [len(control), len(treat)]
    chi, p_srm = chisquare(counts, f_exp=[sum(counts) / 2] * 2)
    print(f"STEP 1  Group sizes: control={counts[0]:,}, treatment={counts[1]:,}  (SRM p-value={p_srm:.3f})")
    print("        ->", "OK, split looks fine." if p_srm > 0.001 else "WARNING: split is broken, do not trust results!")

    # ---- Steps 2-3: lift, p-value, CI ----
    r = compare(control, treat)
    print(f"\nSTEP 2  Control rate {r['control_rate']:.4f} | Treatment rate {r['treat_rate']:.4f}")
    print(f"        Absolute lift = {r['lift']*100:+.2f} points  "
          f"(relative {r['lift']/r['control_rate']*100:+.1f}%)")
    print(f"STEP 3  p-value = {r['p']:.4f} | 95% CI for lift = [{r['ci_low']*100:+.2f}, {r['ci_high']*100:+.2f}] points")

    # ---- Step 4: bootstrap check ----
    bl, bh = bootstrap_ci(control, treat)
    print(f"STEP 4  Bootstrap 95% CI = [{bl*100:+.2f}, {bh*100:+.2f}] points (should agree with Step 3)")

    # ---- Step 5: segments with Bonferroni correction ----
    segs = sorted(df[SEGMENT].unique())
    rows = []
    for s in segs:
        sub = df[df[SEGMENT] == s]
        res = compare(sub[sub[GROUP] == "control"][METRIC], sub[sub[GROUP] == "treatment"][METRIC])
        res["segment"] = s
        rows.append(res)
    seg = pd.DataFrame(rows)
    seg["p_adjusted"] = np.minimum(seg["p"] * len(segs), 1.0)       # Bonferroni: multiply by number of tests
    seg["significant_after_correction"] = seg["p_adjusted"] < ALPHA
    print("\nSTEP 5  By device (Bonferroni-corrected for", len(segs), "tests):")
    print(seg[["segment", "n_control", "n_treat", "control_rate", "treat_rate", "lift",
               "p", "p_adjusted", "significant_after_correction"]].round(4).to_string(index=False))
    seg.to_csv("results/segment_results.csv", index=False)

    # ---- Step 6: decision ----
    print("\nSTEP 6  Decision:")
    if r["p"] < ALPHA and r["ci_low"] > 0:
        winners = seg[seg.significant_after_correction & (seg.lift > 0)].segment.tolist()
        print(f"        Overall lift is statistically significant. Lower end of CI is {r['ci_low']*100:+.2f} points,")
        print(f"        so the banner very likely helps. Gains concentrate in: {winners or 'no single segment'}.")
        print("        Recommend: ship, and consider targeting where the effect is clear.")
    else:
        print("        Evidence is not strong enough. Run longer or accept no effect.")

    # ---- plot: lift with CI, overall + by device ----
    labels = ["Overall"] + segs
    lifts = [r["lift"]] + seg["lift"].tolist()
    lows = [r["ci_low"]] + seg["ci_low"].tolist()
    highs = [r["ci_high"]] + seg["ci_high"].tolist()
    y = np.arange(len(labels))[::-1]
    plt.figure(figsize=(7.5, 4))
    plt.errorbar(np.array(lifts) * 100, y,
                 xerr=[(np.array(lifts) - np.array(lows)) * 100, (np.array(highs) - np.array(lifts)) * 100],
                 fmt="o", color="navy", capsize=5)
    plt.axvline(0, color="crimson", ls="--", label="No effect")
    plt.yticks(y, labels); plt.xlabel("Lift in conversion rate (percentage points) with 95% CI")
    plt.title("A/B test result: new banner vs old banner")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig("results/lift_with_ci.png", dpi=150); plt.close()


if __name__ == "__main__":
    main()
