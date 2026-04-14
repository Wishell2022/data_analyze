import tempfile
import unittest
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from analysis_service.app import create_app


def _write_demo_file(path: Path) -> None:
    real = np.array([1, 3, 5, 7], dtype=np.int16)
    imag = np.array([2, 4, 6, 8], dtype=np.int16)
    interleaved = np.empty(real.size * 2, dtype=np.int16)
    interleaved[0::2] = real
    interleaved[1::2] = imag
    interleaved.tofile(path)


class WebAppTests(unittest.TestCase):
    def test_index_page_loads_with_toolbar_layout_and_chart_titles(self) -> None:
        client = TestClient(create_app(Path.cwd()))

        response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('class="toolbar panel"', response.text)
        self.assertIn('class="results panel hidden"', response.text)
        self.assertIn("最大幅度曲线", response.text)
        self.assertIn("FFT 热力图", response.text)
        self.assertIn("横轴：位置索引", response.text)
        self.assertIn("纵轴：幅度值", response.text)
        self.assertIn("横轴：通道索引", response.text)
        self.assertIn("纵轴：频率索引", response.text)
        self.assertIn("横轴：当前切片索引", response.text)
        self.assertIn("纵轴：数值", response.text)
        self.assertIn("索引切片查看器", response.text)
        self.assertIn('id="slice-chart"', response.text)
        self.assertIn("展开通道矩阵图", response.text)
        self.assertIn("横轴：发射天线", response.text)
        self.assertIn("纵轴：接收天线", response.text)
        self.assertIn('id="matrix-viewer"', response.text)
        self.assertIn('id="matrix-frequency-index"', response.text)
        self.assertIn('id="matrix-position-index"', response.text)
        self.assertIn('id="matrix-keyboard-target"', response.text)
        self.assertIn('id="matrix-selection-status"', response.text)
        self.assertIn("点击矩阵查看对应的 x坐标、y坐标和值。", response.text)
        self.assertIn('id="matrix-heatmap" width="900" height="900"', response.text)

    def test_files_endpoint_lists_dat_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            (directory / "demo_b.dat").write_bytes(b"1")
            (directory / "demo_a.dat").write_bytes(b"1")

            client = TestClient(create_app(directory))
            response = client.get("/api/files")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["name"] for item in response.json()["files"]],
            ["demo_a.dat", "demo_b.dat"],
        )

    def test_analyze_endpoint_returns_summary_heatmaps_and_slice_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            file_path = directory / "demo_scan.dat"
            _write_demo_file(file_path)

            client = TestClient(create_app(directory))
            response = client.post(
                "/api/analyze",
                json={
                    "positions": 1,
                    "sample_points": 1,
                    "tx_count": 1,
                    "rx_count": 4,
                    "phase_accumulations": 1,
                    "ad_bits": 16,
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["resolved_file_path"], str(file_path.resolve()))
        self.assertEqual(payload["positions"], 1)
        self.assertEqual(payload["sample_points"], 1)
        self.assertEqual(payload["tx_count"], 1)
        self.assertEqual(payload["rx_count"], 4)
        self.assertEqual(payload["channel_count"], 4)
        np.testing.assert_allclose(payload["max_per_position"], [10.630146026611328])
        np.testing.assert_allclose(
            payload["heatmaps"],
            [[[2.2360680103302, 5.0, 7.8102498054504395, 10.630146026611328]]],
        )
        np.testing.assert_allclose(payload["averaged_real"], [[[1.0, 3.0, 5.0, 7.0]]])
        np.testing.assert_allclose(
            payload["averaged_imag"], [[[-2.0, -4.0, -6.0, -8.0]]]
        )
        np.testing.assert_allclose(
            payload["expanded_real"],
            [[[[0.0], [1.0], [3.0], [5.0], [7.0]]]],
        )
