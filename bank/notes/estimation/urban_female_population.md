---
id: note_estimation_urban_female_population
title: Estimating an urban female population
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

An overall urban share can provide a rough estimate for a subgroup, but only if an extra assumption is made. The urban percentage applies to the total population; it is not automatically the percentage of the female population living in urban areas. Multiplying the female population by the overall share assumes the female urban share equals that overall share.

This assumption can be useful when subgroup data is unavailable, but it can be wrong. Migration, age structure and differences between urban and rural populations may make the subgroup share different. State the assumption beside the estimate and seek a directly measured subgroup figure before using it for a high-stakes decision.

## Worked example

The bundled World Bank figures for Brazil in 2020 give a female population of 105,816,369 and an overall urban population share of 86.9112%. If the female urban share is assumed to equal the overall share, the estimate is `105,816,369 × 0.869112 ≈ 91,966,000` urban female residents, or about 92.0 million. The precise output is only a calculated result under the assumption; it should not be mistaken for a directly observed count.

A sanity check is that the estimate cannot exceed the female population or be negative. Since the urban share is close to 87%, the result should be slightly less than nine tenths of about 106 million, consistent with around 92 million. If the relevant subgroup share were instead 80%, the same female total would produce about 84.7 million. This sensitivity shows why the assumption matters.

To improve the estimate, find a same-year female urban population or an urban percentage specifically for females, then check the definitions of urban and population coverage. A more precise calculation using an unsupported share does not by itself make the result more reliable.

## Keep the estimate useful

State the question and time frame before calculating. List known inputs separately from assumptions, and write the units beside every number. Rounding makes mental arithmetic easier, but retain enough precision to avoid changing the conclusion. A figure taken from one year should not silently be combined with a figure from another year or treated as a forecast.

After calculating, inspect the direction and scale. Ask whether a larger input should make the result larger, whether the answer exceeds a natural maximum, and whether an independent route gives a similar order of magnitude. A plausible answer is not necessarily an accurate one: uncertainty in an input or in the model can dominate the arithmetic. If a decision depends on the result, identify the assumption that matters most and seek a better measurement for it.

## Check yourself

1. What assumption permits multiplying the female total by the overall urban share?
2. What is 80% of 10 million?
3. Is the resulting subgroup count directly observed from the two inputs?

**Answers:** 1. That the female urban share equals the overall urban share. 2. 8 million. 3. No; it is modelled.
