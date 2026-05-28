from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))
from xml_service import validate_dtd


path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/crm_data.xml")
valid, errors = validate_dtd(path)
print(f"{path}: {'DTD VALID' if valid else 'DTD INVALID'}")
for error in errors:
    print(f"- {error}")
