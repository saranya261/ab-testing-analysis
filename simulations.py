"""
simulations.py
--------------
Four experiments on experiments. They teach (and prove) the core ideas:

  1. FALSE POSITIVE RATE : if the new banner does NOTHING, how often does a test
                           still say "significant"?  Should be about 5%.
  2. POWER               : if the banner truly adds +1 point, how often do we catch it?
  3. SAMPLE SIZE         : how many users per group do we need for 80% power?
  4. PEEKING             : what happens if we check the p-value every day and stop
                           the moment it dips below 0.05?

Run:  python simulations.py     -> prints numbers, saves graphs in results/
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import norm
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

rng = np.random.default_rng(123)
ALPHA = 0.05
Z_CRIT = norm.ppf(1 - ALPHA / 2)        # 1.96 for a two-sided 5% test


def z_stat(conv_a, n_a, conv_b, n_b):
    """Two-proportion z-statistic (pooled), vectorised so we can run thousands of tests at once."""
    p_a, p_b = conv_a / n_a, conv_b / n_b
    p_pool = (conv_a + conv_b) / (n_a + n_b)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    se = np.where(se == 0, np.inf, se)
    return (p_b - p_a) / se


def rejection_rate(p_control, p_treat, n_per_group, sims=5000):
    """Run `sims` fake experiments; return the share that came out 'significant'."""
    a = rng.binomial(n_per_group, p_control, sims)
    b = rng.binomial(n_per_group, p_treat, sims)
    z = z_stat(a, n_per_group, b, n_per_group)
    return float(np.mean(np.abs(z) > Z_CRIT))


def peeking_false_positive_rate(p, n_per_day, days, sims=5000):
    """No true effect. Check the test after EVERY day; call it a win if p<0.05 at any check."""
    a = rng.binomial(n_per_day, p, (sims, days)).cumsum(axis=1)
    b = rng.binomial(n_per_day, p, (sims, days)).cumsum(axis=1)
    n = n_per_day * np.arange(1, days + 1)
    z = z_stat(a, n, b, n)
    ever_significant = (np.abs(z) > Z_CRIT).any(axis=1)
    return float(ever_significant.mean()), float((np.abs(z[:, -1]) > Z_CRIT).mean())


def main():
    os.makedirs("results", exist_ok=True)
    base, lift, n = 0.10, 0.01, 5000

    # 1) false positives (no real effect)
    fpr = rejection_rate(base, base, n)
    print(f"1) False positive rate with NO real effect (n={n}/group): {fpr:.3f}  (expected ~0.05)")

    # 2) power (real +1 point lift)
    sim_power = rejection_rate(base, base + lift, n)
    es = proportion_effectsize(base + lift, base)
    theory_power = NormalIndPower().power(effect_size=es, nobs1=n, alpha=ALPHA, ratio=1.0)
    print(f"2) Power to detect +1 point at n={n}/group: simulated {sim_power:.3f}, formula {theory_power:.3f}")

    # 3) sample size needed for 80% power across different lifts
    lifts = np.arange(0.005, 0.0305, 0.0025)
    needed = []
    for L in lifts:
        eff = proportion_effectsize(base + L, base)
        needed.append(NormalIndPower().solve_power(effect_size=eff, alpha=ALPHA, power=0.8, ratio=1.0))
    n_1pt = NormalIndPower().solve_power(effect_size=proportion_effectsize(base + 0.01, base),
                                         alpha=ALPHA, power=0.8, ratio=1.0)
    print(f"3) Users needed per group for 80% power, 10% -> 11%: {n_1pt:,.0f}")
    plt.figure(figsize=(7, 4.5))
    plt.plot(lifts * 100, needed, "o-", color="navy")
    plt.xlabel("Lift you want to detect (percentage points, baseline 10%)")
    plt.ylabel("Users needed per group (80% power)")
    plt.title("Smaller effects need far more users")
    plt.grid(alpha=0.3); plt.tight_layout(); plt.savefig("results/sample_size_curve.png", dpi=150); plt.close()

    # verify the sample-size formula by simulation: at that n, power should be ~0.80
    check = rejection_rate(base, base + lift, int(round(n_1pt)))
    print(f"   Sanity check: simulated power at n={int(round(n_1pt)):,}/group = {check:.3f} (should be ~0.80)")

    # 4) peeking
    days, per_day = 14, 500
    peek_rate, final_rate = peeking_false_positive_rate(base, per_day, days)
    print(f"4) Peeking: false positive rate if you stop at first p<0.05 in a 14-day test: {peek_rate:.3f}")
    print(f"   Only checking once at the end: {final_rate:.3f}")

    # graph: false-positive rate vs. number of daily peeks
    rates = []
    for k in range(1, days + 1):
        r, _ = peeking_false_positive_rate(base, per_day, k)
        rates.append(r)
    plt.figure(figsize=(7, 4.5))
    plt.plot(range(1, days + 1), np.array(rates) * 100, "o-", color="crimson", label="Stop at first p < 0.05")
    plt.axhline(5, color="gray", ls="--", label="Intended 5% false-positive rate")
    plt.xlabel("Number of daily checks (peeks)"); plt.ylabel("False positive rate (%)")
    plt.title("Peeking at results inflates false positives (no real effect)")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig("results/peeking_false_positives.png", dpi=150); plt.close()


if __name__ == "__main__":
    main()
