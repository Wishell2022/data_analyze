import tempfile
import unittest
from pathlib import Path

import numpy as np

from analysis_service.analysis import (
    AnalysisConfig,
    analyze_file,
    list_candidate_files,
    resolve_input_file,
)


def _container_bits_for(ad_bits: int) -> int:
    if ad_bits <= 8:
        return 8
    if ad_bits <= 16:
        return 16
    if ad_bits <= 32:
        return 32
    return 64


def _write_iq_file(path: Path, real_cube: np.ndarray, imag_cube: np.ndarray, ad_bits: int) -> None:
    container_bits = _container_bits_for(ad_bits)
    dtype = np.dtype(f"<i{container_bits // 8}")
    real_values = real_cube.astype(np.int64, copy=False)
    imag_values = imag_cube.astype(np.int64, copy=False)

    if ad_bits < container_bits:
        modulo = 1 << ad_bits
        real_values = np.where(real_values < 0, real_values + modulo, real_values)
        imag_values = np.where(imag_values < 0, imag_values + modulo, imag_values)

    interleaved = np.empty(real_cube.shape + (2,), dtype=dtype)
    interleaved[..., 0] = real_values.astype(dtype, copy=False)
    interleaved[..., 1] = imag_values.astype(dtype, copy=False)
    interleaved.reshape(-1).tofile(path)


class AnalysisPipelineTests(unittest.TestCase):
    def test_analyze_file_matches_matlab_style_pipeline(self) -> None:
        positions = 3
        sample_points = 4
        tx_count = 2
        rx_count = 3
        phase_accumulations = 2
        channel_count = tx_count * rx_count

        real_cube = np.zeros((positions, sample_points, channel_count, phase_accumulations), dtype=np.int16)
        imag_cube = np.zeros_like(real_cube)

        for position in range(positions):
            for sample_index in range(sample_points):
                for channel_index in range(channel_count):
                    base = position * 100 + sample_index * 10 + channel_index
                    real_cube[position, sample_index, channel_index, 0] = base
                    real_cube[position, sample_index, channel_index, 1] = base + 2
                    imag_cube[position, sample_index, channel_index, 0] = base // 2
                    imag_cube[position, sample_index, channel_index, 1] = base // 2 + 4

        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "synthetic_scan.dat"
            _write_iq_file(file_path, real_cube, imag_cube, ad_bits=16)

            result = analyze_file(
                AnalysisConfig(
                    positions=positions,
                    sample_points=sample_points,
                    tx_count=tx_count,
                    rx_count=rx_count,
                    phase_accumulations=phase_accumulations,
                    ad_bits=16,
                    file_path=str(file_path),
                )
            )

        expected_averaged = real_cube.mean(axis=3) - 1j * imag_cube.mean(axis=3)
        expected_heatmaps = np.abs(np.fft.fft(expected_averaged, axis=1))
        expected_max = expected_heatmaps.max(axis=(1, 2))

        np.testing.assert_allclose(result.averaged_complex, expected_averaged)
        np.testing.assert_allclose(result.heatmaps, expected_heatmaps)
        np.testing.assert_allclose(result.max_per_position, expected_max)
        self.assertEqual(result.channel_count, channel_count)

    def test_analyze_file_sign_extends_values_from_requested_ad_bits(self) -> None:
        real_cube = np.array([[[[-8, -6], [7, 9]]]], dtype=np.int16)
        imag_cube = np.array([[[[3, 5], [-2, -4]]]], dtype=np.int16)

        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "signed_extension.dat"
            _write_iq_file(file_path, real_cube, imag_cube, ad_bits=12)

            result = analyze_file(
                AnalysisConfig(
                    positions=1,
                    sample_points=1,
                    tx_count=1,
                    rx_count=2,
                    phase_accumulations=2,
                    ad_bits=12,
                    file_path=str(file_path),
                )
            )

        expected = real_cube.mean(axis=3) - 1j * imag_cube.mean(axis=3)
        np.testing.assert_allclose(result.averaged_complex, expected)

    def test_analyze_file_expands_channels_to_square_matrix_with_zero_diagonal(self) -> None:
        real_cube = np.array([[[[11], [22]]]], dtype=np.int16)
        imag_cube = np.zeros_like(real_cube)

        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "expanded_grid.dat"
            _write_iq_file(file_path, real_cube, imag_cube, ad_bits=16)

            result = analyze_file(
                AnalysisConfig(
                    positions=1,
                    sample_points=1,
                    tx_count=2,
                    rx_count=1,
                    phase_accumulations=1,
                    ad_bits=16,
                    file_path=str(file_path),
                )
            )

        expected_matrix = np.array([[[[0.0 + 0.0j, 22.0 + 0.0j], [11.0 + 0.0j, 0.0 + 0.0j]]]])
        np.testing.assert_allclose(result.expanded_complex, expected_matrix)

    def test_resolve_input_file_uses_single_dat_file_from_default_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            dat_file = directory / "only_scan.dat"
            dat_file.write_bytes(b"1234")
            (directory / "notes.txt").write_text("ignore me", encoding="utf-8")

            resolved = resolve_input_file(None, directory)

        self.assertEqual(resolved, dat_file.resolve())

    def test_list_candidate_files_returns_sorted_dat_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            for name in ["b_scan.dat", "a_scan.dat", "readme.md"]:
                (directory / name).write_text(name, encoding="utf-8")

            files = list_candidate_files(directory)

        self.assertEqual([path.name for path in files], ["a_scan.dat", "b_scan.dat"])
