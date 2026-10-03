"""Step 5: the project's check. Recompute with different code, in plain Python straight from the three raw CSV files (the csv module, lists and loops: no pandas or numpy): which country-years are complete,
the daily-rate baselines, each country's least-squares line and its 95% prediction interval, expected and excess deaths, the official deaths from JHU's cumulative counts, the pooled totals and ratios,
the counts of countries beyond their interval, the P-score quantiles and every figure in the summary.

    ./venv/bin/python check.py
"""
import csv
import datetime as dt
import math
from collections import defaultdict
from pathlib import Path

from scipy import stats

HERE = Path(__file__).parent
R = HERE / "results"
BASE = [2015, 2016, 2017, 2018, 2019]
YEARS = [2020, 2021, 2022]
n_ok = 0


def same(label, got, want, rel=1e-9):
    global n_ok
    n_ok += 1
    want = float(want) if want not in ("", "NA") else float("nan")
    if math.isnan(want):
        assert math.isnan(got), f"{label}: recount {got} != results nan"
    else:
        assert abs(got - want) <= rel * max(1.0, abs(want)), f"{label}: recount {got} != results {want}"


def eq(label, got, want):
    global n_ok
    n_ok += 1
    assert got == want, f"{label}: recount {got!r} != results {want!r}"


def table(name):
    return list(csv.DictReader(open(R / f"{name}.csv")))


def quantile(v, q):                                  # linear interpolation, as pandas does
    v = sorted(v); pos = q * (len(v) - 1); lo = math.floor(pos)
    return v[lo] + (v[min(lo + 1, len(v) - 1)] - v[lo]) * (pos - lo)


