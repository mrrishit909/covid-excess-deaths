"""Steps 2-4: audit the data, estimate each country's excess deaths in 2020, 2021 and 2022, and set them against the official COVID-19 death counts.

    ./venv/bin/python analyze.py
        -> results/audit.csv  coverage.csv  excluded.csv  countries.csv  pooled.csv  pscores.csv  top_excess.csv  summary.csv

All-cause deaths come from the World Mortality Dataset, weekly or monthly. A country-year is complete if it has all 12 months, or weeks 1 to 52 (or 53) with none missing.
A country is eligible in a year if that year is complete, it can be matched to a Johns Hopkins country, and it has at least four complete baseline years among 2015 to 2019, including 2019.
Expected deaths: a straight line through the death rates (deaths per day, so the 53-week years 2015 and 2020 do not count an extra week) of the complete baseline years, extended to the year and
multiplied by that year's days. Its 95% prediction interval is the usual one for a line through n points (t with n-2 degrees of freedom). The alternative baseline is the plain mean rate of the
same years. Excess is observed minus expected. Official deaths are the change in JHU's cumulative count between 31 December of the previous year and 31 December of the year, summed over provinces.
pooled.csv gives the totals for every eligible country in each year, and for the "common panel" of countries eligible in all three years.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
R = HERE / "results"
BASE = [2015, 2016, 2017, 2018, 2019]
YEARS = [2020, 2021, 2022]


def main():
    R.mkdir(exist_ok=True)
    w = pd.read_csv(HERE / "data" / "world_mortality.csv"); year0 = int((w["year"] == 0).sum()); w = w[w["year"] > 0]
    lk = pd.read_csv(HERE / "data" / "jhu_lookup.csv"); lk = lk[lk["Province_State"].isna()].dropna(subset=["iso3"])
    name, pop = dict(zip(lk["iso3"], lk["Country_Region"])), dict(zip(lk["iso3"], lk["Population"])); name["KOS"] = "Kosovo"
    dj = pd.read_csv(HERE / "data" / "jhu_deaths_global.csv"); dates = list(dj.columns[4:]); dc = dj.groupby("Country/Region")[dates].sum(); dc.columns = pd.to_datetime(dc.columns, format="%m/%d/%y")

    # Step 2: audit and eligibility
    rows = []
    for (iso, y), g in w.groupby(["iso3c", "year"]):
        unit = g["time_unit"].iloc[0]; t = sorted(g["time"])
        ok = (len(g) == 12 and t == list(range(1, 13))) if unit == "monthly" else (len(t) in (52, 53) and t == list(range(1, len(t) + 1)))
        days = (366 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 365) if unit == "monthly" else 7 * len(t)
        rows.append({"iso3c": iso, "country": g["country_name"].iloc[0], "year": y, "unit": unit, "complete": ok, "days": days, "deaths": g["deaths"].sum()})
    cy = pd.DataFrame(rows); comp = cy.pivot(index="iso3c", columns="year", values="complete").fillna(False); info = cy.drop_duplicates("iso3c").set_index("iso3c")[["country", "unit"]]
    base_years = {i: [y for y in BASE if y in comp.columns and comp.loc[i, y]] for i in comp.index}
    matched = {i: (i in name and name[i] in dc.index) for i in comp.index}
    def eligible(i, y):
        return matched[i] and len(base_years[i]) >= 4 and 2019 in base_years[i] and y in comp.columns and bool(comp.loc[i, y])
    cov = pd.DataFrame([{"iso3c": i, "country": info.loc[i, "country"], "unit": info.loc[i, "unit"], "baseline_years": len(base_years[i]), "matched_to_jhu": matched[i], **{f"eligible_{y}": eligible(i, y) for y in YEARS}} for i in comp.index]); cov.to_csv(R / "coverage.csv", index=False)
    never = cov[~cov[[f"eligible_{y}" for y in YEARS]].any(axis=1)]
    def why(r):
        if not r["matched_to_jhu"]:
            return "not a country in the JHU table (reported inside another country)"
        return "fewer than four complete baseline years including 2019" if not (r["baseline_years"] >= 4 and 2019 in base_years[r["iso3c"]]) else "no complete year among 2020 to 2022"
    never.assign(reason=never.apply(why, axis=1))[["iso3c", "country", "reason"]].to_csv(R / "excluded.csv", index=False)
    common = [i for i in comp.index if all(eligible(i, y) for y in YEARS)]
    units = info["unit"]
    audit = [("rows in the World Mortality file", len(w) + year0), ("rows with year 0 (Fiji, dropped)", year0), ("countries and territories", w["iso3c"].nunique()), ("with weekly data", int((units == "weekly").sum())), ("with monthly data", int((units == "monthly").sum())),
             ("with all five baseline years complete", int(sum(len(v) == 5 for v in base_years.values()))), ("with four complete baseline years including 2019", int(sum(len(v) == 4 and 2019 in v for v in base_years.values()))),
             ("not matched to a JHU country", int(sum(not v for v in matched.values()))), ("eligible in 2020", int(cov["eligible_2020"].sum())), ("eligible in 2021", int(cov["eligible_2021"].sum())), ("eligible in 2022", int(cov["eligible_2022"].sum())),
             ("eligible in all three years (the common panel)", len(common)), ("never eligible", len(never)), ("JHU country or region names", dc.shape[0])]
    pd.DataFrame(audit, columns=["check", "value"]).to_csv(R / "audit.csv", index=False)

    # Step 3: expected deaths and excess, country by country and year by year
    def cum(country, d):
        return float(dc.loc[country, pd.Timestamp(d)])
    out = []
    for i in comp.index:
        for y in YEARS:
            if not eligible(i, y):
                continue
            s = cy[cy["iso3c"] == i].set_index("year"); bx = np.array(base_years[i], float); rate = (s.loc[base_years[i], "deaths"] / s.loc[base_years[i], "days"]).to_numpy(); n = len(bx); xm = bx.mean()
            k, b = np.polyfit(bx - xm, rate, 1); sd = np.sqrt(((rate - (b + k * (bx - xm))) ** 2).sum() / (n - 2)); sxx = ((bx - xm) ** 2).sum(); dd = s.loc[y, "days"]
            pr = b + k * (y - xm); half = stats.t.ppf(0.975, n - 2) * sd * np.sqrt(1 + 1 / n + (y - xm) ** 2 / sxx) * dd
            rep = cum(name[i], f"{y}-12-31") - (cum(name[i], f"{y - 1}-12-31") if y > 2020 else 0.0); obs = s.loc[y, "deaths"]; et, em = pr * dd, rate.mean() * dd
            out.append({"iso3c": i, "country": info.loc[i, "country"], "year": y, "unit": info.loc[i, "unit"], "baseline_years": n, "days": dd, "observed": obs, "expected_trend": et, "interval_half_width": half, "expected_mean": em, "excess_trend": obs - et,
                        "excess_mean": obs - em, "reported": rep, "population": pop.get(i, np.nan), "p_score": (obs - et) / et, "ratio": (obs - et) / rep if rep > 0 else np.nan, "common_panel": i in common})
    c = pd.DataFrame(out); c.to_csv(R / "countries.csv", index=False)
    def pool(t, label):
        g = t.groupby("year").agg(countries=("iso3c", "size"), observed=("observed", "sum"), expected_trend=("expected_trend", "sum"), expected_mean=("expected_mean", "sum"), excess_trend=("excess_trend", "sum"), excess_mean=("excess_mean", "sum"), reported=("reported", "sum"))
        g["ratio_trend"] = g["excess_trend"] / g["reported"]; g["ratio_mean"] = g["excess_mean"] / g["reported"]
        g["above_interval"] = t[t["excess_trend"] > t["interval_half_width"]].groupby("year").size().reindex(g.index, fill_value=0); g["below_interval"] = t[t["excess_trend"] < -t["interval_half_width"]].groupby("year").size().reindex(g.index, fill_value=0)
        g.insert(0, "set", label); return g.reset_index()
    pooled = pd.concat([pool(c, "all eligible"), pool(c[c["common_panel"]], "common panel")]); pooled.to_csv(R / "pooled.csv", index=False)

    # Step 4: how the excess compares with the official count, country by country
    ps, summ = [], {"eligible_2020": int(cov["eligible_2020"].sum()), "eligible_2021": int(cov["eligible_2021"].sum()), "eligible_2022": int(cov["eligible_2022"].sum()), "common_panel": len(common)}
    for y in YEARS:
        t = c[c["year"] == y]; big = t[t["reported"] >= 100]
        ps.append({"year": y, "countries": len(t), "p10": t["p_score"].quantile(0.1), "median": t["p_score"].median(), "p90": t["p_score"].quantile(0.9), "share_positive_pct": 100 * (t["p_score"] > 0).mean()})
        summ[f"countries_with_100_reported_{y}"] = len(big); summ[f"excess_above_reported_{y}"] = int((big["excess_trend"] > big["reported"]).sum()); summ[f"excess_below_zero_{y}"] = int((t["excess_trend"] < 0).sum()); summ[f"median_ratio_{y}"] = float(big["ratio"].median())
    tops = pd.concat([t.sort_values(["excess_trend", "iso3c"], ascending=[False, True]).head(5)[["year", "iso3c", "country", "excess_trend", "reported", "ratio"]].assign(rank=range(1, 6)) for _, t in c.groupby("year")]); tops.to_csv(R / "top_excess.csv", index=False)
    for y in YEARS:
        summ[f"top5_share_of_excess_{y}_pct"] = 100 * tops[tops["year"] == y]["excess_trend"].sum() / c[c["year"] == y]["excess_trend"].sum()
    pd.DataFrame(ps).to_csv(R / "pscores.csv", index=False); pd.DataFrame(list(summ.items()), columns=["key", "value"]).to_csv(R / "summary.csv", index=False)
    for f in ("audit", "pooled", "pscores", "summary"):
        print("==", f); print(pd.read_csv(R / f"{f}.csv").round(3).to_string(index=False))
    print(pd.read_csv(R / "excluded.csv").to_string(index=False))


if __name__ == "__main__":
    main()
