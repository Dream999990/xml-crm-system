# Curl Examples

Start the API:

```bash
python3 app/server.py
```

List customers as XML:

```bash
curl -H "Accept: application/xml" "http://127.0.0.1:8000/v1/customers?status=active&sort=companyName"
```

List customers with pagination:

```bash
curl -H "Accept: application/xml" "http://127.0.0.1:8000/v1/customers?page=1&pageSize=10&sort=companyName"
```

Get one customer:

```bash
curl -H "Accept: application/xml" http://127.0.0.1:8000/v1/customers/CUST-001
```

Get customers from SQLite as XML:

```bash
curl -H "Accept: application/xml" http://127.0.0.1:8000/v1/database/customers
```

Create a customer:

```bash
curl -X POST http://127.0.0.1:8000/v1/customers \
  -H "Content-Type: application/xml" \
  -H "Accept: application/xml" \
  -H "X-API-Key: demo-crm-key" \
  --data-binary @examples/new_customer.xml
```

Delete a customer:

```bash
curl -X DELETE http://127.0.0.1:8000/v1/customers/CUST-999 \
  -H "Accept: application/xml" \
  -H "X-API-Key: demo-crm-key"
```

Unauthorized write request example:

```bash
curl -X DELETE -H "Accept: application/xml" http://127.0.0.1:8000/v1/customers/CUST-999
```
