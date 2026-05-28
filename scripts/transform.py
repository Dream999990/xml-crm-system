from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))
from xml_service import transform_report


output = Path("output/customer_report.html")
output.parent.mkdir(exist_ok=True)
output.write_bytes(transform_report())
print(f"Wrote {output}")
