# 数据分析网页服务

## 功能

- 将 `data_analyse_origin.m` 的核心流程迁移到 Python。
- 支持输入位置、采样点数、发射天线个数、接收天线个数、相位累积个数、AD 位数。
- 支持手动输入文件路径，或自动使用当前目录唯一的 `.dat` 文件。
- 页面采用顶部参数工具条与纵向大图结果区布局，便于查看细节。
- 页面展示每个位置的最大幅度曲线和单位置热力图。
- 三张图均提供更清晰的横纵坐标、刻度与标签。
- 新增索引切片查看器，可按频率索引、通道索引、位置索引浏览一维曲线。
- 切片查看器支持实部、虚部、幅度的独立勾选，并支持 `ArrowUp` / `ArrowDown` 浏览固定索引。
- 按 MATLAB 的插零逻辑将 `Len_RX * Len_TX` 通道展开成 `(Len_RX + 1) * Len_TX`，可查看 `real(squeeze(closed_out_tempa(freq, :, :, position)))` 对应的二维热力图。
- 展开通道矩阵图支持 `频率索引` 和 `位置索引` 输入，并可通过 `ArrowUp` / `ArrowDown` 在这两个索引之间切换。
- 同时提供 `GET /api/files` 和 `POST /api/analyze` 两个接口，便于二次集成。

## 安装

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## 启动

```powershell
.\.venv\Scripts\python -m uvicorn analysis_service.app:app --reload
```

启动后打开 <http://127.0.0.1:8000>。

分析结果会显示在顶部工具条下方的纵向结果卡片中。网页中的“索引切片查看器”会在分析完成后出现。先选择横轴，再通过两个固定索引查看切片；“上下键控制”决定 `ArrowUp` / `ArrowDown` 调整哪一个固定索引。

网页中的“展开通道矩阵图”同样会在分析完成后出现，默认查看 `频率索引=1`、`位置索引=10` 对应的矩阵实部图；如果当前位置数不足 10，会自动夹到合法范围。

## 测试

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```
