# Zippto Night Owl: experiment readout

## 1. Is the randomisation fair?

| check | free_delivery | control | p_value |
|---|---|---|---|
| Users in group | 21,098 | 20,902 | 0.339 |
| Orders per user before launch | 3.41 | 3.41 | 0.826 |
| GMV per user before launch (₹) | 1,961.78 | 1,972.91 | 0.534 |
| Days since signup at launch | 253.6 | 256.6 | 0.009 |
| City mix | see note | see note | 0.492 |

A p-value above 0.05 means no sign of imbalance. Account age differs slightly, so section 2 repeats the main results adjusted for it. City mix, free vs control: Bengaluru 34.4% vs 34.1%, Gurugram 17.7% vs 18.2%, Hyderabad 17.7% vs 17.8%, Mumbai 30.3% vs 29.9%. Night fee charged: control ₹25 to ₹25, free_delivery ₹0 to ₹0.

## 2. What did free delivery change?

| metric | free_delivery | control | difference | 95% CI | relative | p_value |
|---|---|---|---|---|---|---|
| Conversion: % of users with a night order | 21.53 | 21.18 | +0.35 | -0.43 to +1.14 | +1.7% | 0.377 |
| Frequency: night orders per user | 0.747 | 0.650 | +0.097 | +0.067 to +0.126 | +14.9% | <0.001 |
| AOV: GMV per night order (₹) | 475.54 | 474.54 | +0.99 | -4.21 to +6.19 | +0.2% | 0.708 |
| Margin per night order, before store cost (₹) | 37.26 | 61.99 | -24.73 | -25.87 to -23.59 | -39.9% | <0.001 |
| Margin: night margin per user, before store cost (₹) | 27.82 | 40.30 | -12.48 | -14.16 to -10.80 | -31.0% | <0.001 |
| Habit check: day orders per user | 3.454 | 3.421 | +0.033 | -0.026 to +0.091 | +1.0% | 0.275 |
| Night + day margin per user, before store cost (₹) | 364.37 | 371.84 | -7.47 | -13.77 to -1.16 | -2.0% | 0.020 |

Free delivery brought about 2,038 extra night orders and gave up about ₹263,248 of night margin: ₹129 lost per extra order. The test could reliably detect a conversion change of about 1.1 percentage points or more.

## Cross-check: lift in night orders per user

Lift +14.9%, bootstrap 95% range +10.1% to +19.9%.

## Cross-check: adjusted for account age, past orders, past GMV and city

| metric | unadjusted | adjusted | adjusted 95% CI |
|---|---|---|---|
| Conversion (percentage points) | +0.35 | +0.35 | -0.43 to +1.14 |
| Night orders per user | +0.097 | +0.097 | +0.067 to +0.126 |
| Night margin per user (₹) | -12.48 | -12.48 | -14.16 to -10.80 |

## 3. Does the effect fade? Night orders per 1,000 users, by week

| week | free_delivery | control | lift | 95% CI | p_value |
|---|---|---|---|---|---|
| 1 | 108.4 | 79.4 | +36.6% | +26.6% to +46.5% | <0.001 |
| 2 | 100.3 | 78.9 | +27.2% | +17.9% to +36.5% | <0.001 |
| 3 | 95.4 | 85.1 | +12.0% | +3.8% to +20.2% | 0.002 |
| 4 | 90.4 | 79.0 | +14.4% | +5.9% to +22.9% | <0.001 |
| 5 | 88.3 | 80.1 | +10.2% | +1.9% to +18.5% | 0.011 |
| 6 | 91.7 | 81.5 | +12.5% | +4.2% to +20.8% | 0.002 |
| 7 | 88.0 | 81.9 | +7.5% | -0.7% to +15.6% | 0.062 |
| 8 | 84.2 | 84.3 | -0.0% | -7.5% to +7.4% | 0.994 |

Weeks 1-4 lift +22.4% (p <0.001); weeks 5-8 lift +7.5% (p 0.004). Is the drop real? Early vs late p <0.001; weekly trend p <0.001.

## 4. By city

| city | frequency_lift | p_value | margin_per_user_change_inr | 95% CI |
|---|---|---|---|---|
| Bengaluru | +10.7% | 0.006 | -12.9 | -15.7 to -10.0 |
| Gurugram | +21.9% | <0.001 | -10.4 | -14.4 to -6.5 |
| Hyderabad | +10.5% | 0.056 | -14.2 | -18.2 to -10.2 |
| Mumbai | +18.1% | <0.001 | -12.3 | -15.3 to -9.2 |

City splits have smaller samples, so treat them as supporting detail only.

## Method notes

- Every assigned user is counted, whether or not they ordered at night (intention to treat).
- Margin is before night store cost, because that cost is the same whichever group a user is in.
- Refunds are not subtracted from margin, matching the cost sheet formula.
- AOV compares buyers only, and free delivery can change who buys, so read it as descriptive.
- Both groups could order at night, so this tests free delivery, not night delivery itself.
