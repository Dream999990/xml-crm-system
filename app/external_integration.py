from __future__ import annotations

import json
from pathlib import Path
from urllib.request import urlopen

from lxml import etree

BASE_DIR = Path(__file__).resolve().parent.parent
EXTERNAL_SCHEMA_FILE = BASE_DIR / "schema" / "external_country.xsd"
EXTERNAL_OUTPUT_FILE = BASE_DIR / "output" / "external_country.xml"


def country_json_to_xml(payload: dict) -> bytes:
    root = etree.Element("externalCountry")
    etree.SubElement(root, "name").text = payload["name"]["common"]
    etree.SubElement(root, "region").text = payload.get("region", "")
    etree.SubElement(root, "population").text = str(payload.get("population", 0))
    etree.SubElement(root, "capital").text = ", ".join(payload.get("capital", []))
    return etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")


def validate_external_country_xml(xml_bytes: bytes) -> tuple[bool, list[str]]:
    schema = etree.XMLSchema(etree.parse(str(EXTERNAL_SCHEMA_FILE)))
    document = etree.fromstring(xml_bytes)
    valid = schema.validate(document)
    return valid, [str(error) for error in schema.error_log]


def fetch_country_payload(country_name: str = "United States") -> dict:
    url = f"https://restcountries.com/v3.1/name/{country_name.replace(' ', '%20')}"
    with urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))[0]


def fetch_country_as_xml(country_name: str = "United States") -> bytes:
    return country_json_to_xml(fetch_country_payload(country_name))


def fetch_validate_and_save_country(country_name: str = "United States") -> tuple[bytes, bool, list[str]]:
    xml_bytes = fetch_country_as_xml(country_name)
    valid, errors = validate_external_country_xml(xml_bytes)
    EXTERNAL_OUTPUT_FILE.parent.mkdir(exist_ok=True)
    EXTERNAL_OUTPUT_FILE.write_bytes(xml_bytes)
    return xml_bytes, valid, errors


if __name__ == "__main__":
    xml, valid, errors = fetch_validate_and_save_country()
    print(xml.decode("utf-8"))
    print(f"External country XML validation: {'VALID' if valid else 'INVALID'}")
    for error in errors:
        print(f"- {error}")
    print(f"Wrote {EXTERNAL_OUTPUT_FILE}")
