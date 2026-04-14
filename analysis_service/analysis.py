from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class AnalysisConfig:
    positions: int
    sample_points: int
    tx_count: int
    rx_count: int
    phase_accumulations: int
    ad_bits: int
    file_path: str | None = None

    @property
    def channel_count(self) -> int:
        return self.tx_count * self.rx_count


@dataclass(frozen=True)
class AnalysisResult:
    resolved_file_path: str
    positions: int
    sample_points: int
    tx_count: int
    rx_count: int
    channel_count: int
    averaged_complex: np.ndarray
    expanded_complex: np.ndarray
    heatmaps: np.ndarray
    max_per_position: np.ndarray


def _container_bits_for(ad_bits: int) -> int:
    if ad_bits <= 0:
        raise ValueError("AD 位数必须是正整数。")
    if ad_bits <= 8:
        return 8
    if ad_bits <= 16:
        return 16
    if ad_bits <= 32:
        return 32
    if ad_bits <= 64:
        return 64
    raise ValueError("当前仅支持不超过 64 位的 AD 数据。")


def _signed_dtype_for(bits: int) -> np.dtype:
    return np.dtype(f"<i{bits // 8}")


def _normalize_directory(directory: Path | str | None) -> Path:
    if directory is None:
        return Path.cwd().resolve()
    return Path(directory).expanduser().resolve()


def _normalize_path(file_path: str | None, base_directory: Path) -> Path | None:
    if not file_path:
        return None

    path = Path(file_path).expanduser()
    if not path.is_absolute():
        path = base_directory / path
    return path.resolve()


def _sign_extend(values: np.ndarray, ad_bits: int) -> np.ndarray:
    container_bits = values.dtype.itemsize * 8
    if ad_bits >= container_bits:
        return values.astype(np.int64, copy=False)

    mask = (1 << ad_bits) - 1
    sign_bit = 1 << (ad_bits - 1)
    widened = values.astype(np.int64, copy=False) & mask
    return np.where(widened & sign_bit, widened - (1 << ad_bits), widened)


def _expand_channel_grid(
    averaged_complex: np.ndarray,
    rx_count: int,
    tx_count: int,
) -> np.ndarray:
    sample_points = averaged_complex.shape[1]
    positions = averaged_complex.shape[0]
    matlab_layout = np.transpose(averaged_complex, (1, 2, 0))
    reshaped = np.reshape(
        matlab_layout,
        (sample_points, rx_count, tx_count, positions),
        order="F",
    )
    expanded = np.zeros(
        (sample_points, rx_count + 1, tx_count, positions),
        dtype=averaged_complex.dtype,
    )

    for tx_index in range(tx_count):
        for expanded_rx_index in range(rx_count + 1):
            if expanded_rx_index == tx_index:
                continue

            source_rx_index = (
                expanded_rx_index
                if expanded_rx_index < tx_index
                else expanded_rx_index - 1
            )
            if 0 <= source_rx_index < rx_count:
                expanded[:, expanded_rx_index, tx_index, :] = reshaped[
                    :,
                    source_rx_index,
                    tx_index,
                    :,
                ]

    return np.transpose(expanded, (3, 0, 1, 2))


def list_candidate_files(directory: Path | str | None = None) -> list[Path]:
    search_directory = _normalize_directory(directory)
    if not search_directory.exists():
        raise FileNotFoundError(f"目录不存在: {search_directory}")
    if not search_directory.is_dir():
        raise NotADirectoryError(f"不是目录: {search_directory}")

    return sorted(search_directory.glob("*.dat"), key=lambda path: path.name.lower())


def resolve_input_file(file_path: str | None, default_directory: Path | str | None = None) -> Path:
    base_directory = _normalize_directory(default_directory)
    explicit_path = _normalize_path(file_path, base_directory)

    if explicit_path is not None:
        if not explicit_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {explicit_path}")
        return explicit_path

    candidates = list_candidate_files(base_directory)
    if not candidates:
        raise FileNotFoundError(
            f"在目录 {base_directory} 中没有找到 .dat 文件，请输入文件路径。"
        )
    if len(candidates) > 1:
        raise ValueError(
            f"目录 {base_directory} 中存在多个 .dat 文件，请手动选择具体文件。"
        )
    return candidates[0].resolve()


def analyze_file(
    config: AnalysisConfig,
    default_directory: Path | str | None = None,
) -> AnalysisResult:
    if min(
        config.positions,
        config.sample_points,
        config.tx_count,
        config.rx_count,
        config.phase_accumulations,
        config.ad_bits,
    ) <= 0:
        raise ValueError("所有输入参数都必须是正整数。")

    resolved_file = resolve_input_file(config.file_path, default_directory)
    container_bits = _container_bits_for(config.ad_bits)
    dtype = _signed_dtype_for(container_bits)
    raw_values = np.fromfile(resolved_file, dtype=dtype)

    expected_scalar_count = (
        config.positions
        * config.sample_points
        * config.channel_count
        * config.phase_accumulations
        * 2
    )

    if raw_values.size != expected_scalar_count:
        raise ValueError(
            "文件数据量与输入参数不匹配。"
            f" 期望 {expected_scalar_count} 个标量值，实际读取 {raw_values.size} 个。"
        )

    signed_values = _sign_extend(raw_values, config.ad_bits)
    iq_pairs = signed_values.reshape(
        config.positions,
        config.sample_points,
        config.channel_count,
        config.phase_accumulations,
        2,
    )

    complex_cube = iq_pairs[..., 0] - 1j * iq_pairs[..., 1]
    averaged_complex = complex_cube.mean(axis=3)
    expanded_complex = _expand_channel_grid(
        averaged_complex,
        config.rx_count,
        config.tx_count,
    )
    heatmaps = np.abs(np.fft.fft(averaged_complex, axis=1)).astype(np.float32, copy=False)
    max_per_position = heatmaps.max(axis=(1, 2)).astype(np.float32, copy=False)

    return AnalysisResult(
        resolved_file_path=str(resolved_file),
        positions=config.positions,
        sample_points=config.sample_points,
        tx_count=config.tx_count,
        rx_count=config.rx_count,
        channel_count=config.channel_count,
        averaged_complex=averaged_complex,
        expanded_complex=expanded_complex,
        heatmaps=heatmaps,
        max_per_position=max_per_position,
    )
