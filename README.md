# XML-Based Customer Relationship Management (CRM) System

This project is a final assignment sample for `155-8056 XML and Web Services`. It demonstrates XML data design, XSD validation, XPath queries, XSLT transformation, XML parsing in code, a REST API that sends and receives XML, and one external service integration.

## Project Features

- XML dataset for CRM customers, interactions, opportunities, support tickets, and account managers.
- Dataset scale: 25 customers plus 26 interactions, 22 opportunities, 9 support tickets, and 3 employees, so the XML package contains 85 business records with nested relationships.
- XSD schema with IDs, references, enumerations, regex patterns, required fields, and namespace support.
- Invalid XML sample that fails validation because the required email field is missing.
- Five meaningful XPath queries.
- XSLT transformation that produces an HTML customer report.
- REST API with XML list, detail, create, update, and delete endpoints.
- API key authentication for write operations.
- Business-rule validation that rejects duplicate customer email addresses with `409 Conflict`.
- Pagination, filtering, sorting, file logging, and rate limiting for the API.
- External JSON service integration that converts country data from REST Countries into XML and validates it with a dedicated XSD.
- Optional DTD validation.
- SQLite database synchronization and a database-backed XML endpoint.
- Simple browser UI for listing, filtering, creating, and deleting customers.
- Unit tests for validation, XPath, and XML mutation behavior.

## Folder Structure

| Path | Purpose |
| --- | --- |
| `data/crm_data.xml` | Main XML CRM dataset. |
| `data/invalid_customer_missing_email.xml` | Invalid XML proof sample. |
| `schema/crm.xsd` | XML Schema validation rules. |
| `schema/external_country.xsd` | XSD for validating XML generated from the external REST Countries service. |
| `schema/crm.dtd` | Optional DTD structural validation rules. |
| `transforms/customer_report.xslt` | XSLT file that creates an HTML report. |
| `app/xml_service.py` | XML parsing, validation, XPath, XSLT, and CRUD logic. |
| `app/server.py` | XML REST API implemented with Python standard library. |
| `app/database.py` | SQLite database synchronization and database XML export logic. |
| `app/external_integration.py` | External API consumer that converts JSON to XML. |
| `static/index.html` | Browser UI for the CRM API. |
| `scripts/` | Validation, XPath, and transformation demo scripts. |
| `docs/api.md` | API documentation. |
| `examples/` | curl examples and sample XML request body. |
| `tests/` | Reproducible test suite. |
| `.github/workflows/ci.yml` | GitHub Actions CI workflow for XML validation and tests. |

## Setup

Use the bundled Python environment in Codex, or any Python 3.10+ environment with `lxml` installed.

```bash
python3 -m pip install lxml
```

## Run Validation

```bash
python3 scripts/validate.py
python3 scripts/validate.py data/invalid_customer_missing_email.xml
python3 scripts/validate_dtd.py
```

Expected result: the main dataset is `VALID`; the invalid sample is `INVALID` because `crm:email` is missing.

## Run XPath Queries

```bash
python3 scripts/run_xpath.py
```

The five XPath examples list active customers, high-value opportunities, customers with open tickets, April next actions, and manager IDs used for CRM reporting.

## Generate XSLT Report

```bash
python3 scripts/transform.py
```

Open `output/customer_report.html` to view the generated customer report.

## Sync SQLite Database

```bash
python3 scripts/sync_database.py
```

The script creates `db/crm.sqlite` from the XML dataset and stores customers, employees, interactions, opportunities, and support tickets in relational tables.

## Start the REST API

```bash
python3 app/server.py
```

Then open:

- `http://127.0.0.1:8000/v1/customers`
- `http://127.0.0.1:8000/v1/customers/CUST-001`
- `http://127.0.0.1:8000/v1/database/customers`
- `http://127.0.0.1:8000/v1/reports/customers.html`
- `http://127.0.0.1:8000/ui`
- `http://127.0.0.1:8000/docs`

Pagination example:

```text
http://127.0.0.1:8000/v1/customers?page=1&pageSize=10&sort=companyName
```

Write operations require an API key:

```text
X-API-Key: demo-crm-key
```

The API writes logs to `logs/api.log` and applies a default rate limit of 120 requests per 60 seconds.

## Run Tests

```bash
python3 -m unittest discover -s tests
```

GitHub Actions CI runs XSD validation, DTD validation, and the unit test suite using `.github/workflows/ci.yml`.

## External Integration

```bash
python3 app/external_integration.py
```

This calls REST Countries, receives JSON, converts it into XML, validates the generated XML with `schema/external_country.xsd`, writes `output/external_country.xml`, and prints the validation result. If the evaluator has no internet connection, include a screenshot or terminal log from a successful run in the report.

## Report and Video Notes

The assignment requires English project materials. Keep the code, README, report, API documentation, and presentation/video explanation in English. A suggested evidence checklist is available at `docs/evidence_checklist.md`.
