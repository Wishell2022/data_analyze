from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from analysis_service.analysis import AnalysisConfig, analyze_file, list_candidate_files


class AnalyzeRequest(BaseModel):
    positions: int = Field(gt=0, description="位置数量")
    sample_points: int = Field(gt=0, description="采样点数")
    tx_count: int = Field(gt=0, description="发射天线个数")
    rx_count: int = Field(gt=0, description="接收天线个数")
    phase_accumulations: int = Field(gt=0, description="相位累积个数")
    ad_bits: int = Field(gt=0, description="AD 位数")
    file_path: str | None = Field(default=None, description="数据文件路径")
    directory: str | None = Field(default=None, description="候选数据目录")


def _resolve_directory(directory: str | None, default_directory: Path) -> Path:
    if not directory:
        return default_directory

    path = Path(directory).expanduser()
    if not path.is_absolute():
        path = default_directory / path
    return path.resolve()


def create_app(default_directory: Path | str | None = None) -> FastAPI:
    service_directory = Path(default_directory or Path.cwd()).resolve()
    frontend_file = Path(__file__).resolve().parent / "frontend" / "index.html"

    app = FastAPI(title="Data Analyze Service", version="1.0.0")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(frontend_file, media_type="text/html; charset=utf-8")

    @app.get("/api/files")
    def files(directory: str | None = None) -> dict[str, list[dict[str, str]]]:
        try:
            search_directory = _resolve_directory(directory, service_directory)
            candidates = list_candidate_files(search_directory)
        except (FileNotFoundError, NotADirectoryError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

        return {
            "files": [
                {"name": path.name, "path": str(path.resolve())}
                for path in candidates
            ]
        }

    @app.post("/api/analyze")
    def analyze(payload: AnalyzeRequest) -> dict[str, object]:
        try:
            search_directory = _resolve_directory(payload.directory, service_directory)
            result = analyze_file(
                AnalysisConfig(
                    positions=payload.positions,
                    sample_points=payload.sample_points,
                    tx_count=payload.tx_count,
                    rx_count=payload.rx_count,
                    phase_accumulations=payload.phase_accumulations,
                    ad_bits=payload.ad_bits,
                    file_path=payload.file_path,
                ),
                default_directory=search_directory,
            )
        except (FileNotFoundError, NotADirectoryError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

        return {
            "resolved_file_path": result.resolved_file_path,
            "positions": result.positions,
            "sample_points": result.sample_points,
            "tx_count": result.tx_count,
            "rx_count": result.rx_count,
            "channel_count": result.channel_count,
            "max_per_position": result.max_per_position.tolist(),
            "heatmaps": result.heatmaps.tolist(),
            "averaged_real": result.averaged_complex.real.tolist(),
            "averaged_imag": result.averaged_complex.imag.tolist(),
            "expanded_real": result.expanded_complex.real.tolist(),
        }

    return app


app = create_app()
