"""Step 4: free delivery vs control. Randomisation, effects, novelty.

Run after steps 1-3:  python 04_experiment.py
Needs: pip install duckdb pandas numpy scipy
Writes experiment_readout.md

The unit of analysis is the USER, because users (not orders) were randomised.
"""
import duckdb
import numpy as np
import pandas as pd
from scipy import stats

con = duckdb.connect("zippto.duckdb", read_only=True)
out = ["# Zippto Night Owl: experiment readout", ""]


def section(title, df=None, note=None):
    print(f"\n{title}")
    out.extend([f"## {title}", ""])
    if df is not None:
        t = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
        t += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
        print("\n".join(t))
        out.extend(t + [""])
    if note:
        print(note)
        out.extend([note, ""])


def p_text(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


# One row per assigned user, including users who never ordered at night.
u = con.execute("""
SELECT e.customer_id, e.experiment_group AS grp, c.city, CAST(c.signup_date AS DATE) AS signup_date,
       coalesce(pre.n, 0) AS pre_orders, coalesce(pre.g, 0) AS pre_gmv,
       coalesce(m.night_n, 0) AS night_orders, coalesce(m.night_gmv, 0) AS night_gmv,
       coalesce(m.night_m, 0) AS night_margin, coalesce(m.day_n, 0) AS day_orders,
       coalesce(m.all_m, 0) AS total_margin
FROM experiment_assignment e
JOIN customers c USING (customer_id)
LEFT JOIN (SELECT customer_id, count(*) n, sum(gmv) g FROM orders WHERE NOT since_launch GROUP BY 1) pre USING (customer_id)
LEFT JOIN (SELECT customer_id,
                  count(*) FILTER (is_night) night_n, sum(gmv) FILTER (is_night) night_gmv,
                  sum(margin_before_store) FILTER (is_night) night_m,
                  count(*) FILTER (NOT is_night) day_n, sum(margin_before_store) all_m
           FROM order_margin GROUP BY 1) m USING (customer_id)
ORDER BY e.customer_id
""").df()
u["converted"] = (u.night_orders > 0).astype(float)
F, C = u[u.grp == "free_delivery"], u[u.grp == "control"]

# ---------- 1. Randomisation ----------
srm = stats.chisquare([len(F), len(C)]).pvalue
city_p = stats.chi2_contingency(pd.crosstab(u.grp, u.city))[1]
rows = [["Users in group", f"{len(F):,}", f"{len(C):,}", p_text(srm)]]
for col, name in [("pre_orders", "Orders per user before launch"), ("pre_gmv", "GMV per user before launch (₹)")]:
    rows.append([name, f"{F[col].mean():,.2f}", f"{C[col].mean():,.2f}",
                 p_text(stats.ttest_ind(F[col], C[col], equal_var=False).pvalue)])
days = lambda d: (pd.Timestamp("2026-09-28") - pd.to_datetime(d.signup_date)).dt.days
rows.append(["Days since signup at launch", f"{days(F).mean():.1f}", f"{days(C).mean():.1f}",
             p_text(stats.ttest_ind(days(F), days(C), equal_var=False).pvalue)])
rows.append(["City mix", "see note", "see note", p_text(city_p)])
fees = con.execute("""SELECT experiment_group, min(delivery_fee), max(delivery_fee)
                      FROM order_margin WHERE is_night GROUP BY 1 ORDER BY 1""").fetchall()
city = pd.crosstab(u.city, u.grp, normalize="columns").mul(100).round(1)
section("1. Is the randomisation fair?",
        pd.DataFrame(rows, columns=["check", "free_delivery", "control", "p_value"]),
        "A p-value above 0.05 means no sign of imbalance. Account age differs slightly, so section 2 repeats the main results adjusted for it. City mix, free vs control: "
        + ", ".join(f"{i} {r.free_delivery}% vs {r.control}%" for i, r in city.iterrows())
        + ". Night fee charged: " + ", ".join(f"{g} ₹{a:g} to ₹{b:g}" for g, a, b in fees) + ".")


# ---------- 2. Effects ----------
def diff_mean(a, b):
    """Difference in means with Welch standard error."""
    return a.mean(), b.mean(), np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def ratio(num, den):
    """Per-order metric (e.g. AOV) with a user-level standard error (delta method).
    Orders from one user are related, so they can't be treated as independent."""
    r = num.sum() / den.sum()
    return r, (num - r * den).std(ddof=1) / (np.sqrt(len(num)) * den.mean())


def effect_row(name, f, c, se, scale=1, d=2):
    diff, z = f - c, (f - c) / se
    return [name, f"{f*scale:,.{d}f}", f"{c*scale:,.{d}f}", f"{diff*scale:+,.{d}f}",
            f"{(diff-1.96*se)*scale:+,.{d}f} to {(diff+1.96*se)*scale:+,.{d}f}",
            f"{100*diff/c:+.1f}%", p_text(2 * stats.norm.sf(abs(z)))]


eff = [effect_row("Conversion: % of users with a night order", *diff_mean(F.converted, C.converted), 100),
       effect_row("Frequency: night orders per user", *diff_mean(F.night_orders, C.night_orders), 1, 3)]
for name, num in [("AOV: GMV per night order (₹)", "night_gmv"),
                  ("Margin per night order, before store cost (₹)", "night_margin")]:
    (rf, sf), (rc, sc) = ratio(F[num], F.night_orders), ratio(C[num], C.night_orders)
    eff.append(effect_row(name, rf, rc, np.hypot(sf, sc)))
eff.append(effect_row("Margin: night margin per user, before store cost (₹)", *diff_mean(F.night_margin, C.night_margin)))
eff.append(effect_row("Habit check: day orders per user", *diff_mean(F.day_orders, C.day_orders), 1, 3))
eff.append(effect_row("Night + day margin per user, before store cost (₹)", *diff_mean(F.total_margin, C.total_margin)))
extra = (F.night_orders.mean() - C.night_orders.mean()) * len(F)
lost = (C.night_margin.mean() - F.night_margin.mean()) * len(F)
mde = 2.8 * diff_mean(F.converted, C.converted)[2] * 100
section("2. What did free delivery change?",
        pd.DataFrame(eff, columns=["metric", "free_delivery", "control", "difference", "95% CI", "relative", "p_value"]),
        f"Free delivery brought about {extra:,.0f} extra night orders and gave up about ₹{lost:,.0f} of night margin: "
        f"₹{lost/extra:,.0f} lost per extra order. The test could reliably detect a conversion change of about "
        f"{mde:.1f} percentage points or more.")

# Second method for the main result: resample users and recompute the lift.
rng = np.random.default_rng(42)
fv, cv = F.night_orders.to_numpy(), C.night_orders.to_numpy()
boot = [100 * (rng.choice(fv, len(fv)).mean() / rng.choice(cv, len(cv)).mean() - 1) for _ in range(2000)]
section("Cross-check: lift in night orders per user", None,
        f"Lift {100*(fv.mean()/cv.mean()-1):+.1f}%, bootstrap 95% range {np.percentile(boot,2.5):+.1f}% to {np.percentile(boot,97.5):+.1f}%.")

# Do small differences between the groups explain the result? Control for them and compare.
age = days(u).to_numpy(float)
X = np.column_stack([np.ones(len(u)), (u.grp == "free_delivery"), age, age**2, u.pre_orders, u.pre_gmv / 1000,
                     pd.get_dummies(u.city, drop_first=True)]).astype(float)
inv = np.linalg.inv(X.T @ X)
rows = []
for col, name, d in [("converted", "Conversion (percentage points)", 2), ("night_orders", "Night orders per user", 3),
                     ("night_margin", "Night margin per user (₹)", 2)]:
    y = u[col].to_numpy(float) * (100 if col == "converted" else 1)
    beta = inv @ X.T @ y
    e = y - X @ beta
    se = np.sqrt((inv @ (X.T * e**2) @ X @ inv)[1, 1])      # robust standard error
    raw = y[u.grp == "free_delivery"].mean() - y[u.grp == "control"].mean()
    rows.append([name, f"{raw:+.{d}f}", f"{beta[1]:+.{d}f}", f"{beta[1]-1.96*se:+.{d}f} to {beta[1]+1.96*se:+.{d}f}"])
section("Cross-check: adjusted for account age, past orders, past GMV and city",
        pd.DataFrame(rows, columns=["metric", "unadjusted", "adjusted", "adjusted 95% CI"]))

# ---------- 3. Novelty ----------
wk = con.execute("""
SELECT customer_id, date_diff('day', DATE '2026-09-28', order_date) // 7 + 1 AS week, count(*) AS n
FROM order_margin WHERE is_night GROUP BY 1, 2""").df()
W = wk.pivot(index="customer_id", columns="week", values="n").reindex(u.customer_id).fillna(0)
isF = (u.grp == "free_delivery").to_numpy()
rows = []
for w in W.columns:
    a, b = W[w][isF], W[w][~isF]
    f, c, se = diff_mean(a, b)
    lift_se = f / c * np.sqrt(a.var() / len(a) / f**2 + b.var() / len(b) / c**2)   # delta method
    lift = f / c - 1
    rows.append([w, f"{1000*f:.1f}", f"{1000*c:.1f}", f"{100*lift:+.1f}%",
                 f"{100*(lift-1.96*lift_se):+.1f}% to {100*(lift+1.96*lift_se):+.1f}%",
                 p_text(2 * stats.norm.sf(abs((f - c) / se)))])
early, late = W[[1, 2, 3, 4]].sum(axis=1), W[[5, 6, 7, 8]].sum(axis=1)
f1, c1, s1 = diff_mean(early[isF], early[~isF])
f2, c2, s2 = diff_mean(late[isF], late[~isF])
chg = late - early
fd, cd, sd = diff_mean(chg[isF], chg[~isF])
slope = (W * (np.arange(1, 9) - 4.5)).sum(axis=1) / 42      # each user's own weekly trend
sf, sc, ss = diff_mean(slope[isF], slope[~isF])
section("3. Does the effect fade? Night orders per 1,000 users, by week",
        pd.DataFrame(rows, columns=["week", "free_delivery", "control", "lift", "95% CI", "p_value"]),
        f"Weeks 1-4 lift {100*(f1/c1-1):+.1f}% (p {p_text(2*stats.norm.sf(abs((f1-c1)/s1)))}); "
        f"weeks 5-8 lift {100*(f2/c2-1):+.1f}% (p {p_text(2*stats.norm.sf(abs((f2-c2)/s2)))}). "
        f"Is the drop real? Early vs late p {p_text(2*stats.norm.sf(abs((fd-cd)/sd)))}; "
        f"weekly trend p {p_text(2*stats.norm.sf(abs((sf-sc)/ss)))}.")

# ---------- 4. By city ----------
rows = []
for ct in sorted(u.city.unique()):
    a, b = F[F.city == ct], C[C.city == ct]
    f, c, se = diff_mean(a.night_orders, b.night_orders)
    fm, cm, sm = diff_mean(a.night_margin, b.night_margin)
    rows.append([ct, f"{100*(f/c-1):+.1f}%", p_text(2 * stats.norm.sf(abs((f - c) / se))),
                 f"{fm-cm:+.1f}", f"{fm-cm-1.96*sm:+.1f} to {fm-cm+1.96*sm:+.1f}"])
section("4. By city",
        pd.DataFrame(rows, columns=["city", "frequency_lift", "p_value", "margin_per_user_change_inr", "95% CI"]),
        "City splits have smaller samples, so treat them as supporting detail only.")

out += ["## Method notes", "",
        "- Every assigned user is counted, whether or not they ordered at night (intention to treat).",
        "- Margin is before night store cost, because that cost is the same whichever group a user is in.",
        "- Refunds are not subtracted from margin, matching the cost sheet formula.",
        "- AOV compares buyers only, and free delivery can change who buys, so read it as descriptive.",
        "- Both groups could order at night, so this tests free delivery, not night delivery itself.", ""]
open("experiment_readout.md", "w", encoding="utf-8").write("\n".join(out))

assert len(u) == 42000 and u.night_orders.sum() == 29343, "totals do not match step 2"
print("\nChecks passed. Saved experiment_readout.md")
