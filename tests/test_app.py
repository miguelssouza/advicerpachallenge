from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import TestCase, mock

import pandas as pd
import urllib.error

from rpachallenge.robot import (
    FIELD_LOCATORS,
    WorkflowConfig,
    ensure_url_reachable,
    load_dataset,
    run_workflow,
)


class LoadDatasetTests(TestCase):
    def _write_excel(self, rows: list[dict[str, str]]) -> Path:
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp_file:
            path = Path(tmp_file.name)
        dataframe = pd.DataFrame(rows)
        dataframe.to_excel(path, index=False)
        return path

    def test_load_dataset_returns_records(self) -> None:
        sample_row = {column: f"value_{i}" for i, column in enumerate(FIELD_LOCATORS)}
        path = self._write_excel([sample_row])
        try:
            records = load_dataset(path)
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(records, [sample_row])

    def test_load_dataset_raises_for_missing_columns(self) -> None:
        missing_columns_row = {"First Name": "John"}
        path = self._write_excel([missing_columns_row])
        try:
            with self.assertRaises(ValueError):
                load_dataset(path)
        finally:
            path.unlink(missing_ok=True)


class EnsureUrlReachableTests(TestCase):
    def test_ensure_url_reachable_success(self) -> None:
        class DummyResponse:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                return False

        with mock.patch(
            "rpachallenge.robot.urllib.request.urlopen", return_value=DummyResponse()
        ) as urlopen_mock:
            ensure_url_reachable("https://example.com", timeout=3)
        urlopen_mock.assert_called_once_with("https://example.com", timeout=3)

    def test_ensure_url_reachable_failure(self) -> None:
        with mock.patch(
            "rpachallenge.robot.urllib.request.urlopen",
            side_effect=urllib.error.URLError("boom"),
        ):
            with self.assertRaises(ConnectionError):
                ensure_url_reachable("https://invalid.local", timeout=1)


class WorkflowDryRunTests(TestCase):
    @mock.patch("rpachallenge.robot.create_driver")
    @mock.patch("rpachallenge.robot.ensure_url_reachable")
    @mock.patch("rpachallenge.robot.load_dataset")
    def test_workflow_dry_run_skips_driver(
        self,
        load_dataset_mock: mock.MagicMock,
        ensure_url_mock: mock.MagicMock,
        create_driver_mock: mock.MagicMock,
    ) -> None:
        sample_row = {column: "value" for column in FIELD_LOCATORS}
        load_dataset_mock.return_value = [sample_row]
        ensure_url_mock.return_value = None
        config = WorkflowConfig(
            data_source="local.xlsx",
            dry_run=True,
        )
        run_workflow(config)
        create_driver_mock.assert_not_called()
        self.assertGreaterEqual(ensure_url_mock.call_count, 1)
