"""Fetch one WDI snapshot; generation and tests read only figures.json."""
import json
from pathlib import Path
from urllib.request import urlopen

IDS = ("SP.POP.TOTL", "SP.DYN.CBRT.IN", "NY.GDP.PCAP.CD", "SP.DYN.LE00.IN",
       "EG.ELC.ACCS.ZS", "IT.NET.USER.ZS", "IT.CEL.SETS.P2", "SP.POP.0014.TO.ZS",
       "SP.URB.TOTL.IN.ZS", "SP.POP.TOTL.FE.IN")
COUNTRIES = ("IND", "BRA", "JPN", "KEN", "CAN", "IDN", "MEX", "ZAF")
API = "https://api.worldbank.org/v2"


def fetch(url):
    with urlopen(url, timeout=40) as response:
        return json.load(response)


def main():
    figures, metadata = [], {}
    for code in IDS:
        meta = fetch(f"{API}/indicator/{code}?format=json")[1][0]
        if meta["source"]["id"] != "2":
            raise ValueError(f"{code} is not WDI")
        text = (meta.get("sourceNote", "") + " " + meta.get("sourceOrganization", "")).lower()
        if any(term in text for term in ("third-party license", "third party license", "third-party licence", "third party licence")):
            raise ValueError(f"{code} names third-party licence terms")
        metadata[code] = meta
        url = f"{API}/country/{';'.join(COUNTRIES)}/indicator/{code}?format=json&date=2020:2023&per_page=200"
        for row in fetch(url)[1]:
            if row["value"] is not None:
                figures.append({"dataset": "World Development Indicators", "indicator": f"{meta['name']} ({code})",
                                "code": code, "country": row["country"]["value"], "country_code": row["countryiso3code"],
                                "year": int(row["date"]), "value": row["value"],
                                "licence": "CC BY 4.0 (World Bank dataset terms, checked 2026-11-30)",
                                "attribution": "The World Bank: World Development Indicators: " + meta.get("sourceOrganization", ""),
                                "url": f"{API}/country/{row['countryiso3code']}/indicator/{code}?date={row['date']}&format=json"})
    figures.sort(key=lambda x: (x["code"], x["country_code"], x["year"]))
    Path(__file__).with_name("figures.json").write_text(json.dumps({"metadata": metadata, "figures": figures}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
