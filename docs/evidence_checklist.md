# Evidence Checklist for Report and Video

Use this checklist while preparing the final report and the one-hour video demonstration.

## Required Evidence

| Requirement | Where to Show It |
| --- | --- |
| XML data design | `data/crm_data.xml`; explain customers, interactions, opportunities, tickets, and employees. |
| Dataset scale | 25 customers + 26 interactions + 22 opportunities + 9 tickets + 3 employees = 85 business records. |
| Namespace and schema location | Root element of `data/crm_data.xml`. |
| XSD validation success | Run `python3 scripts/validate.py`. |
| XSD validation failure | Run `python3 scripts/validate.py data/invalid_customer_missing_email.xml`; explain missing `crm:email`. |
| DTD validation | Run `python3 scripts/validate_dtd.py`; explain structural validation. |
| XPath queries | Run `python3 scripts/run_xpath.py`; explain all five query purposes. |
| XSLT transformation | Run `python3 scripts/transform.py`; show `output/customer_report.html`. |
| XML parsing in code | Explain `app/xml_service.py`: parse, validate, mutate, save, transform, and error handling. |
| REST XML API | Start `python3 app/server.py`; demonstrate list, detail, create, update/delete, and 404 error endpoints. |
| Correct XML headers | Show curl examples with `Accept: application/xml` and `Content-Type: application/xml`. |
| Pagination/filtering/sorting | Open `/v1/customers?page=1&pageSize=10&sort=companyName`; show `total`, `page`, `pageSize`, and `totalPages` attributes. |
| API key authentication | Show a successful write request with `X-API-Key: demo-crm-key`, then show a `401` XML error without the key. |
| Rate limiting and logging | Explain default `120` requests per `60` seconds and show `logs/api.log` after API requests. |
| SQLite database integration | Run `python3 scripts/sync_database.py`; show `db/crm.sqlite` and `/v1/database/customers`. |
| User interface | Open `http://127.0.0.1:8000/ui`; show filtering and XML-backed customer listing. |
| API documentation | Show `docs/api.md` or `http://127.0.0.1:8000/docs`. |
| External integration | Run `python3 app/external_integration.py`; explain JSON-to-XML conversion from REST Countries and show `External country XML validation: VALID`. |
| Tests | Run `python3 -m unittest discover -s tests`. |
| CI | Show `.github/workflows/ci.yml`; explain that GitHub Actions runs validation and tests. |

## Suggested Report Sections

1. Project title, course code, course name, group member names, and student numbers.
2. Project summary and CRM domain explanation.
3. XML data model and folder structure.
4. XSD validation rules and invalid XML example.
5. XPath query table with purpose and output screenshots.
6. XSLT transformation explanation with HTML report screenshot.
7. XML parsing and processing implementation.
8. REST API endpoints, headers, payloads, status codes, and sample responses.
9. External service integration and XML conversion.
10. Error handling examples.
11. Test results and reproducibility instructions.
12. Work distribution among group members.
