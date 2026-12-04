---
id: note_estimation_gdp_per_person_over_time
title: GDP per person across a hypothetical lifetime
graph: cs
covers:
- skill: x_fermi_estimation
  w: 0.5
- skill: x_estimation_sanity_checks
  w: 0.5
sources:
- title: 'World Bank World Development Indicators: GDP per capita (current US$) (NY.GDP.PCAP.CD) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/NY.GDP.PCAP.CD?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: Country official statistics, National Statistical Organizations and/or Central Banks; National Accounts data files, Organisation for Economic Co-operation and Development (OECD); Staff estimates, World Bank (WB)'
- title: 'World Bank World Development Indicators: Life expectancy at birth, total (years) (SP.DYN.LE00.IN) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/SP.DYN.LE00.IN?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: World Population Prospects, United Nations (UN), uri: UN Population Division; Statistical databases and publications from national statistical offices, National Statistical Offices (NSOs), note: Derived from male and female life expectancy at birth from sources such as statistical databases and publications from national statistical offices.; Demographic Statistics, Eurostat (ESTAT), note: Derived from male and female life expectancy at birth from sources such as Eurostat: Demographic Statistics.'
---

GDP per person is total economic output divided by population. It is not the income of a typical person, their wages, or their lifetime earnings. An estimate that multiplies annual GDP per person by a number of years sums a hypothetical flow of output per resident under a deliberately simplified scenario.

Life expectancy at birth is a period measure based on mortality rates in a particular year. It does not predict the exact lifespan of an individual. If we use it as a number of years for a simplified calculation, we must say so and must not present the result as a forecast. The model also assumes that the current-dollar GDP-per-person figure remains numerically constant in every year; actual prices, exchange rates, output and population change.

## Worked example

The bundled World Bank figures for Brazil in 2020 give GDP per person of about USD 7,074 and life expectancy at birth of 74.506 years. In a hypothetical constant-value calculation, multiply `7,074 × 74.506 ≈ USD 527,055` of summed output per person over that many years. A rounded mental calculation, `7,000 × 75 = 525,000`, gives the same order of magnitude.

This does not mean an individual receives USD 527,000. GDP includes output attributed to many parties and is not a measure of personal income. Nor is this a discounted present value: the calculation simply adds identical annual current-dollar amounts and ignores inflation, growth and exchange-rate changes. It is a useful exercise in multiplying a rate by time, not a projection of a person's economic future.

Check units: USD per person per year multiplied by years gives USD per person. If the time horizon doubles and the annual figure stays fixed, the estimated sum doubles. If it does not, revisit the multiplication.

## Keep the estimate useful

State the question and time frame before calculating. List known inputs separately from assumptions, and write the units beside every number. Rounding makes mental arithmetic easier, but retain enough precision to avoid changing the conclusion. A figure taken from one year should not silently be combined with a figure from another year or treated as a forecast.

After calculating, inspect the direction and scale. Ask whether a larger input should make the result larger, whether the answer exceeds a natural maximum, and whether an independent route gives a similar order of magnitude. A plausible answer is not necessarily an accurate one: uncertainty in an input or in the model can dominate the arithmetic. If a decision depends on the result, identify the assumption that matters most and seek a better measurement for it.

## Check yourself

1. Is GDP per person the same as salary?
2. What is the simple 10-year sum at USD 8,000 per person per year?
3. Does this calculation account for inflation automatically?

**Answers:** 1. No. 2. USD 80,000 per person. 3. No; constant values are an explicit assumption.
