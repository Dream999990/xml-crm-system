from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent.parent / "app"))
from xml_service import run_xpath_queries


for name, values in run_xpath_queries().items():
    print(f"\n{name}")
    for value in values:
        print(f"- {value}")
