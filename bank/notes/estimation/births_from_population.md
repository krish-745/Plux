---
id: note_estimation_births_from_population
title: Estimating births from population and birth rate
graph: cs
covers:
- skill: x_fermi_estimation
  w: 0.5
- skill: x_estimation_sanity_checks
  w: 0.5
sources:
- title: 'World Bank World Development Indicators: Population, total (SP.POP.TOTL) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/SP.POP.TOTL?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: World Population Prospects, United Nations (UN), uri: https://population.un.org/wpp/, publisher: UN Population Division; Statistical databases and publications from national statistical offices, National Statistical Offices (NSOs), uri: https://unstats.un.org/home/nso_sites/, publisher: National Statistical Offices; Eurostat: Demographic Statistics, Eurostat (ESTAT), uri: https://ec.europa.eu/eurostat/data/database?node_code=earn_ses_monthly, publisher: Eurostat; Population and Vital Statistics Report (various years), United Nations (UN), uri: https://unstats.un.org, publisher: UN Statistics Division'
- title: 'World Bank World Development Indicators: Birth rate, crude (per 1,000 people) (SP.DYN.CBRT.IN) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/SP.DYN.CBRT.IN?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: World Population Prospects, United Nations (UN), publisher: UN Population Division; Statistical databases and publications from national statistical offices, National Statistical Offices (NSOs); Demographic Statistics, Eurostat (ESTAT); Population and Vital Statistics Report (various years), United Nations (UN), publisher: UN Statistical Division'
---

A Fermi estimate turns a large, unfamiliar quantity into a chain of smaller, interpretable steps. For births, one useful chain starts with a population and a crude birth rate. The crude birth rate is the annual number of live births per 1,000 people in the total population, not a percentage of mothers and not a daily rate.

Multiply population by the rate, then divide by 1,000. The product estimates births during a year. To find an average per day, divide that annual estimate by the number of days in the year. An average does not mean the same number of births occurs on every day. If an exact calendar year is being modelled, use its actual number of days.

## Worked example

For Brazil in 2020 the bundled World Bank figures give a population of 208,660,842 and a crude birth rate of 12.995 births per 1,000 people per year. Rounding to 209 million and 13 gives `209,000,000 × 13 / 1,000 = 2,717,000` births per year. Since 2020 has 366 days, that is about `2,717,000 / 366 ≈ 7,423` births per day on average. Using the unrounded inputs gives approximately 2,711,548 births per year, or 7,409 per day.

The rounded answer is near 7,400 births per day. It is an estimate based on the published population and rate, not a count of births on a particular date. Do not divide the rate by 100: 13 per thousand is 1.3%, not 13%. A quick scale check is that roughly one hundredth of 200 million is two million births per year, so a result of hundreds of millions would be suspect.

## Keep the estimate useful

State the question and time frame before calculating. List known inputs separately from assumptions, and write the units beside every number. Rounding makes mental arithmetic easier, but retain enough precision to avoid changing the conclusion. A figure taken from one year should not silently be combined with a figure from another year or treated as a forecast.

After calculating, inspect the direction and scale. Ask whether a larger input should make the result larger, whether the answer exceeds a natural maximum, and whether an independent route gives a similar order of magnitude. A plausible answer is not necessarily an accurate one: uncertainty in an input or in the model can dominate the arithmetic. If a decision depends on the result, identify the assumption that matters most and seek a better measurement for it.

## Check yourself

1. What does a rate of 15 births per 1,000 mean over a year?
2. What annual estimate follows for 2 million people at that rate?
3. Does an annual average establish the number born on a particular day?

**Answers:** 1. About 15 births per 1,000 residents per year. 2. 30,000 births. 3. No; daily counts vary.
