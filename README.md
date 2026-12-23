# A/B Testing and Experiment Analysis

A complete workflow for designing, simulating, and analyzing an online experiment: sample-size planning, a demonstration of why peeking breaks tests, and a full analysis of a checkout-banner A/B test with confidence intervals, a bootstrap check, and a segment analysis with multiple-testing correction.

![Lift with 95% CI](results/lift_with_ci.png)

## What's inside

| File | What it does |
|---|---|
| `generate_data.py` | Creates a synthetic 60,000-user, 14-day banner experiment (conversion metric) |
| `simulations.py` | Four experiments about experiments: false positives, power, sample size, peeking |
| `analyze_experiment.py` | Full analysis: split check, lift, z-test, CI, bootstrap, segments, decision |
| `sql_metrics.py` | The same metrics in SQL (GROUP BY, CTE, CASE, window function) using SQLite |

## Run it

```bash
pip install -r requirements.txt
python generate_data.py
python simulations.py
python analyze_experiment.py
python sql_metrics.py
```

## Results

**Simulations (5,000 simulated experiments each, baseline conversion 10%)**

| Question | Result |
|---|---|
| False positive rate when there is no real effect (n=5,000/group) | 4.8% (expected about 5%) |
| Power to detect a +1 point lift at n=5,000/group | 36.7% simulated vs 37.1% from the formula |
| Users per group needed for 80% power (10% to 11%) | 14,744 (simulation confirms: 80.1% power) |
| False positive rate if you check daily for 14 days and stop at the first p < 0.05 | **22.2%** |
| False positive rate if you check once at the end | 4.6% |

**Experiment analysis (synthetic data, 29,870 control vs 30,130 treatment users)**

| Check | Result |
|---|---|
| Sample ratio mismatch p-value | 0.288 (split looks fine) |
| Conversion rate | 10.49% control vs 11.15% treatment |
| Lift | +0.66 points (+6.3% relative), p = 0.0093 |
| 95% CI (z-test) | [+0.16, +1.16] points |
| 95% CI (bootstrap) | [+0.18, +1.15] points |
| Mobile lift (significant after Bonferroni) | +1.29 points, adjusted p = 0.0002 |
| Desktop and tablet | Not significant |

**Decision the analysis supports:** ship the banner; the gain comes from mobile users.

**Important caveat:** this data is synthetic, generated with a built-in effect (mobile +1.5 points, others 0). The point is to show a correct analysis process, not to claim a real-world finding. Notice that desktop shows -0.48 points, which is pure noise, since the true effect there is zero. That is exactly why segment results need correction and confidence intervals.

## Using real data (do this before putting numbers on a resume)

Download the [Marketing A/B Testing dataset](https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing) or [Cookie Cats](https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing) from Kaggle. Then in `analyze_experiment.py` change:

- `DATA_PATH` to the new file
- `GROUP`, `METRIC`, `SEGMENT` to the right column names
- Make sure the group column contains `control` and `treatment` (rename values if needed, e.g. `psa` to `control` and `ad` to `treatment` in the marketing dataset)

Real data is messier: the split may not be exactly 50/50, effects may be small, and your conclusion might be "no clear effect." Report whatever you find.

## Key concepts (learn these, then explain them in your own words)

- **p-value:** if the banner did nothing, how surprising would a result at least this large be? It is *not* the probability that the banner works.
- **Confidence interval:** the range of lifts consistent with the data. It tells you the size of the effect, not only whether it exists.
- **Power:** the chance of detecting a real effect of a given size. Low power means real wins get missed.
- **Sample size:** must be fixed before the test starts, using the smallest effect worth detecting.
- **Peeking:** checking repeatedly and stopping at the first significant result inflates false positives (22% here, versus the intended 5%).
- **Sample ratio mismatch (SRM):** if the group sizes differ from what randomization should give, the test may be broken, so check this first.
- **Multiple comparisons:** testing many segments produces false positives by chance, so adjust (Bonferroni multiplies p-values by the number of tests).

## Interview questions you should be able to answer

1. What does a p-value of 0.009 mean, and what does it *not* mean?
2. Why did you compute the sample size before running the test?
3. Why is peeking a problem, and how would you run a test where you must look early? (Sequential testing or alpha-spending methods.)
4. Why does the overall lift look smaller than the mobile lift?
5. Desktop shows -0.48 points. Should you conclude the banner hurts desktop users? (No: the CI includes zero, and the true effect here is zero.)
6. What would you do if the control and treatment group sizes were very different?

## Limitations

- Synthetic data with a hand-designed effect.
- Single metric (conversion); real tests also track guardrail metrics such as refunds or latency.
- Fixed-horizon test only; sequential methods are not implemented.
- Bonferroni is conservative; alternatives like Holm or false-discovery-rate control are not compared.
- No test for novelty effects or time trends within the 14 days.

## Ideas to extend it

- Add a sequential test (e.g. alpha-spending) and compare it to the peeking result.
- Add CUPED variance reduction using a pre-experiment metric.
- Add uplift modeling to target the users who benefit most.
- Build a Streamlit sample-size calculator.
