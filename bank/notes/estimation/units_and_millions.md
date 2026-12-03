---
id: note_estimation_units_and_millions
title: Unit checks and converting to millions
graph: cs
covers:
- skill: x_fermi_estimation
  w: 0.5
- skill: x_estimation_sanity_checks
  w: 0.5
sources:
- title: 'World Bank World Development Indicators: Population, female (SP.POP.TOTL.FE.IN) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/SP.POP.TOTL.FE.IN?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: World Population Prospects, United Nations (UN), publisher: UN Population Division; Staff estimates, World Bank (WB)'
- title: 'World Bank World Development Indicators: Urban population (% of total population) (SP.URB.TOTL.IN.ZS) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/SP.URB.TOTL.IN.ZS?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: World Urbanization Prospects, United Nations (UN), uri: https://population.un.org/wup/, note: United Nations Population Division''s World Urbanization Prospects, National definitions, publisher: UN Population Division'
---

A numerical answer can be arithmetically correct and still answer the wrong question if its unit is wrong. Write the requested unit first, keep units on intermediate results, and convert at the end. One million people is 1,000,000 people, so convert a number of people to millions by dividing by 1,000,000. Reverse the operation to convert millions back into people.

Percentage is another common source of unit errors. Convert a percentage to a fraction by dividing by 100 before multiplying it by a population. The result is still measured in people; the percentage contributes no additional people unit. Do not multiply by the population twice, or treat a percentage such as 86.9 as the fraction 86.9.

## Worked example

For Brazil in 2020 the bundled data lists 105,816,369 female residents and an overall urban share of 86.9112%. Assuming the female urban share equals the overall share, multiply `105,816,369 × 0.869112 ≈ 91,966,000 people`. To express the estimated result in millions, divide by 1,000,000: approximately `91.966 million people`, which rounds to 92.0 million.

A reverse check gives `92.0 × 1,000,000 = 92,000,000` people, close to the unrounded model output. The estimated subgroup cannot exceed the original female population when the share is between zero and one. Multiplying the count by one million during conversion would instead produce an implausibly enormous number and reveal a direction error.

The assumption about equal subgroup and overall urban shares is separate from the unit conversion. A perfectly converted estimate can still be inaccurate if that assumption is wrong. Report the input year, the assumption and the rounding alongside the unit; do not imply that extra decimal places make the model more certain.

## Keep the estimate useful

State the question and time frame before calculating. List known inputs separately from assumptions, and write the units beside every number. Rounding makes mental arithmetic easier, but retain enough precision to avoid changing the conclusion. A figure taken from one year should not silently be combined with a figure from another year or treated as a forecast.

After calculating, inspect the direction and scale. Ask whether a larger input should make the result larger, whether the answer exceeds a natural maximum, and whether an independent route gives a similar order of magnitude. A plausible answer is not necessarily an accurate one: uncertainty in an input or in the model can dominate the arithmetic. If a decision depends on the result, identify the assumption that matters most and seek a better measurement for it.

## Check yourself

1. Convert 7,500,000 people to millions.
2. Convert 3.2 million people to people.
3. What fraction represents 25%?

**Answers:** 1. 7.5 million. 2. 3,200,000 people. 3. 0.25.