def main():
    rows = list(csv.DictReader(open(HERE / "data" / "world_mortality.csv"))); year0 = sum(1 for r in rows if r["year"] == "0")
    groups = defaultdict(list); names, units = {}, {}
    for r in rows:
        if r["year"] == "0":
            continue
        groups[(r["iso3c"], int(r["year"]))].append((int(r["time"]), float(r["deaths"]))); names[r["iso3c"]] = r["country_name"]; units[r["iso3c"]] = r["time_unit"]
    info = {}                                         # (iso, year) -> (complete, days, deaths)
    for (iso, y), g in groups.items():
        t = sorted(x[0] for x in g)
        ok = (len(g) == 12 and t == list(range(1, 13))) if units[iso] == "monthly" else (len(t) in (52, 53) and t == list(range(1, len(t) + 1)))
        days = (366 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 365) if units[iso] == "monthly" else 7 * len(t)
        info[(iso, y)] = (ok, days, sum(x[1] for x in g))
    isos = sorted(names)
    lk = {}
    for r in csv.DictReader(open(HERE / "data" / "jhu_lookup.csv")):
        if r["Province_State"] == "" and r["iso3"] != "":
            lk[r["iso3"]] = (r["Country_Region"], float(r["Population"]) if r["Population"] != "" else float("nan"))
    lk["KOS"] = ("Kosovo", lk.get("KOS", ("", float("nan")))[1])
    jr = list(csv.reader(open(HERE / "data" / "jhu_deaths_global.csv"))); head = jr[0]; dates = [dt.datetime.strptime(h, "%m/%d/%y").date() for h in head[4:]]; col = {d: k for k, d in enumerate(dates)}
    jhu = defaultdict(lambda: [0] * len(dates))
    for r in jr[1:]:
        for k, v in enumerate(r[4:]):
            jhu[r[1]][k] += int(float(v))
    def cum(country, d):
        return float(jhu[country][col[d]])

    comp = lambda i, y: info.get((i, y), (False, 0, 0))[0]
    base_years = {i: [y for y in BASE if comp(i, y)] for i in isos}; matched = {i: i in lk and lk[i][0] in jhu for i in isos}
    elig = lambda i, y: matched[i] and len(base_years[i]) >= 4 and 2019 in base_years[i] and comp(i, y)
    common = [i for i in isos if all(elig(i, y) for y in YEARS)]

    # audit, coverage, excluded
    a = {r["check"]: float(r["value"]) for r in table("audit")}
    for label, got in (("rows in the World Mortality file", len(rows)), ("rows with year 0 (Fiji, dropped)", year0), ("countries and territories", len(isos)), ("with weekly data", sum(units[i] == "weekly" for i in isos)),
                       ("with monthly data", sum(units[i] == "monthly" for i in isos)), ("with all five baseline years complete", sum(len(base_years[i]) == 5 for i in isos)),
                       ("with four complete baseline years including 2019", sum(len(base_years[i]) == 4 and 2019 in base_years[i] for i in isos)), ("not matched to a JHU country", sum(not matched[i] for i in isos)),
                       ("eligible in 2020", sum(elig(i, 2020) for i in isos)), ("eligible in 2021", sum(elig(i, 2021) for i in isos)), ("eligible in 2022", sum(elig(i, 2022) for i in isos)),
                       ("eligible in all three years (the common panel)", len(common)), ("never eligible", sum(not any(elig(i, y) for y in YEARS) for i in isos)), ("JHU country or region names", len(jhu))):
        same(label, got, a[label])
    cov = table("coverage"); eq("coverage order", [r["iso3c"] for r in cov], isos)
    for r in cov:
        i = r["iso3c"]; eq(f"coverage {i} country", r["country"], names[i]); eq("unit", r["unit"], units[i]); same("baseline years", len(base_years[i]), r["baseline_years"]); eq("matched", r["matched_to_jhu"], str(matched[i]))
        for y in YEARS:
            eq(f"eligible {i} {y}", r[f"eligible_{y}"], str(bool(elig(i, y))))
    never = [i for i in isos if not any(elig(i, y) for y in YEARS)]; eq("excluded list", [r["iso3c"] for r in table("excluded")], never)
    for r in table("excluded"):
        i = r["iso3c"]; eq(f"excluded reason {i}", r["reason"], "not a country in the JHU table (reported inside another country)" if not matched[i] else "fewer than four complete baseline years including 2019" if not (len(base_years[i]) >= 4 and 2019 in base_years[i]) else "no complete year among 2020 to 2022")

    # expected and excess, country by country
    res = {}
    for i in isos:
        for y in YEARS:
            if not elig(i, y):
                continue
            xs = base_years[i]; n = len(xs); rate = [info[(i, x)][2] / info[(i, x)][1] for x in xs]; xm = sum(xs) / n; rm = sum(rate) / n
            sxx = sum((x - xm) ** 2 for x in xs); k = sum((x - xm) * (r - rm) for x, r in zip(xs, rate)) / sxx; sd = math.sqrt(sum((r - (rm + k * (x - xm))) ** 2 for x, r in zip(xs, rate)) / (n - 2))
            dd = info[(i, y)][1]; pr = rm + k * (y - xm); half = stats.t.ppf(0.975, n - 2) * sd * math.sqrt(1 + 1 / n + (y - xm) ** 2 / sxx) * dd; obs = info[(i, y)][2]
            rep = cum(lk[i][0], dt.date(y, 12, 31)) - (cum(lk[i][0], dt.date(y - 1, 12, 31)) if y > 2020 else 0.0); et, em = pr * dd, rm * dd
            res[(i, y)] = {"unit": units[i], "baseline_years": n, "days": dd, "observed": obs, "expected_trend": et, "interval_half_width": half, "expected_mean": em, "excess_trend": obs - et, "excess_mean": obs - em, "reported": rep,
                           "population": lk[i][1], "p_score": (obs - et) / et, "ratio": (obs - et) / rep if rep > 0 else float("nan"), "common_panel": str(i in common)}
    rc = table("countries"); eq("countries rows", len(rc), len(res))
    eq("same country-years", sorted((r["iso3c"], int(r["year"])) for r in rc), sorted(res))
    for r in rc:
        o = res[(r["iso3c"], int(r["year"]))]; eq(f"unit {r['iso3c']}", r["unit"], o["unit"]); eq("common", r["common_panel"], o["common_panel"]); eq("country", r["country"], names[r["iso3c"]])
        for key in ("baseline_years", "days", "observed", "expected_trend", "interval_half_width", "expected_mean", "excess_trend", "excess_mean", "reported", "population", "p_score", "ratio"):
            same(f"{key} {r['iso3c']} {r['year']}", o[key], r[key], 1e-8)

    # pooled, P-scores, summary
    def pool(keys):
        return {y: [res[k] for k in keys if k[1] == y] for y in YEARS}
    allk = list(res); comk = [k for k in res if k[0] in common]
    for r in table("pooled"):
        y = int(r["year"]); t = pool(allk if r["set"] == "all eligible" else comk)[y]; s = lambda key: sum(o[key] for o in t)
        same(f"pooled {r['set']} {y} countries", len(t), r["countries"])
        for key, col_ in (("observed", "observed"), ("expected_trend", "expected_trend"), ("expected_mean", "expected_mean"), ("excess_trend", "excess_trend"), ("excess_mean", "excess_mean"), ("reported", "reported")):
            same(f"pooled {r['set']} {y} {key}", s(key), r[col_], 1e-8)
        same("ratio_trend", s("excess_trend") / s("reported"), r["ratio_trend"], 1e-8); same("ratio_mean", s("excess_mean") / s("reported"), r["ratio_mean"], 1e-8)
        same("above interval", sum(o["excess_trend"] > o["interval_half_width"] for o in t), r["above_interval"]); same("below interval", sum(o["excess_trend"] < -o["interval_half_width"] for o in t), r["below_interval"])
    eq("pooled rows", len(table("pooled")), 6)
    sm = {r["key"]: float(r["value"]) for r in table("summary")}; exp = {"eligible_2020": sum(elig(i, 2020) for i in isos), "eligible_2021": sum(elig(i, 2021) for i in isos), "eligible_2022": sum(elig(i, 2022) for i in isos), "common_panel": len(common)}
    for r in table("pscores"):
        y = int(r["year"]); t = pool(allk)[y]; p = [o["p_score"] for o in t]
        same(f"pscore {y} countries", len(t), r["countries"]); same("p10", quantile(p, 0.1), r["p10"], 1e-8); same("median", quantile(p, 0.5), r["median"], 1e-8); same("p90", quantile(p, 0.9), r["p90"], 1e-8); same("positive", 100 * sum(x > 0 for x in p) / len(p), r["share_positive_pct"], 1e-8)
        big = [o for o in t if o["reported"] >= 100]
        exp[f"countries_with_100_reported_{y}"] = len(big); exp[f"excess_above_reported_{y}"] = sum(o["excess_trend"] > o["reported"] for o in big); exp[f"excess_below_zero_{y}"] = sum(o["excess_trend"] < 0 for o in t); exp[f"median_ratio_{y}"] = quantile([o["ratio"] for o in big], 0.5)
    tp = table("top_excess"); eq("top rows", len(tp), 15)
    for y in YEARS:
        t = sorted(((o["excess_trend"], k[0]) for k, o in res.items() if k[1] == y), key=lambda x: (-x[0], x[1]))[:5]; rows_y = [r for r in tp if int(r["year"]) == y]
        for j, (r, (ex, iso)) in enumerate(zip(rows_y, t), start=1):
            eq(f"top {y} {j}", r["iso3c"], iso); same("rank", j, r["rank"]); same("excess", ex, r["excess_trend"], 1e-8); same("reported", res[(iso, y)]["reported"], r["reported"], 1e-8); same("ratio", res[(iso, y)]["ratio"], r["ratio"], 1e-8); eq("name", r["country"], names[iso])
        exp[f"top5_share_of_excess_{y}_pct"] = 100 * sum(x[0] for x in t) / sum(o["excess_trend"] for k, o in res.items() if k[1] == y)
    eq("summary keys", sorted(sm), sorted(exp))
    for k, v in exp.items():
        same(f"summary {k}", v, sm[k], 1e-8)
    print(f"check.py: {n_ok} recomputed numbers agree with results/ (a trend line and its prediction interval written out by hand for every country)")


if __name__ == "__main__":
    main()
