from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))
from database import DB_FILE, customer_count, sync_database_from_xml


sync_database_from_xml()
print(f"Synchronized XML data into SQLite database: {DB_FILE}")
print(f"Customer rows: {customer_count()}")
