# XML CRM API Documentation

Base URL: `http://127.0.0.1:8000`

All XML requests must use `Content-Type: application/xml`. XML responses use `Content-Type: application/xml`.

The API writes request logs to `logs/api.log`. A simple in-memory rate limiter protects the API. By default, one client can make `120` requests per `60` seconds. You can change this with `CRM_RATE_LIMIT_REQUESTS` and `CRM_RATE_LIMIT_WINDOW_SECONDS`.

## Authentication

Write operations are protected with a simple API key. `POST`, `PUT`, and `DELETE` requests must include:

```text
X-API-Key: demo-crm-key
```

For a real deployment, set a different key before starting the server:

```bash
CRM_API_KEY="change-this-key" python3 app/server.py
```

If the header is missing or incorrect, the API returns `401 Unauthorized` as XML.

Duplicate email demo:

```bash
curl -i -X POST \
  -H "Content-Type: application/xml" \
  -H "X-API-Key: demo-crm-key" \
  --data-binary @examples/duplicate_email_customer.xml \
  http://127.0.0.1:8000/v1/customers
```

## Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/v1/customers` | Lists customers. Supports `status`, `industry`, `sort=companyName`, `page`, and `pageSize`. |
| GET | `/v1/customers/{id}` | Returns one customer by ID. |
| POST | `/v1/customers` | Creates a customer from a `crm:customer` XML body. |
| PUT | `/v1/customers/{id}` | Replaces an existing customer. |
| DELETE | `/v1/customers/{id}` | Deletes an existing customer. |
| GET | `/v1/reports/customers.html` | Runs the XSLT transformation and returns an HTML customer report. |
| GET | `/v1/database/customers` | Reads customers from SQLite and returns XML. |
| GET | `/ui` | Opens the browser user interface. |

## Status Codes

| Code | Meaning |
| --- | --- |
| 200 | Request succeeded. |
| 201 | Customer was created. |
| 400 | Invalid XML, missing required field, wrong content type, or XSD validation failure. |
| 401 | Missing or invalid API key for a protected write operation. |
| 409 | Customer email already exists. |
| 404 | Customer or endpoint was not found. |
| 429 | Rate limit exceeded. |
| 500 | Unexpected server error. |

## Business Rules

- Customer IDs must be unique.
- Customer emails must be unique. If a `POST` or `PUT` request tries to reuse an existing email address, the API returns `409 Conflict` with an XML error body.

## Pagination, Filtering, and Sorting

```bash
curl -H "Accept: application/xml" "http://127.0.0.1:8000/v1/customers?page=1&pageSize=10&status=active&sort=companyName"
```

The response root includes pagination metadata:

```xml
<crm:customers total="25" page="1" pageSize="10" totalPages="3">
```

## Example XML Body

```xml
<crm:customer xmlns:crm="https://example.edu/crm" id="CUST-999" status="lead">
  <crm:companyName>Example Customer</crm:companyName>
  <crm:contactPerson>
    <crm:firstName>Alex</crm:firstName>
    <crm:lastName>Stone</crm:lastName>
    <crm:email>alex.stone@example.com</crm:email>
    <crm:phone>+1-555-0999</crm:phone>
  </crm:contactPerson>
  <crm:industry>Technology</crm:industry>
  <crm:country>United States</crm:country>
  <crm:city>Dallas</crm:city>
  <crm:createdAt>2026-05-17</crm:createdAt>
  <crm:accountManager ref="EMP-001"/>
  <crm:interactions/>
  <crm:opportunities/>
  <crm:supportTickets/>
</crm:customer>
```

## Database XML Endpoint

The database endpoint is generated from SQLite tables that are synchronized from `data/crm_data.xml`:

```bash
python3 scripts/sync_database.py
curl -H "Accept: application/xml" http://127.0.0.1:8000/v1/database/customers
```
