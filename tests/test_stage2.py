import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import stage2_audit as audit

ROOT = Path(__file__).resolve().parents[1]


class Stage2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.records, cls.clean, cls.blank, cls.empty, cls.issues = audit.parse_csv(ROOT / "data/raw/AirQualityUCI.csv")
        cls.baseline = pd.read_csv(ROOT / "data/prepared/baseline_rows.csv", parse_dates=["timestamp"])

    def test_official_snapshot_integrity(self):
        for name, expected in json.loads((ROOT / "config/source_lock.json").read_text()).items():
            self.assertEqual(audit.sha(ROOT / "data/raw" / name), expected)

    def test_export_artifacts_and_measured_counts(self):
        self.assertEqual(self.raw.shape, (9471, 17))
        self.assertEqual(int(self.blank.sum()), 114)
        self.assertEqual(self.empty, ["Unnamed: 15", "Unnamed: 16"])
        self.assertEqual(len(self.clean), 9357)
        self.assertEqual(int(self.clean.co_gt.notna().sum()), 7674)
        self.assertEqual(int(self.clean.nmhc_gt.isna().sum()), 8443)

    def test_decimal_and_sentinel_handling(self):
        self.assertEqual(self.clean.iloc[0].co_gt, 2.6)
        for raw_name, clean_name in audit.MAPPING.items():
            self.assertFalse(self.clean[clean_name].eq(-200).any())
            expected = self.records[raw_name].isna() | self.records[raw_name].eq(-200)
            self.assertTrue(self.clean[clean_name].isna().equals(expected))

    def test_original_hour_grid(self):
        self.assertEqual(self.issues, [])
        self.assertTrue(self.clean.timestamp.is_monotonic_increasing)
        self.assertFalse(self.clean.timestamp.duplicated().any())
        self.assertTrue(self.clean.timestamp.diff().dropna().eq(pd.Timedelta(hours=1)).all())
        self.assertEqual(set(self.clean.hour), set(range(24)))

    def test_baseline_is_exact_complete_case_cohort(self):
        expected = self.clean.dropna(subset=["co_gt"] + audit.BASE)
        self.assertEqual(len(self.baseline), 6941)
        self.assertEqual(set(self.baseline.source_row), set(expected.source_row))
        self.assertFalse(self.baseline[["co_gt"] + audit.BASE].isna().any().any())
        self.assertEqual(self.baseline.columns.tolist(), ["source_row", "timestamp", "hour", "co_gt"] + audit.BASE + ["split_key", "split_random", "split_chronological"])

    def test_sensor_cohort_and_feature_whitelist(self):
        sensor = pd.read_csv(ROOT / "data/prepared/sensor_only_rows.csv")
        self.assertEqual(len(sensor), 7344)
        self.assertTrue(set(self.baseline.source_row).issubset(set(sensor.source_row)))
        self.assertFalse(set(["co_gt", "nox_gt", "no2_gt", "c6h6_gt", "nmhc_gt", "source_row", "timestamp", "split_key"]) & set(audit.SENSOR))
        self.assertNotIn("co_gt", audit.BASE)

    def test_partitions_are_disjoint_and_exhaustive(self):
        all_rows = set(self.baseline.source_row)
        for mode in ("random", "chronological"):
            train = self.baseline.loc[self.baseline[f"split_{mode}"] == "train"]
            test = self.baseline.loc[self.baseline[f"split_{mode}"] == "test"]
            self.assertEqual((len(train), len(test)), (5552, 1389))
            self.assertFalse(set(train.source_row) & set(test.source_row))
            self.assertEqual(set(train.source_row) | set(test.source_row), all_rows)
            if mode == "chronological":
                self.assertLess(train.timestamp.max(), test.timestamp.min())

    def test_split_is_independent_of_input_order_and_target_values(self):
        original = audit.assign_splits(self.baseline)
        changed = self.baseline.sample(frac=1, random_state=7).copy()
        changed["co_gt"] = -9999
        other = audit.assign_splits(changed)
        for name in ("split_key", "split_random", "split_chronological"):
            pd.testing.assert_series_equal(original.set_index("source_row")[name], other.set_index("source_row")[name])

    def test_duplicate_timestamps_fail_closed(self):
        bad = self.baseline.head(3).copy()
        bad.loc[bad.index[1], "timestamp"] = bad.iloc[0].timestamp
        with self.assertRaisesRegex(ValueError, "unique valid timestamps"):
            audit.assign_splits(bad)

    def test_invalid_timestamp_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            bad = self.raw.head(3).copy()
            bad.loc[0, "Date"] = "31/02/2004"
            bad.to_csv(path, sep=";", decimal=",", index=False)
            *_, issues = audit.parse_csv(path)
            self.assertIn({"source_row": 1, "issue": "invalid_timestamp"}, issues)

    def test_malformed_numeric_value_is_not_silently_imputed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            bad = self.raw.head(3).copy()
            bad["T"] = bad["T"].astype(object)
            bad.loc[0, "T"] = "broken"
            bad.to_csv(path, sep=";", decimal=",", index=False)
            with self.assertRaises(ValueError):
                audit.parse_csv(path)

    def test_modified_raw_file_is_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "data/raw", root / "data/raw")
            shutil.copytree(ROOT / "config", root / "config")
            path = root / "data/raw/AirQualityUCI.csv"
            body = path.read_bytes() + b"modified"
            path.write_bytes(body)
            with self.assertRaisesRegex(ValueError, "differs from archive"):
                audit.acquire(root)
            self.assertEqual(path.read_bytes(), body)

    def test_rerun_reproduces_prepared_data_audits_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "data/raw", root / "data/raw")
            shutil.copytree(ROOT / "config", root / "config")
            raw_hashes = {p.name: audit.sha(p) for p in (root / "data/raw").iterdir()}
            audit.audit(root)
            first = {str(p.relative_to(root)): audit.sha(p) for folder in (root / "reports", root / "data/prepared") for p in folder.iterdir()}
            audit.audit(root)
            second = {str(p.relative_to(root)): audit.sha(p) for folder in (root / "reports", root / "data/prepared") for p in folder.iterdir()}
            self.assertEqual(first, second)
            self.assertEqual(raw_hashes, {p.name: audit.sha(p) for p in (root / "data/raw").iterdir()})


if __name__ == "__main__":
    unittest.main()
