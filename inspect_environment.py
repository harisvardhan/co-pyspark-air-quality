"""Read-only runtime inspection; never installs software or starts Spark."""
import importlib.metadata
import json
import platform
import shutil
import subprocess
from pathlib import Path


def inspect():
    packages = {}
    for name in ("pandas", "numpy", "openpyxl", "pyspark"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    java = shutil.which("java")
    java_version = None
    if java:
        result = subprocess.run([java, "-version"], capture_output=True, text=True, timeout=15)
        java_version = (result.stderr or result.stdout).strip()
    return {"scope": "Current execution environment; not the user's laptop",
            "platform": platform.platform(), "python": platform.python_version(),
            "os_release": Path("/etc/os-release").read_text() if Path("/etc/os-release").exists() else None,
            "java_executable": java, "java_version": java_version, "packages": packages,
            "stage2_ready": all(packages[k] for k in ("pandas", "numpy", "openpyxl")),
            "stage3_spark_installed": packages["pyspark"] is not None,
            "recommendation": "PROVISIONAL: Python 3.12, Java 21 and PySpark 4.0.1 in a virtual environment; local[2], 2g driver memory. No Spark was installed or started in Stage 2."}


if __name__ == "__main__":
    result = inspect()
    destination = Path(__file__).resolve().parent / "reports/environment.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
