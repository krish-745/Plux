# Fermi notes

Each referenced value and its organisation, year and source URL are in
[figures.json](figures.json). The generated solutions identify the country,
year and both indicators used.

1. Estimate births from total population and the crude birth rate; turn a
   yearly estimate into a daily average only after applying the rate.
   (SP.POP.TOTL, SP.DYN.CBRT.IN)
2. For a hypothetical constant annual GDP per person, multiply by the years
   under consideration; this is not personal income. (NY.GDP.PCAP.CD,
   SP.DYN.LE00.IN)
3. Compare electricity and internet access counts using their population
   percentages; this comparison does not imply the same people have both.
   (EG.ELC.ACCS.ZS, IT.NET.USER.ZS)
4. Mobile subscriptions can exceed people. Divide subscriptions by the number
   of residents aged 15 and older without assuming who owns subscriptions.
   (IT.CEL.SETS.P2, SP.POP.0014.TO.ZS)
5. An urban female population estimate from a female total and an overall urban
   share assumes the female share is equally urban; name that assumption.
   (SP.URB.TOTL.IN.ZS, SP.POP.TOTL.FE.IN)
6. Check that the units in the final estimate match the question: converting
   people to millions means dividing, not multiplying. (SP.URB.TOTL.IN.ZS,
   SP.POP.TOTL.FE.IN)
