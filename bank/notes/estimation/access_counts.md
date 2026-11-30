---
id: note_estimation_access_counts
title: Comparing electricity access and internet use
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
- title: 'World Bank World Development Indicators: Access to electricity (% of population) (EG.ELC.ACCS.ZS) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/EG.ELC.ACCS.ZS?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: SDG 7.1.1 Electrification Dataset, World Bank (WB), uri: https://trackingsdg7.esmap.org/downloads, note: Data is downloaded from ESMAP website. Data is released when a new Tracking SDG7 report is released., publisher: World Bank (WB), date accessed: 2024-05-16, date published: 2023'
- title: 'World Bank World Development Indicators: Individuals using the Internet (% of population) (IT.NET.USER.ZS) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/IT.NET.USER.ZS?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: World Telecommunication/ICT Indicators Database, International Telecommunication Union (ITU), uri: https://datahub.itu.int/'
---

Population percentages can be translated into approximate counts by multiplying each percentage, expressed as a fraction, by the population. Keep the indicator definitions distinct: access to electricity and use of the internet describe different things. A national percentage does not tell us which individual people are included.

Compare the resulting counts only after checking that the country and year match. The difference between two totals is a difference in counts, not necessarily the number of people with one attribute but not the other. Without joint data, people who use the internet need not be exactly the same people who have electricity access, and neither overlap nor causation can be inferred from the two separate percentages alone.

## Worked example

For Brazil in 2020 the bundled figures give 208,660,842 people, electricity access of 99.7%, and internet use of 81.34269353%. Multiplying by 0.997 gives roughly 208.0 million people with electricity access. Multiplying by 0.8134269353 gives roughly 169.7 million internet users. The difference between these estimated totals is about 38.3 million.

That difference is not necessarily the count of people with electricity who do not use the internet. Some internet users might not be counted as having electricity access under the indicators’ definitions. If both indicators referred to the same population, the overlap could range from about `max(0, 208.0 + 169.7 − 208.7) = 169.0` million to at most 169.7 million. Even these bounds depend on treating the two measures as sets in the same population; the exact overlap requires joint data.

For a quick scale check, both counts must be between zero and the population. The 99.7% count should be close to the entire population, and the 81.3% count should be noticeably smaller.

## Keep the estimate useful

State the question and time frame before calculating. List known inputs separately from assumptions, and write the units beside every number. Rounding makes mental arithmetic easier, but retain enough precision to avoid changing the conclusion. A figure taken from one year should not silently be combined with a figure from another year or treated as a forecast.

After calculating, inspect the direction and scale. Ask whether a larger input should make the result larger, whether the answer exceeds a natural maximum, and whether an independent route gives a similar order of magnitude. A plausible answer is not necessarily an accurate one: uncertainty in an input or in the model can dominate the arithmetic. If a decision depends on the result, identify the assumption that matters most and seek a better measurement for it.

## Check yourself

1. How many people are represented by 40% of a population of 5 million?
2. Can two separate percentages reveal exactly who has both attributes?
3. Can a 100% access count exceed its population base?

**Answers:** 1. 2 million. 2. No; joint data is needed. 3. No, when the definitions use that same base.
