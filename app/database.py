from __future__ import annotations

import sqlite3
from pathlib import Path

from lxml import etree

from xml_service import BASE_DIR, CRM_NS, DATA_FILE, NS, parse_xml

DB_FILE = BASE_DIR / "db" / "crm.sqlite"


def connect(db_path: Path = DB_FILE) -> sqlite3.Connection:
    db_path.parent.mkdir(exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        DROP TABLE IF EXISTS tickets;
        DROP TABLE IF EXISTS opportunities;
        DROP TABLE IF EXISTS interactions;
        DROP TABLE IF EXISTS customers;
        DROP TABLE IF EXISTS employees;

        CREATE TABLE employees (
          id TEXT PRIMARY KEY,
          name TEXT NOT NULL,
          role TEXT NOT NULL
        );

        CREATE TABLE customers (
          id TEXT PRIMARY KEY,
          status TEXT NOT NULL,
          company_name TEXT NOT NULL,
          first_name TEXT NOT NULL,
          last_name TEXT NOT NULL,
          email TEXT NOT NULL,
          phone TEXT NOT NULL,
          industry TEXT NOT NULL,
          country TEXT NOT NULL,
          city TEXT NOT NULL,
          created_at TEXT NOT NULL,
          account_manager_id TEXT NOT NULL REFERENCES employees(id)
        );

        CREATE TABLE interactions (
          id TEXT PRIMARY KEY,
          customer_id TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
          type TEXT NOT NULL,
          date TEXT NOT NULL,
          employee_id TEXT NOT NULL REFERENCES employees(id),
          summary TEXT NOT NULL,
          next_action TEXT,
          next_action_due_date TEXT
        );

        CREATE TABLE opportunities (
          id TEXT PRIMARY KEY,
          customer_id TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
          stage TEXT NOT NULL,
          value REAL NOT NULL,
          currency TEXT NOT NULL,
          expected_close_date TEXT NOT NULL
        );

        CREATE TABLE tickets (
          id TEXT PRIMARY KEY,
          customer_id TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
          priority TEXT NOT NULL,
          status TEXT NOT NULL,
          opened_at TEXT NOT NULL,
          title TEXT NOT NULL
        );
        """
    )


def sync_database_from_xml(xml_path: Path = DATA_FILE, db_path: Path = DB_FILE) -> None:
    tree = parse_xml(xml_path)
    with connect(db_path) as connection:
        create_schema(connection)

        for employee in tree.xpath("/crm:crmData/crm:employees/crm:employee", namespaces=NS):
            connection.execute(
                "INSERT INTO employees (id, name, role) VALUES (?, ?, ?)",
                (
                    employee.get("id"),
                    employee.findtext("crm:name", namespaces=NS),
                    employee.findtext("crm:role", namespaces=NS),
                ),
            )

        for customer in tree.xpath("/crm:crmData/crm:customers/crm:customer", namespaces=NS):
            contact = customer.find("crm:contactPerson", namespaces=NS)
            connection.execute(
                """
                INSERT INTO customers (
                  id, status, company_name, first_name, last_name, email, phone,
                  industry, country, city, created_at, account_manager_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    customer.get("id"),
                    customer.get("status"),
                    customer.findtext("crm:companyName", namespaces=NS),
                    contact.findtext("crm:firstName", namespaces=NS),
                    contact.findtext("crm:lastName", namespaces=NS),
                    contact.findtext("crm:email", namespaces=NS),
                    contact.findtext("crm:phone", namespaces=NS),
                    customer.findtext("crm:industry", namespaces=NS),
                    customer.findtext("crm:country", namespaces=NS),
                    customer.findtext("crm:city", namespaces=NS),
                    customer.findtext("crm:createdAt", namespaces=NS),
                    customer.find("crm:accountManager", namespaces=NS).get("ref"),
                ),
            )

            for interaction in customer.xpath("crm:interactions/crm:interaction", namespaces=NS):
                next_action = interaction.find("crm:nextAction", namespaces=NS)
                connection.execute(
                    """
                    INSERT INTO interactions (
                      id, customer_id, type, date, employee_id, summary,
                      next_action, next_action_due_date
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        interaction.get("id"),
                        customer.get("id"),
                        interaction.get("type"),
                        interaction.get("date"),
                        interaction.get("employeeRef"),
                        interaction.findtext("crm:summary", namespaces=NS),
                        next_action.text if next_action is not None else None,
                        next_action.get("dueDate") if next_action is not None else None,
                    ),
                )

            for opportunity in customer.xpath("crm:opportunities/crm:opportunity", namespaces=NS):
                connection.execute(
                    """
                    INSERT INTO opportunities (
                      id, customer_id, stage, value, currency, expected_close_date
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        opportunity.get("id"),
                        customer.get("id"),
                        opportunity.get("stage"),
                        float(opportunity.get("value")),
                        opportunity.get("currency"),
                        opportunity.get("expectedCloseDate"),
                    ),
                )

            for ticket in customer.xpath("crm:supportTickets/crm:ticket", namespaces=NS):
                connection.execute(
                    """
                    INSERT INTO tickets (id, customer_id, priority, status, opened_at, title)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ticket.get("id"),
                        customer.get("id"),
                        ticket.get("priority"),
                        ticket.get("status"),
                        ticket.get("openedAt"),
                        ticket.findtext("crm:title", namespaces=NS),
                    ),
                )


def customer_count(db_path: Path = DB_FILE) -> int:
    with connect(db_path) as connection:
        row = connection.execute("SELECT COUNT(*) AS total FROM customers").fetchone()
        return int(row["total"])


def customers_from_database_xml(db_path: Path = DB_FILE) -> bytes:
    if not db_path.exists():
        sync_database_from_xml(db_path=db_path)

    root = etree.Element(f"{{{CRM_NS}}}databaseCustomers", nsmap={"crm": CRM_NS})
    with connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT c.id, c.status, c.company_name, c.industry, c.city,
                   e.name AS account_manager,
                   COALESCE(SUM(o.value), 0) AS pipeline_value
            FROM customers c
            JOIN employees e ON e.id = c.account_manager_id
            LEFT JOIN opportunities o ON o.customer_id = c.id
            GROUP BY c.id
            ORDER BY c.company_name
            """
        ).fetchall()
        for row in rows:
            customer = etree.SubElement(root, f"{{{CRM_NS}}}databaseCustomer")
            for key in row.keys():
                etree.SubElement(customer, f"{{{CRM_NS}}}{key}").text = str(row[key])

    return etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")
