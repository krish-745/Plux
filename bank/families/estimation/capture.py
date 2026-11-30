"""One-time WDI snapshot; the generator and tests do not use the network."""
import json
from pathlib import Path
from urllib.request import urlopen

INDICATOR = "SP.POP.TOTL.FE.IN"
URL = "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL.FE.IN?date=2023&format=json&per_page=400"
ORGANISATION = "World Population Prospects, United Nations (UN), publisher: UN Population Division;\nStaff estimates, World Bank (WB)"
COUNTRIES = set("IN US CN BR ID PK NG BD JP MX ET PH EG VN CD TR IR DE TH GB FR ZA IT TZ KE ES AR UG DZ SD CA PL MA SA UA AO UZ MY GH PE".split())


def main():
    with urlopen(URL, timeout=30) as response:
        rows = json.load(response)[1]
    figures = [{"dataset": "World Development Indicators", "indicator": "Population, female (SP.POP.TOTL.FE.IN)",
                "country": row["country"]["value"], "year": int(row["date"]), "value": int(row["value"]),
                "licence": "CC BY 4.0 (World Bank dataset terms, checked 2026-11-30)",
                "attribution": "The World Bank: World Development Indicators: " + ORGANISATION,
                "url": "https://api.worldbank.org/v2/country/" + row["country"]["id"] + "/indicator/" + INDICATOR + "?date=2023&format=json"}
               for row in rows if row["country"]["id"] in COUNTRIES and row["value"] is not None]
    figures.sort(key=lambda row: row["country"])
    Path(__file__).with_name("figures.json").write_text(json.dumps(figures, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
