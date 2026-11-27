"""Rebuild the Stage 2 audit from untouched official CSV bytes; no ML fitting."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/360/air%2Bquality.zip"
META_URL = "https://archive.ics.uci.edu/api/dataset?id=360"
MAPPING = {
    "CO(GT)": "co_gt", "PT08.S1(CO)": "pt08_s1_co", "NMHC(GT)": "nmhc_gt",
    "C6H6(GT)": "c6h6_gt", "PT08.S2(NMHC)": "pt08_s2_nmhc", "NOx(GT)": "nox_gt",
    "PT08.S3(NOx)": "pt08_s3_nox", "NO2(GT)": "no2_gt", "PT08.S4(NO2)": "pt08_s4_no2",
    "PT08.S5(O3)": "pt08_s5_o3", "T": "temperature", "RH": "relative_humidity",
    "AH": "absolute_humidity",
}
BASE = [v for k, v in MAPPING.items() if k not in ("CO(GT)", "NMHC(GT)")]
SENSOR = [v for k, v in MAPPING.items() if k.startswith("PT08") or k in ("T", "RH", "AH")]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def download(url, path):
    if path.exists():
        return
    req = urllib.request.Request(url, headers={"User-Agent": "CO-Research-Audit/1.0"})
    with urllib.request.urlopen(req, timeout=90) as response:
        body = response.read()
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_bytes(body)
    temporary.replace(path)


def acquire(root):
    raw = root / "data/raw"
    archive = raw / "air_quality_official.zip"
    download(URL, archive)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP CRC integrity check failed")
        # Extract only named research inputs; never extract arbitrary ZIP paths.
        for name in ("AirQualityUCI.csv", "AirQualityUCI.xlsx"):
            body = z.read(name)
            path = raw / name
            if path.exists() and path.read_bytes() != body:
                raise ValueError(f"Existing raw file differs from archive: {name}")
            if not path.exists():
                path.write_bytes(body)
    download(META_URL, raw / "uci_metadata.json")
    metadata = json.loads((raw / "uci_metadata.json").read_text())["data"]
    if metadata["uci_id"] != 360:
        raise ValueError("Unexpected UCI metadata dataset ID")
    lock_path = root / "config/source_lock.json"
    if lock_path.exists():
        for name, expected in json.loads(lock_path.read_text()).items():
            if sha(raw / name) != expected:
                raise ValueError(f"Source hash mismatch for {name}; inspect before revising source_lock.json")
    provenance = raw / "acquisition.json"
    if not provenance.exists():
        write_json(provenance, {
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "meaning": "First acquisition/verification in this project; pre-existing files are verified, not redownloaded.",
            "archive_url": URL, "metadata_url": META_URL,
            "files": {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted(raw.iterdir()) if p.is_file()},
        })
    return metadata


def parse_csv(path):
    raw = pd.read_csv(path, sep=";", decimal=",", encoding="utf-8", skip_blank_lines=False)
    blank = raw.isna().all(axis=1)
    empty_columns = raw.columns[raw.isna().all(axis=0)].tolist()
    records = raw.loc[~blank].drop(columns=empty_columns).copy()
    expected = ["Date", "Time"] + list(MAPPING)
    if records.columns.tolist() != expected:
        raise ValueError(f"Unexpected source schema: {records.columns.tolist()}")
    # source_row is a 1-based data-record ordinal, excluding the CSV header.
    records.insert(0, "source_row", records.index + 1)
    timestamp = pd.to_datetime(records["Date"] + " " + records["Time"], format="%d/%m/%Y %H.%M.%S", errors="coerce")
    issues = []
    for idx in records.index[timestamp.isna()]:
        issues.append({"source_row": int(idx + 1), "issue": "invalid_timestamp"})
    for idx in records.index[timestamp.duplicated(keep=False) & timestamp.notna()]:
        issues.append({"source_row": int(idx + 1), "issue": "duplicate_timestamp"})
    clean = records.copy()
    for name in MAPPING:
        # Malformed strings must fail visibly; do not silently turn them into nulls.
        clean[name] = pd.to_numeric(clean[name], errors="raise").replace(-200, np.nan)
        if np.isinf(clean[name].dropna()).any():
            raise ValueError(f"Infinite numeric input in {name}")
    clean = clean.rename(columns=MAPPING)
    clean.insert(1, "timestamp", timestamp)
    clean["hour"] = timestamp.dt.hour.astype("Int64")
    return raw, records, clean, blank, empty_columns, issues


def assign_splits(frame, seed=42):
    frame = frame.sort_values(["timestamp", "source_row"]).copy()
    n_train = len(frame) * 4 // 5
    if n_train < 1 or n_train >= len(frame):
        raise ValueError("At least two eligible records required")
    if frame.timestamp.isna().any() or frame.timestamp.duplicated().any():
        raise ValueError("Splits require unique valid timestamps")
    # SHA-256 ranking gives fixed-size pseudorandom partitions independent of
    # pandas/NumPy RNG versions and input/DataFrame order. It is not Spark randomSplit.
    frame["split_key"] = [hashlib.sha256(f"{seed}|{t:%Y-%m-%dT%H:%M:%S}".encode()).hexdigest() for t in frame.timestamp]
    selected = frame.sort_values(["split_key", "source_row"]).head(n_train).source_row
    frame["split_random"] = np.where(frame.source_row.isin(selected), "train", "test")
    frame["split_chronological"] = ["train"] * n_train + ["test"] * (len(frame) - n_train)
    return frame


def save_csv(frame, path):
    frame.to_csv(path, index=False, date_format="%Y-%m-%d %H:%M:%S", float_format="%.10g", lineterminator="\n")


def audit(root):
    root = Path(root).resolve()
    for name in ("data/raw", "data/prepared", "reports", "config"):
        (root / name).mkdir(parents=True, exist_ok=True)
    metadata = acquire(root)
    raw, records, clean, blank, empty_columns, issues = parse_csv(root / "data/raw/AirQualityUCI.csv")
    reports, prepared = root / "reports", root / "data/prepared"
    save_csv(pd.DataFrame(issues, columns=["source_row", "issue"]), reports / "timestamp_issues.csv")
    if issues:
        raise ValueError("Timestamp ambiguity; see reports/timestamp_issues.csv. Baseline generation stopped.")
    variables = {v["name"]: v for v in metadata["variables"]}
    columns = []
    for name in raw.columns:
        values = raw.loc[~blank, name]
        sentinel = values.eq(-200) if name in MAPPING else pd.Series(False, index=values.index)
        valid = values[values.notna() & ~sentinel]
        info = variables.get(name, {})
        columns.append({
            "column": name, "prepared_name": MAPPING.get(name, ""), "parsed_dtype": str(raw[name].dtype),
            "description": info.get("description") or {"Date": "Observation date", "Time": "Observation time"}.get(name, "Empty CSV export column"),
            "unit": info.get("units") or "not specified", "role": "target" if name == "CO(GT)" else "feature" if MAPPING.get(name) in BASE else "excluded",
            "ordinary_nulls_raw": int(raw[name].isna().sum()),
            "ordinary_nulls_observations": int(values.isna().sum()), "sentinel_minus200": int(sentinel.sum()),
            "missing_observations": int(values.isna().sum() + sentinel.sum()),
            "missing_pct_observations": float(100 * (values.isna().sum() + sentinel.sum()) / len(records)),
            "valid_observations": len(valid),
            "minimum_valid": valid.min() if name in MAPPING and len(valid) else None,
            "maximum_valid": valid.max() if name in MAPPING and len(valid) else None,
        })
    save_csv(pd.DataFrame(columns), reports / "column_audit.csv")
    dictionary = []
    for name in ["Date", "Time"] + list(MAPPING):
        info = variables[name]
        safe = MAPPING.get(name, "timestamp")
        dictionary.append({"raw_column": name, "prepared_column": safe,
                           "description": info.get("description") or ("Observation date, DD/MM/YYYY" if name == "Date" else "Observation time, HH.MM.SS"),
                           "unit": info.get("units") or "not specified by UCI",
                           "uci_declared_type": info.get("type"),
                           "spark_type": "timestamp_ntz (merged Date + Time)" if name in ("Date", "Time") else "double",
                           "paper_baseline_role": "target" if safe == "co_gt" else "PROVISIONAL predictor" if safe in BASE else "excluded; retained for audit",
                           "sensor_weather_role": "target" if safe == "co_gt" else "PROVISIONAL predictor" if safe in SENSOR else "excluded",
                           "missing_encoding": "-200 or empty" if name in MAPPING else "empty"})
    dictionary += [{"raw_column": "derived", "prepared_column": "hour", "description": "Hour of source wall-clock timestamp, integer 0 to 23", "unit": "hour", "spark_type": "integer", "paper_baseline_role": "E2, E5 and E6 only", "sensor_weather_role": "optional feature", "missing_encoding": "invalid timestamps stop preparation"}]
    save_csv(pd.DataFrame(dictionary), reports / "data_dictionary.csv")
    target_valid = clean.co_gt.notna()
    baseline_valid = target_valid & clean[BASE].notna().all(axis=1)
    sensor_valid = target_valid & clean[SENSOR].notna().all(axis=1)
    disposition = pd.DataFrame({"source_row": raw.index + 1, "status": "empty_export_row"}, index=raw.index)
    disposition.loc[clean.index, "status"] = np.where(~target_valid, "missing_target", np.where(~baseline_valid, "missing_baseline_predictor", "retained_baseline"))
    disposition["missing_baseline_predictors"] = ""
    disposition.loc[clean.index, "missing_baseline_predictors"] = clean[BASE].isna().apply(lambda row: "|".join(row.index[row]), axis=1)
    save_csv(disposition, reports / "row_disposition.csv")
    # The all-observations file retains missing values for audit only, never as implicit model input.
    save_csv(clean.drop(columns=["Date", "Time"]), prepared / "observations.csv")
    split_summary, cohorts = [], {}
    for name, mask, features in (("baseline", baseline_valid, BASE), ("sensor_only", sensor_valid, SENSOR)):
        frame = assign_splits(clean.loc[mask, ["source_row", "timestamp", "hour", "co_gt"] + features])
        save_csv(frame, prepared / f"{name}_rows.csv")
        cohorts[name] = {"rows": len(frame), "predictors_without_hour": features, "predictors_with_hour": features + ["hour"], "zero_targets": int(frame.co_gt.eq(0).sum())}
        for mode in ("random", "chronological"):
            for partition in ("train", "test"):
                group = frame.loc[frame[f"split_{mode}"] == partition]
                split_summary.append({"cohort": name, "split": mode, "partition": partition, "rows": len(group), "first_timestamp": group.timestamp.min().isoformat(), "last_timestamp": group.timestamp.max().isoformat(), "target_mean": float(group.co_gt.mean()), "target_std_sample": float(group.co_gt.std()), "target_min": float(group.co_gt.min()), "target_max": float(group.co_gt.max()), "source_row_membership_sha256": hashlib.sha256("\n".join(map(str, sorted(group.source_row))).encode()).hexdigest()})
    save_csv(pd.DataFrame(split_summary), reports / "split_summary.csv")
    timestamps = clean.timestamp
    sorted_times = timestamps.sort_values()
    gaps = sorted_times.diff().dropna()
    missing_grid = pd.date_range(sorted_times.min(), sorted_times.max(), freq="h").difference(sorted_times)
    save_csv(pd.DataFrame({"timestamp": missing_grid}), reports / "missing_hours.csv")
    # XLSX is a cross-check only; CSV remains authoritative, even when values differ.
    excel = pd.read_excel(root / "data/raw/AirQualityUCI.xlsx", engine="openpyxl")
    excel_ts = pd.to_datetime(excel.Date.astype(str) + " " + excel.Time.astype(str), format="%Y-%m-%d %H:%M:%S")
    same_timestamps = timestamps.reset_index(drop=True).equals(excel_ts)
    excel_differences = []
    if same_timestamps:
        for name in MAPPING:
            a = records[name].to_numpy(dtype=float)
            b = excel[name].to_numpy(dtype=float)
            valid = np.isfinite(a) & np.isfinite(b) & (a != -200) & (b != -200)
            excel_differences.append({"column": name, "comparable_values": int(valid.sum()), "differing_values_at_1e_minus_9": int((np.abs(a[valid] - b[valid]) > 1e-9).sum()), "max_absolute_difference": float(np.max(np.abs(a[valid] - b[valid]))) if valid.any() else None, "sentinel_mask_disagreements": int(((a == -200) != (b == -200)).sum())})
    save_csv(pd.DataFrame(excel_differences), reports / "xlsx_comparison.csv")
    protocol = json.loads((root / "config/baseline_protocol.json").read_text())
    if protocol["features"] != BASE or protocol["sensor_features"] != SENSOR or protocol["seed"] != 42:
        raise ValueError("Protocol and implementation disagree; revise both with a new protocol version")
    manifest = {
        "schema_version": 1, "stage": "2", "status": "executed; provisional paper approximation; no models fitted",
        "dataset": {"name": "UCI Air Quality", "id": 360, "doi": "10.24432/C59K5F", "archive_url": URL},
        "source_files": {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted((root / "data/raw").iterdir()) if p.is_file() and p.name != "acquisition.json"},
        "counts": {"raw_rows": len(raw), "raw_columns": len(raw.columns), "empty_rows": int(blank.sum()), "empty_columns": empty_columns, "observations": len(clean), "meaningful_columns_including_date_time_and_target": len(records.columns) - 1, "uci_claimed_instances": metadata["num_instances"], "uci_claimed_features": metadata["num_features"], "missing_co_targets": int((~target_valid).sum()), "valid_co_targets": int(target_valid.sum()), "baseline_predictor_exclusions_after_target_filter": int((target_valid & ~baseline_valid).sum())},
        "timestamps": {"first": timestamps.min().isoformat(), "last": timestamps.max().isoformat(), "invalid": 0, "duplicates": 0, "source_monotonic_increasing": bool(timestamps.is_monotonic_increasing), "non_hourly_adjacent_intervals": int(gaps.ne(pd.Timedelta(hours=1)).sum()), "missing_grid_hours": len(missing_grid), "hour_values": sorted(map(int, clean.hour.unique())), "timezone": "unspecified source wall-clock time; no UTC conversion or DST correction", "spark_parse_format": "yyyy-MM-dd HH:mm:ss", "spark_timestamp_recommendation": "TIMESTAMP_NTZ; otherwise document session timezone and preserve wall-clock hour"},
        "xlsx_check": {"rows": len(excel), "columns": len(excel.columns), "timestamps_identical": bool(same_timestamps), "numeric_identity": "See xlsx_comparison.csv; do not substitute XLSX for CSV"},
        "cohorts": cohorts, "split_summary": split_summary, "protocol": protocol,
        "discrepancies": ["Raw 9471 x 17 includes 114 empty rows and two empty columns in the acquired CSV.", "Observed nonempty CSV count is 9357; UCI metadata says 9358. Cause is unverified; no row is invented.", "Observed timestamps end April 4, 2005; UCI prose says February 2005.", "UCI API structured fields say no missing values, but its prose documents -200 and the CSV contains them.", "UCI count of 15 variables includes Date, Time and CO target; it is not 15 model predictors."],
        "software": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__, "openpyxl": __import__("openpyxl").__version__},
        "code_sha256": sha(Path(__file__)), "protocol_sha256": sha(root / "config/baseline_protocol.json"),
        "artifacts": {str(p.relative_to(root)): {"sha256": sha(p), "bytes": p.stat().st_size} for folder in (prepared, reports) for p in sorted(folder.glob("*.csv"))},
    }
    write_json(reports / "dataset_manifest.json", manifest)
    lines = ["# Stage 2 — executed dataset audit", "", "All counts below were measured from the preserved official CSV. No model was trained.", "", "| Check | Observed result |", "|---|---:|",
             f"| Raw CSV | {len(raw):,} rows × {len(raw.columns)} columns |", f"| Empty export rows | {int(blank.sum())} |", f"| Empty export columns | {len(empty_columns)} |", f"| Hourly observations | {len(clean):,} |", f"| Missing CO targets | {int((~target_valid).sum()):,} |", f"| Valid CO targets | {int(target_valid.sum()):,} |", f"| Complete-case baseline | {int(baseline_valid.sum()):,} |", f"| Complete-case sensor/weather cohort | {int(sensor_valid.sum()):,} |", "",
             f"Coverage: {timestamps.min()} through {timestamps.max()} (source wall-clock time). No invalid or duplicate timestamps; {len(missing_grid)} missing hours on the original observation grid. Filtering creates gaps in the modeling cohorts; do not treat adjacent retained rows as adjacent hours.", "", "## Fixed partitions", "", "| Cohort | Policy | Train | Test |", "|---|---|---:|---:|"]
    for name in cohorts:
        for mode in ("random", "chronological"):
            counts = {x["partition"]: x["rows"] for x in split_summary if x["cohort"] == name and x["split"] == mode}
            lines.append(f"| {name} | {mode} | {counts['train']:,} | {counts['test']:,} |")
    lines += ["", "## Interpretation", "", "The baseline uses 11 predictors plus Hour only for the three Hour experiments. NMHC is excluded because it is extremely sparse. Complete-case deletion retains a shared cohort for all six paper approximations. Feature selection and deletion scope are project assumptions, not recovered KNIME settings.", "", "The sensor/weather cohort uses eight predictors and excludes all reference-analyzer pollutant inputs. It is still same-time estimation, not future forecasting. Its larger sample means scores cannot isolate the effect of feature removal; use the common baseline cohort for that ablation.", "", "The random partition is the provisional paper comparison. The chronological partition measures later-period estimation and must be reported separately. Scaling is deferred to PySpark and fitted on training rows only. No imputation or normalization was performed in Stage 2.", "", "## Source discrepancies", ""] + [f"- {item}" for item in manifest["discrepancies"]] + ["", "The official XLSX has matching timestamps but different numeric precision. The CSV is authoritative. SHA-256 values document bytes and detect changes; they are not publisher-signed checksums.", "", "See column_audit.csv for missingness and valid ranges, row_disposition.csv for every original row, dataset_manifest.json for full provenance, and ../docs/baseline_protocol.md for assumptions.", ""]
    (reports / "audit_summary.md").write_text("\n".join(lines), encoding="utf-8")
    return manifest


def package(root):
    root = Path(root).resolve()
    destination = root.parent / f"{root.name}.zip"
    files = [path for path in sorted(root.rglob("*")) if path.is_file()
             and path.name != "CHECKSUMS.sha256"
             and not any(part.startswith(".") or part == "__pycache__" for part in path.relative_to(root).parts)]
    (root / "CHECKSUMS.sha256").write_text("".join(f"{sha(path)}  {path.relative_to(root).as_posix()}\n" for path in files), encoding="utf-8")
    # Fixed ZIP entry timestamps and ordering make packaging deterministic for identical input bytes.
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(root.rglob("*")):
            if not path.is_file() or any(part.startswith(".") or part == "__pycache__" for part in path.relative_to(root).parts):
                continue
            info = zipfile.ZipInfo(str(path.relative_to(root.parent)), date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes())
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--package", action="store_true")
    args = parser.parse_args()
    manifest = audit(args.root)
    print(json.dumps({"counts": manifest["counts"], "cohorts": manifest["cohorts"]}, indent=2))
    if args.package:
        print(f"Package: {package(args.root)}")


if __name__ == "__main__":
    main()
