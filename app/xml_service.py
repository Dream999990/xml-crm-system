from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from math import ceil
from typing import Iterable

from lxml import etree

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "crm_data.xml"
SCHEMA_FILE = BASE_DIR / "schema" / "crm.xsd"
DTD_FILE = BASE_DIR / "schema" / "crm.dtd"
XSLT_FILE = BASE_DIR / "transforms" / "customer_report.xslt"
NS = {"crm": "https://example.edu/crm"}
CRM_NS = NS["crm"]


class XmlValidationError(ValueError):
    pass


class XmlConflictError(ValueError):
    pass


def parser() -> etree.XMLParser:
    return etree.XMLParser(remove_blank_text=True)


def parse_xml(path: Path | None = None) -> etree._ElementTree:
    return etree.parse(str(path or DATA_FILE), parser())


def schema() -> etree.XMLSchema:
    return etree.XMLSchema(etree.parse(str(SCHEMA_FILE)))


def validate(path: Path | None = None) -> tuple[bool, list[str]]:
    xml_schema = schema()
    document = parse_xml(path)
    valid = xml_schema.validate(document)
    return valid, [str(error) for error in xml_schema.error_log]


def validate_dtd(path: Path | None = None) -> tuple[bool, list[str]]:
    dtd = etree.DTD(str(DTD_FILE))
    document = parse_xml(path)
    valid = dtd.validate(document)
    return valid, [str(error) for error in dtd.error_log]


def validate_tree(tree: etree._ElementTree) -> None:
    xml_schema = schema()
    if not xml_schema.validate(tree):
        raise XmlValidationError("; ".join(str(error) for error in xml_schema.error_log))


def save_tree(tree: etree._ElementTree, path: Path | None = None) -> None:
    validate_tree(tree)
    tree.write(str(path or DATA_FILE), pretty_print=True, xml_declaration=True, encoding="UTF-8")


def to_xml(element: etree._Element | etree._ElementTree) -> bytes:
    return etree.tostring(element, pretty_print=True, xml_declaration=True, encoding="UTF-8")


def error_xml(status: int, message: str, details: Iterable[str] | None = None) -> bytes:
    root = etree.Element("error")
    etree.SubElement(root, "status").text = str(status)
    etree.SubElement(root, "message").text = message
    if details:
        details_node = etree.SubElement(root, "details")
        for detail in details:
            etree.SubElement(details_node, "detail").text = detail
    return etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")


def customers_root(tree: etree._ElementTree) -> etree._Element:
    return tree.xpath("/crm:crmData/crm:customers", namespaces=NS)[0]


def list_customers(
    status: str | None = None,
    industry: str | None = None,
    sort: str | None = None,
    page: int = 1,
    page_size: int | None = None,
) -> etree._Element:
    tree = parse_xml()
    customers = tree.xpath("/crm:crmData/crm:customers/crm:customer", namespaces=NS)
    if status:
        customers = [customer for customer in customers if customer.get("status") == status]
    if industry:
        customers = [
            customer for customer in customers
            if customer.findtext("crm:industry", namespaces=NS).lower() == industry.lower()
        ]
    if sort == "companyName":
        customers = sorted(customers, key=lambda node: node.findtext("crm:companyName", namespaces=NS))
    total = len(customers)
    total_pages = 1
    if page_size:
        total_pages = max(1, ceil(total / page_size))
        start = (page - 1) * page_size
        customers = customers[start:start + page_size]
    result = etree.Element(f"{{{CRM_NS}}}customers", nsmap={"crm": CRM_NS})
    result.set("total", str(total))
    result.set("page", str(page))
    result.set("pageSize", str(page_size or total))
    result.set("totalPages", str(total_pages))
    for customer in customers:
        result.append(deepcopy(customer))
    return result


def find_customer(tree: etree._ElementTree, customer_id: str) -> etree._Element | None:
    found = tree.xpath("/crm:crmData/crm:customers/crm:customer[@id=$id]", id=customer_id, namespaces=NS)
    return found[0] if found else None


def customer_email(customer: etree._Element) -> str:
    return customer.findtext("crm:contactPerson/crm:email", namespaces=NS) or ""


def find_customer_by_email(
    tree: etree._ElementTree,
    email: str,
    exclude_customer_id: str | None = None,
) -> etree._Element | None:
    normalized_email = email.strip().lower()
    customers = tree.xpath("/crm:crmData/crm:customers/crm:customer", namespaces=NS)
    for customer in customers:
        if exclude_customer_id and customer.get("id") == exclude_customer_id:
            continue
        if customer_email(customer).strip().lower() == normalized_email:
            return customer
    return None


def get_customer(customer_id: str) -> etree._Element | None:
    return find_customer(parse_xml(), customer_id)


def create_customer(customer_xml: bytes) -> etree._Element:
    tree = parse_xml()
    new_customer = etree.fromstring(customer_xml, parser())
    if new_customer.tag != f"{{{CRM_NS}}}customer":
        raise XmlValidationError("Request body root must be crm:customer.")
    if find_customer(tree, new_customer.get("id")) is not None:
        raise XmlValidationError(f"Customer id already exists: {new_customer.get('id')}")
    duplicate = find_customer_by_email(tree, customer_email(new_customer))
    if duplicate is not None:
        raise XmlConflictError(
            f"Customer email already exists: {customer_email(new_customer)} "
            f"belongs to {duplicate.get('id')}"
        )
    customers_root(tree).append(new_customer)
    save_tree(tree)
    return new_customer


def replace_customer(customer_id: str, customer_xml: bytes) -> etree._Element | None:
    tree = parse_xml()
    current = find_customer(tree, customer_id)
    if current is None:
        return None
    updated = etree.fromstring(customer_xml, parser())
    if updated.tag != f"{{{CRM_NS}}}customer":
        raise XmlValidationError("Request body root must be crm:customer.")
    updated.set("id", customer_id)
    duplicate = find_customer_by_email(tree, customer_email(updated), exclude_customer_id=customer_id)
    if duplicate is not None:
        raise XmlConflictError(
            f"Customer email already exists: {customer_email(updated)} "
            f"belongs to {duplicate.get('id')}"
        )
    current.getparent().replace(current, updated)
    save_tree(tree)
    return updated


def delete_customer(customer_id: str) -> bool:
    tree = parse_xml()
    current = find_customer(tree, customer_id)
    if current is None:
        return False
    current.getparent().remove(current)
    save_tree(tree)
    return True


def transform_report() -> bytes:
    xml = parse_xml()
    transform = etree.XSLT(etree.parse(str(XSLT_FILE)))
    return bytes(transform(xml))


def run_xpath_queries() -> dict[str, list[str]]:
    tree = parse_xml()
    queries = {
        "active_customers": "//crm:customer[@status='active']/crm:companyName/text()",
        "high_value_opportunities": "//crm:opportunity[number(@value) > 40000]/../..//crm:companyName/text()",
        "customers_with_open_tickets": "//crm:customer[crm:supportTickets/crm:ticket[@status!='closed']]/@id",
        "next_actions_due_in_april": "//crm:nextAction[starts-with(@dueDate, '2026-04')]/text()",
        "manager_customer_counts": "/crm:crmData/crm:employees/crm:employee/@id",
    }
    results: dict[str, list[str]] = {}
    for name, query in queries.items():
        values = tree.xpath(query, namespaces=NS)
        results[name] = [str(value) for value in values]
    return results
