# Model notes — Week 13

Rebuild: `python -m src.fetch_city` then `python -m src.predict`. Every number below is printed by `src/predict.py` (split 75/25, `random_state=42`).

## Data and target

- Source: `data/case.db` (City of Dallas OpenData police incidents, June 2014–present), one row per incident: 1,118 murders after dropping 15 with no coordinates. Handout Option B.
- Why not the WaPo file (Option A): in the Dallas rows, victim age, sex and race are `Unknown` for all 1,567 cases, so it has no victim attributes to learn from.
- Target rule: **unsolved = `status` is `Open` or `Suspended`**. Clear by Arrest, Clear by Exceptional Arrest and Closed/Cleared count as solved, matching the FBI "cleared" definition used in week 9. Base rate unsolved: 0.485.
- Features: service year, month, premise type, police division, latitude, longitude. `status` itself is excluded (it is the answer).

## Test scores (the only scores we quote)

| Model | Test accuracy |
|---|---|
| Logistic regression | 0.521 |
| Decision tree (depth 4) | 0.543 |
| MLP (32, 16) | 0.550 |
| Baseline: always predict the majority | 0.514 |

With about 280 test cases, one standard error on a test accuracy is roughly 0.03, so all three models sit within about one standard error of the baseline. The MLP scored 0.968 on the training cases and 0.550 on the test cases: it memorised the training set.

## Three interpretation sentences

1. **Place type** is associated with a lower probability of a case remaining unsolved when the murder happened at commercial property, a park, a condominium/townhome or a parking lot (logistic coefficients −0.24 to −0.27) in the 2014–2026 Dallas city feed (test accuracy 0.521 vs baseline 0.514); this may reflect witnesses and cameras at those places rather than anything about investigative effort, and the effect is small.
2. **Division** is associated with a higher probability of a case remaining unsolved in the Southeast (+0.396) and South Central (+0.366) divisions; this is consistent with WaPo's low-arrest zones in southeast Dallas, but differs from our week 10 map check on the 2007–2017 WaPo file, where clearance looked flat across the city, and it may reflect case mix (who is killed, by whom, where) rather than division performance.
3. **Overall, these attributes barely predict whether a case goes unsolved** (best test accuracy 0.550 vs baseline 0.514); the national literature says weapon and victim–offender relationship dominate, and neither field is in our data, so our model cannot find what it was not given. The tree leaned on latitude, service year and the month of May, but with test accuracy this close to the baseline those splits are more likely noise than signal.

## Cross-examination (fill in after class)

The two strongest attacks received in cross-examination were: ____ and ____.

Our responses: ____.
