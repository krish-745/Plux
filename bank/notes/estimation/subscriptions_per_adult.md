---
id: note_estimation_subscriptions_per_adult
title: Mobile subscriptions per adult
graph: cs
covers:
- skill: x_fermi_estimation
  w: 0.5
- skill: x_estimation_sanity_checks
  w: 0.5
sources:
- title: 'World Bank World Development Indicators: Mobile cellular subscriptions (per 100 people) (IT.CEL.SETS.P2) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/IT.CEL.SETS.P2?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: World Telecommunication/ICT Indicators Database, International Telecommunication Union (ITU)'
- title: 'World Bank World Development Indicators: Population ages 0-14 (% of total population) (SP.POP.0014.TO.ZS) (Brazil, 2020)'
  url: https://api.worldbank.org/v2/country/BRA/indicator/SP.POP.0014.TO.ZS?date=2020&format=json
  licence: CC BY 4.0
  attribution: 'The World Bank: World Development Indicators: United Nations Population Division. World Population Prospects., United Nations Population Division, uri: https://population.un.org/wpp/, publisher: United Nations Population Division'
---

A subscription is a service connection, not necessarily a unique subscriber. One person may hold several subscriptions, and some may be associated with organisations or devices. A rate above 100 subscriptions per 100 residents is therefore possible and does not mean more than 100% of people own a phone.

To calculate subscriptions per resident aged 15 or older, use the mobile subscription rate per 100 residents as the numerator. If the share aged 0–14 is given as a percentage of the whole population, subtract it from 100 to find the share aged 15 and older. Both quantities then refer to a base of 100 residents, so their ratio gives subscriptions per adult. This is a ratio of aggregate quantities, not a claim about who holds each subscription.

## Worked example

The bundled Brazil 2020 figures report 98.6456 mobile subscriptions per 100 people and 20.7567% of residents aged 0–14. On a base of 100 residents, there are approximately 79.2433 residents aged 15 or older. Divide `98.6456 / 79.2433 ≈ 1.245` subscriptions per adult resident, or approximately 125 subscriptions per 100 adult residents.

The numerator includes all mobile subscriptions counted by the indicator, including subscriptions that may be used by children or organisations. We have not established that adults hold all of them, and this ratio does not establish the share of adults with a subscription. Different indicator definitions or dates can also affect the comparison.

Check that the denominator is the adult share rather than the child share. A common slip is to divide 98.6 by 20.8 and describe the result as subscriptions per adult. Another is to convert only one of the two rates from percentages to fractions; consistent bases avoid that factor-of-100 error.

## Keep the estimate useful

State the question and time frame before calculating. List known inputs separately from assumptions, and write the units beside every number. Rounding makes mental arithmetic easier, but retain enough precision to avoid changing the conclusion. A figure taken from one year should not silently be combined with a figure from another year or treated as a forecast.

After calculating, inspect the direction and scale. Ask whether a larger input should make the result larger, whether the answer exceeds a natural maximum, and whether an independent route gives a similar order of magnitude. A plausible answer is not necessarily an accurate one: uncertainty in an input or in the model can dominate the arithmetic. If a decision depends on the result, identify the assumption that matters most and seek a better measurement for it.

## Check yourself

1. If 25% are aged 0–14, what share is aged 15 and older?
2. With 90 subscriptions per 100 residents, what is the ratio per adult?
3. Does a ratio above one prove every adult owns a subscription?

**Answers:** 1. 75%. 2. 90 / 75 = 1.2 subscriptions per adult resident. 3. No; subscriptions and people differ.
