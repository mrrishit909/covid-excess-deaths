# How many more people died than the official COVID-19 count says?

All-cause deaths in 128 countries and territories, set against the official COVID-19 death counts, for 2020, 2021 and 2022. Five questions:
- how many more people died than a pre-pandemic trend predicts, and how does that compare with the official count;
- does the answer depend on the baseline used to say what was expected;
- how many countries show an excess that is clearly beyond what chance and the trend's uncertainty would give;
- which countries had far more excess than official deaths, and which had less;
- how concentrated the total is in a few large countries.

The questions follow GeeksforGeeks' "Global Covid-19 Data Analysis and Visualizations", narrowed to its hardest question: what the official counts left out. The data is real, not a course file.

Build log: https://mrrishit909.github.io/projects/covid-excess-deaths/

## Data

- **All-cause deaths:** the World Mortality Dataset (Karlinsky and Kobak), weekly or monthly deaths from all causes for 128 countries and territories, 2015 to 2024; MIT licence. Cite: Karlinsky A, Kobak D. Tracking excess mortality across countries during the COVID-19 pandemic
  with the World Mortality Dataset. eLife 2021. https://doi.org/10.7554/eLife.69336. The authors say the latest weeks and months of each country are preliminary.
- **Official COVID-19 deaths and countries:** the Johns Hopkins CSSE global deaths time series (cumulative, to 9 March 2023) and its country table with ISO codes and populations; CC BY 4.0. Cite: Dong E, Du H, Gardner L. Lancet Inf Dis. 20(5):533-534. doi: 10.1016/S1473-3099(20)30120-1.

The three files are 2.8 MB together and the first is updated by its authors, so the exact copies used are committed, with checksums in `results/pull.json`; `download.py` fetches the current versions.

```
./venv/bin/pip install pandas numpy scipy matplotlib certifi      # in a venv
./venv/bin/python download.py    # data/*.csv
./venv/bin/python analyze.py     # results/*
./venv/bin/python check.py
./venv/bin/python charts.py
```

## Steps

1. **Download** the three files.
2. **Audit and eligibility:** a country-year is complete if it has all 12 months, or weeks 1 to 52 (or 53) with none missing. A country is eligible in a year if that year is complete, it can be matched to a Johns Hopkins country, and it has at
   least four complete baseline years among 2015 to 2019, including 2019. Twelve rows of Fiji labelled year 0 are dropped.
3. **Expected deaths:** a straight line through the baseline years' death rates (deaths per day, so the 53-week years 2015 and 2020 do not count an extra week), extended to the year and multiplied by that year's days. Its 95% prediction interval is the usual
   one for a line through n points (t with n-2 degrees of freedom). The alternative baseline is the plain mean rate. Excess is observed minus expected.
4. **Against the official count:** official deaths are the change in the Johns Hopkins cumulative count between 31 December of the previous year and 31 December of the year, summed over provinces. Totals for all eligible countries and for the 94 countries eligible
   in all three years; the ratio of excess to official deaths; the countries whose excess is beyond their interval; P-scores (excess as a share of expected); and the five largest excesses each year.
5. **Check.** `check.py` recomputes 5,675 numbers in plain Python straight from the three raw CSV files, with no pandas or numpy: which country-years are complete, every country's trend line and prediction interval written out by hand, expected and excess
   deaths, the official counts, the pooled totals, the quantiles and the summary. Changing the day-length correction, the interval formula or the year boundary of the official count makes it fail.
6. **Charts.**

## Results

- **Excess deaths were 1.6 to 1.8 times the official count.** Across the eligible countries (105 in 2020, 104 in 2021, 94 in 2022), the trend baseline gives 2.63 million excess deaths in 2020 against 1.55 million official COVID-19 deaths, 4.55 million against 2.78 million in 2021
  and 1.87 million against 1.06 million in 2022: ratios of 1.69, 1.64 and 1.76. On the 94 countries eligible in all three years the ratios are 1.67, 1.63 and 1.76.
- **The baseline matters.** With the plain 2015-2019 mean as the baseline, the excess is 3.11, 5.19 and 2.64 million, and the ratios 2.00, 1.87 and 2.49. The mean ignores the upward trend of deaths in ageing populations and gives the larger figure.
- **Beyond the interval in most countries.** The excess is above a country's 95% prediction interval in 53 of 105 countries in 2020, 72 of 104 in 2021 and 42 of 94 in 2022, and below it in 4, 0 and 1. As a share of expected deaths the median country had +9.6% in 2020, +21.8% in 2021 and +9.3% in 2022,
  and an excess above zero in 81.9%, 96.2% and 91.5% of countries.
- **Country by country.** Among countries with at least 100 official deaths, the excess is larger than the official count in 54 of 85 in 2020, 71 of 93 in 2021 and 67 of 83 in 2022; the median ratio is 1.32, 1.43 and 1.60. In 2021 the United States had 517,154 excess deaths against
  474,864 official (1.09 times), Russia 703,010 against 246,400 (2.85), Mexico 323,765 against 173,621 (1.86), Brazil 473,001 against 424,262 (1.11), the Philippines 241,224 against 42,260 (5.71), Egypt 181,299 against 14,121 (12.84) and Belarus 56,847 against 4,154 (13.68).
  Some countries had less excess than official deaths: in 2021 Sweden (ratio 0.32), Belgium (0.36), France (0.55) and the United Kingdom (0.67); Japan's 2020 excess was negative (-32,233) against 3,492 official deaths.
- **A few countries carry the total.** The five largest excesses are 56.3% of the pooled excess in 2020, 49.6% in 2021 and 45.4% in 2022: in 2021 Russia, the United States, Brazil, Mexico and the Philippines.
- **Data.** 117 of the 128 have all five baseline years complete and 4 more (Chile, Jordan, Saint Kitts and Nevis, the United States) have four including 2019. 16 territories cannot be matched to a Johns Hopkins country because it reports them inside another one (Hong Kong, Macao,
  Greenland, Puerto Rico and others), and 7 more are never eligible: 23 in all.

## Not done, and caveats

- Excess deaths are all deaths above an extrapolated baseline, not COVID-19 deaths. They include COVID-19 deaths that were never recorded, deaths from interrupted health care, and they net off deaths that did not happen (some infections, some accidents). The official counts are Johns Hopkins'
  compilation of national reports, not a measure of true COVID-19 deaths.
- The baseline is a line through four or five points, extended one to eight years, so its prediction interval is wide, and the extension is least secure for 2022. Which baseline to use changes the total by about 18% in 2020 and 41% in 2022. The line also cannot know of a heat wave or a bad flu season in the baseline years.
- The 128 countries are not the world. China, India and most of Africa and South Asia, where deaths are often not registered, are missing, so the pooled ratio of about 1.7 is for these countries and not a global figure. The pooled totals are dominated by a few large countries.
- The pooled totals have no interval of their own; I count the countries beyond their individual intervals instead. Weekly data use ISO years, which differ from calendar years by up to three days, and the latest weeks and months are preliminary and revised.
- The method is simpler than the dataset authors' own, which fits week by week; the numbers differ from theirs. No age, sex, region or vaccination is used.
