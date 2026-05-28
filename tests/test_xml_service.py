from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))
import database
import external_integration
import xml_service


class XmlServiceTest(unittest.TestCase):
    def test_valid_dataset_passes_xsd(self):
        valid, errors = xml_service.validate()
        self.assertTrue(valid, errors)

    def test_valid_dataset_passes_dtd(self):
        valid, errors = xml_service.validate_dtd()
        self.assertTrue(valid, errors)

    def test_dataset_contains_required_customer_scale(self):
        tree = xml_service.parse_xml()
        customers = tree.xpath("/crm:crmData/crm:customers/crm:customer", namespaces=xml_service.NS)
        self.assertGreaterEqual(len(customers), 25)

    def test_customer_listing_supports_pagination_metadata(self):
        result = xml_service.list_customers(sort="companyName", page=2, page_size=10)
        customers = result.xpath("crm:customer", namespaces=xml_service.NS)
        self.assertGreaterEqual(int(result.get("total")), 25)
        self.assertEqual(result.get("page"), "2")
        self.assertEqual(result.get("pageSize"), "10")
        self.assertGreaterEqual(int(result.get("totalPages")), 3)
        self.assertEqual(len(customers), 10)

    def test_invalid_dataset_fails_xsd(self):
        valid, errors = xml_service.validate(Path("data/invalid_customer_missing_email.xml"))
        self.assertFalse(valid)
        self.assertTrue(any("email" in error for error in errors))

    def test_xpath_queries_return_meaningful_results(self):
        results = xml_service.run_xpath_queries()
        self.assertIn("NovaTech Solutions", results["active_customers"])
        self.assertIn("CUST-001", results["customers_with_open_tickets"])

    def test_create_customer_validates_schema_before_saving(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir) / "crm_data.xml"
            shutil.copyfile(xml_service.DATA_FILE, temp_path)
            original_data_file = xml_service.DATA_FILE
            xml_service.DATA_FILE = temp_path
            try:
                created = xml_service.create_customer(Path("examples/new_customer.xml").read_bytes())
                self.assertEqual(created.get("id"), "CUST-999")
                self.assertIsNotNone(xml_service.get_customer("CUST-999"))
            finally:
                xml_service.DATA_FILE = original_data_file

    def test_create_customer_rejects_duplicate_email(self):
        duplicate_customer = b"""<crm:customer xmlns:crm="https://example.edu/crm" id="CUST-DUP" status="lead">
  <crm:companyName>Duplicate Email Example</crm:companyName>
  <crm:contactPerson>
    <crm:firstName>Test</crm:firstName>
    <crm:lastName>User</crm:lastName>
    <crm:email>emma.wilson@novatech.example</crm:email>
    <crm:phone>+1-555-0199</crm:phone>
  </crm:contactPerson>
  <crm:industry>Software</crm:industry>
  <crm:country>United States</crm:country>
  <crm:city>Austin</crm:city>
  <crm:createdAt>2026-05-17</crm:createdAt>
  <crm:accountManager ref="EMP-001"/>
  <crm:interactions/>
  <crm:opportunities/>
  <crm:supportTickets/>
</crm:customer>"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir) / "crm_data.xml"
            shutil.copyfile(xml_service.DATA_FILE, temp_path)
            original_data_file = xml_service.DATA_FILE
            xml_service.DATA_FILE = temp_path
            try:
                with self.assertRaises(xml_service.XmlConflictError):
                    xml_service.create_customer(duplicate_customer)
            finally:
                xml_service.DATA_FILE = original_data_file

    def test_database_sync_stores_and_retrieves_customers(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "crm.sqlite"
            database.sync_database_from_xml(db_path=db_path)
            self.assertGreaterEqual(database.customer_count(db_path), 25)
            xml_output = database.customers_from_database_xml(db_path)
            self.assertIn(b"<crm:databaseCustomers", xml_output)
            self.assertIn(b"NovaTech Solutions", xml_output)

    def test_external_country_xml_is_schema_valid(self):
        payload = {
            "name": {"common": "United States"},
            "region": "Americas",
            "population": 340110988,
            "capital": ["Washington, D.C."],
        }
        xml_output = external_integration.country_json_to_xml(payload)
        valid, errors = external_integration.validate_external_country_xml(xml_output)
        self.assertTrue(valid, errors)
        self.assertIn(b"<externalCountry>", xml_output)


if __name__ == "__main__":
    unittest.main()
