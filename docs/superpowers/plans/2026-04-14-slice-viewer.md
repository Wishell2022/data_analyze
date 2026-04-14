# Slice Viewer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an index-based slice viewer that lets the user fix two dimensions, plot the remaining dimension as real/imag/magnitude curves, and browse fixed indices with the keyboard.

**Architecture:** Keep the current FastAPI endpoint structure and single-file frontend, but extend `/api/analyze` to return averaged real and imaginary arrays alongside the existing FFT outputs. Build the new viewer entirely in the existing HTML page: add axis selectors, fixed-index controls, curve toggles, and keyboard navigation that all operate on the returned averaged arrays in memory.

**Tech Stack:** Python 3.14, FastAPI, NumPy, unittest, plain HTML/CSS/JavaScript

---

## File Structure

- Modify: `analysis_service/app.py`
  - Responsibility: serialize `averaged_complex` into `averaged_real` and `averaged_imag` in the existing `/api/analyze` response.
- Modify: `analysis_service/frontend/index.html`
  - Responsibility: render the new slice-viewer controls, keep index ranges in sync with the analyzed data, draw the selectable curve chart, and handle `ArrowUp` / `ArrowDown`.
- Modify: `tests/test_web.py`
  - Responsibility: lock the API payload contract and smoke-test the new slice-viewer controls rendered on the page.
- Modify: `README.md`
  - Responsibility: document the new slice-viewer controls and keyboard behavior.

This workspace is not a git repository, so use test checkpoints instead of commit steps.

### Task 1: Lock The API Payload Contract

**Files:**
- Modify: `tests/test_web.py:44-71`
- Modify: `analysis_service/app.py:58-84`

- [ ] **Step 1: Write the failing test for the new API payload**

Replace `test_analyze_endpoint_returns_summary_and_heatmaps` in `tests/test_web.py` with this version:

```python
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
        self.assertEqual(payload["channel_count"], 4)
        self.assertEqual(payload["max_per_position"], [10.630146026611328])
        self.assertEqual(
            payload["heatmaps"],
            [[[2.2360680103302, 5.0, 7.8102498054504395, 10.630146026611328]]],
        )
        self.assertEqual(payload["averaged_real"], [[[1.0, 3.0, 5.0, 7.0]]])
        self.assertEqual(payload["averaged_imag"], [[[ -2.0, -4.0, -6.0, -8.0 ]]])
```

- [ ] **Step 2: Run the test to verify it fails for the right reason**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -p "test_web.py" -v
```

Expected:

- One failure in `test_analyze_endpoint_returns_summary_heatmaps_and_slice_source`
- Failure message contains `KeyError: 'averaged_real'` or an assertion that the key is missing

- [ ] **Step 3: Implement the minimal API payload change**

Update the return block in `analysis_service/app.py` to include the new arrays:

```python
        return {
            "resolved_file_path": result.resolved_file_path,
            "positions": result.positions,
            "sample_points": result.sample_points,
            "channel_count": result.channel_count,
            "max_per_position": result.max_per_position.tolist(),
            "heatmaps": result.heatmaps.tolist(),
            "averaged_real": result.averaged_complex.real.tolist(),
            "averaged_imag": result.averaged_complex.imag.tolist(),
        }
```

- [ ] **Step 4: Run the targeted test to verify it passes**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -p "test_web.py" -v
```

Expected:

- All tests in `test_web.py` pass

- [ ] **Step 5: Run the full suite as a checkpoint**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Expected:

- All current tests pass

### Task 2: Add A Smoke Test For The Slice Viewer Controls

**Files:**
- Modify: `tests/test_web.py:20-27`
- Modify: `analysis_service/frontend/index.html:263-504`

- [ ] **Step 1: Write the failing page-control smoke test**

Replace `test_index_page_loads` in `tests/test_web.py` with this version:

```python
    def test_index_page_loads_with_slice_viewer_controls(self) -> None:
        client = TestClient(create_app(Path.cwd()))

        response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("数据分析网页服务", response.text)
        self.assertIn("索引切片查看器", response.text)
        self.assertIn("横轴", response.text)
        self.assertIn("上下键控制", response.text)
        self.assertIn("实部", response.text)
        self.assertIn("虚部", response.text)
        self.assertIn("幅度", response.text)
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -p "test_web.py" -v
```

Expected:

- One failure in `test_index_page_loads_with_slice_viewer_controls`
- Failure message contains `AssertionError: '索引切片查看器' not found`

- [ ] **Step 3: Add the new slice-viewer HTML controls**

In `analysis_service/frontend/index.html`, insert this block inside the existing result panel, after the current heatmap chart block:

```html
        <section class="slice-viewer hidden" id="slice-viewer">
          <h3>索引切片查看器</h3>
          <div class="slice-controls">
            <label>
              横轴
              <select id="axis-mode">
                <option value="frequency">频率索引</option>
                <option value="channel">通道索引</option>
                <option value="position">位置索引</option>
              </select>
            </label>

            <label>
              <span id="fixed-index-a-label">位置索引</span>
              <input id="fixed-index-a" type="number" min="1" value="1">
            </label>

            <label>
              <span id="fixed-index-b-label">通道索引</span>
              <input id="fixed-index-b" type="number" min="1" value="1">
            </label>

            <label>
              上下键控制
              <select id="keyboard-target"></select>
            </label>
          </div>

          <fieldset class="series-picker">
            <legend>曲线选择</legend>
            <label><input id="series-real" type="checkbox"> 实部</label>
            <label><input id="series-imag" type="checkbox"> 虚部</label>
            <label><input id="series-magnitude" type="checkbox" checked> 幅度</label>
          </fieldset>

          <p class="status" id="slice-status">请先完成分析。</p>
          <canvas id="slice-chart" width="860" height="340"></canvas>
        </section>
```

Add matching CSS near the existing chart styles:

```css
    .slice-viewer {
      display: grid;
      gap: 14px;
      margin-top: 18px;
      padding-top: 18px;
      border-top: 1px solid var(--line);
    }

    .slice-controls {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
    }

    .series-picker {
      margin: 0;
      padding: 12px 14px;
      border-radius: 14px;
      border: 1px solid var(--line);
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      background: rgba(248, 250, 252, 0.9);
    }
```

- [ ] **Step 4: Run the targeted test to verify it passes**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -p "test_web.py" -v
```

Expected:

- The page smoke test passes
- The API payload test from Task 1 still passes

- [ ] **Step 5: Run the full suite as a checkpoint**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Expected:

- All tests pass

### Task 3: Implement Frontend Slice State And Axis-Based Slicing

**Files:**
- Modify: `analysis_service/frontend/index.html:290-504`

- [ ] **Step 1: Add the slice-viewer state object and DOM references**

At the top of the `<script>` block in `analysis_service/frontend/index.html`, after the existing DOM lookups, add these references and state:

```javascript
    const sliceViewerNode = document.getElementById("slice-viewer");
    const sliceStatusNode = document.getElementById("slice-status");
    const axisModeNode = document.getElementById("axis-mode");
    const fixedIndexANode = document.getElementById("fixed-index-a");
    const fixedIndexBNode = document.getElementById("fixed-index-b");
    const fixedIndexALabelNode = document.getElementById("fixed-index-a-label");
    const fixedIndexBLabelNode = document.getElementById("fixed-index-b-label");
    const keyboardTargetNode = document.getElementById("keyboard-target");
    const seriesRealNode = document.getElementById("series-real");
    const seriesImagNode = document.getElementById("series-imag");
    const seriesMagnitudeNode = document.getElementById("series-magnitude");

    const sliceState = {
      axisMode: "frequency",
      fixedIndices: {
        frequency: 1,
        position: 1,
        channel: 1,
      },
      keyboardTarget: "position",
      selectedSeries: {
        real: false,
        imag: false,
        magnitude: true,
      },
    };
```

- [ ] **Step 2: Add helper functions for limits, labels, and slice extraction**

Add these helpers below `updatePositionSelector`:

```javascript
    function getDimensionLimits() {
      if (!lastResult) {
        return {frequency: 1, position: 1, channel: 1};
      }

      return {
        frequency: lastResult.sample_points,
        position: lastResult.positions,
        channel: lastResult.channel_count,
      };
    }

    function getFixedDimensions(axisMode) {
      if (axisMode === "frequency") {
        return ["position", "channel"];
      }
      if (axisMode === "channel") {
        return ["position", "frequency"];
      }
      return ["frequency", "channel"];
    }

    function getDimensionText(dimension) {
      if (dimension === "frequency") {
        return "频率";
      }
      if (dimension === "channel") {
        return "通道";
      }
      return "位置";
    }

    function readComplexAt(positionIndex, frequencyIndex, channelIndex) {
      return {
        real: lastResult.averaged_real[positionIndex][frequencyIndex][channelIndex],
        imag: lastResult.averaged_imag[positionIndex][frequencyIndex][channelIndex],
      };
    }

    function buildSliceSeries() {
      const limits = getDimensionLimits();
      const values = [];

      for (let axisIndex = 1; axisIndex <= limits[sliceState.axisMode]; axisIndex += 1) {
        let positionIndex = sliceState.fixedIndices.position;
        let frequencyIndex = sliceState.fixedIndices.frequency;
        let channelIndex = sliceState.fixedIndices.channel;

        if (sliceState.axisMode === "position") {
          positionIndex = axisIndex;
        } else if (sliceState.axisMode === "frequency") {
          frequencyIndex = axisIndex;
        } else {
          channelIndex = axisIndex;
        }

        const sample = readComplexAt(positionIndex - 1, frequencyIndex - 1, channelIndex - 1);
        values.push({
          index: axisIndex,
          real: sample.real,
          imag: sample.imag,
          magnitude: Math.hypot(sample.real, sample.imag),
        });
      }

      return values;
    }
```

- [ ] **Step 3: Add the control-sync function**

Add this function before `renderResult`:

```javascript
    function syncSliceControls() {
      const limits = getDimensionLimits();
      const fixedDimensions = getFixedDimensions(sliceState.axisMode);

      fixedDimensions.forEach((dimension) => {
        sliceState.fixedIndices[dimension] = Math.min(
          Math.max(sliceState.fixedIndices[dimension], 1),
          limits[dimension],
        );
      });

      fixedIndexANode.min = "1";
      fixedIndexANode.max = String(limits[fixedDimensions[0]]);
      fixedIndexANode.value = String(sliceState.fixedIndices[fixedDimensions[0]]);
      fixedIndexALabelNode.textContent = `${getDimensionText(fixedDimensions[0])}索引`;

      fixedIndexBNode.min = "1";
      fixedIndexBNode.max = String(limits[fixedDimensions[1]]);
      fixedIndexBNode.value = String(sliceState.fixedIndices[fixedDimensions[1]]);
      fixedIndexBLabelNode.textContent = `${getDimensionText(fixedDimensions[1])}索引`;

      keyboardTargetNode.innerHTML = "";
      fixedDimensions.forEach((dimension) => {
        const option = document.createElement("option");
        option.value = dimension;
        option.textContent = `${getDimensionText(dimension)}索引`;
        keyboardTargetNode.appendChild(option);
      });

      if (!fixedDimensions.includes(sliceState.keyboardTarget)) {
        sliceState.keyboardTarget = fixedDimensions[0];
      }
      keyboardTargetNode.value = sliceState.keyboardTarget;
    }
```

- [ ] **Step 4: Wire the analysis result into the slice viewer**

Update `renderResult` to show and initialize the slice viewer:

```javascript
    function renderResult(payload) {
      lastResult = payload;
      resolvedFileNode.textContent = payload.resolved_file_path;
      channelCountNode.textContent = String(payload.channel_count);
      metaNode.classList.remove("hidden");
      chartsNode.classList.remove("hidden");
      sliceViewerNode.classList.remove("hidden");
      updatePositionSelector(payload.positions);
      drawLineChart(payload.max_per_position);
      drawHeatmap(payload.heatmaps[0]);
      syncSliceControls();
      renderSliceChart();
    }
```

- [ ] **Step 5: Run the full suite after the slicing helpers land**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Expected:

- Existing tests still pass because this task only adds client-side behavior and does not change the tested endpoint contract

### Task 4: Render Selectable Real / Imag / Magnitude Curves

**Files:**
- Modify: `analysis_service/frontend/index.html:331-504`

- [ ] **Step 1: Add the slice chart renderer**

Add this function below `drawHeatmap`:

```javascript
    function drawSliceChart(series) {
      const canvas = document.getElementById("slice-chart");
      const context = canvas.getContext("2d");
      const width = canvas.width;
      const height = canvas.height;
      const padding = 40;
      const selectedKeys = Object.entries(sliceState.selectedSeries)
        .filter(([, enabled]) => enabled)
        .map(([key]) => key);

      context.clearRect(0, 0, width, height);
      context.fillStyle = "#ffffff";
      context.fillRect(0, 0, width, height);

      if (!selectedKeys.length) {
        sliceStatusNode.textContent = "请至少选择一条曲线。";
        return;
      }

      const yValues = series.flatMap((item) => selectedKeys.map((key) => item[key]));
      const minValue = Math.min(...yValues);
      const maxValue = Math.max(...yValues);
      const valueSpan = maxValue - minValue || 1;
      const colorMap = {
        real: "#2563eb",
        imag: "#dc2626",
        magnitude: "#0d9488",
      };

      context.strokeStyle = "#cbd5e1";
      context.lineWidth = 1;
      context.beginPath();
      context.moveTo(padding, height - padding);
      context.lineTo(width - padding, height - padding);
      context.lineTo(width - padding, padding);
      context.stroke();

      selectedKeys.forEach((key, legendIndex) => {
        context.strokeStyle = colorMap[key];
        context.lineWidth = 2.5;
        context.beginPath();
        series.forEach((item, index) => {
          const x = padding + ((width - padding * 2) * index) / Math.max(series.length - 1, 1);
          const y = height - padding - ((item[key] - minValue) / valueSpan) * (height - padding * 2);
          if (index === 0) {
            context.moveTo(x, y);
          } else {
            context.lineTo(x, y);
          }
        });
        context.stroke();

        context.fillStyle = colorMap[key];
        context.fillRect(padding + legendIndex * 88, 12, 18, 8);
        context.fillStyle = "#1d2a39";
        context.font = "13px Segoe UI";
        context.fillText(key, padding + 24 + legendIndex * 88, 20);
      });
    }
```

- [ ] **Step 2: Add the slice-status formatter and top-level render function**

Add these functions below `drawSliceChart`:

```javascript
    function getAxisLabel(axisMode) {
      if (axisMode === "frequency") {
        return "频率索引";
      }
      if (axisMode === "channel") {
        return "通道索引";
      }
      return "位置索引";
    }

    function renderSliceChart() {
      if (!lastResult) {
        sliceStatusNode.textContent = "请先完成分析。";
        return;
      }

      const series = buildSliceSeries();
      const fixedDimensions = getFixedDimensions(sliceState.axisMode);
      sliceStatusNode.textContent = `${getAxisLabel(sliceState.axisMode)}，固定 ${fixedDimensions[0]}=${sliceState.fixedIndices[fixedDimensions[0]]}，${fixedDimensions[1]}=${sliceState.fixedIndices[fixedDimensions[1]]}`;
      drawSliceChart(series);
    }
```

- [ ] **Step 3: Wire the checkboxes and axis selector**

Add these listeners near the existing `positionSelectNode` listener:

```javascript
    axisModeNode.addEventListener("change", () => {
      sliceState.axisMode = axisModeNode.value;
      syncSliceControls();
      renderSliceChart();
    });

    fixedIndexANode.addEventListener("input", () => {
      const fixedDimensions = getFixedDimensions(sliceState.axisMode);
      sliceState.fixedIndices[fixedDimensions[0]] = Number(fixedIndexANode.value);
      syncSliceControls();
      renderSliceChart();
    });

    fixedIndexBNode.addEventListener("input", () => {
      const fixedDimensions = getFixedDimensions(sliceState.axisMode);
      sliceState.fixedIndices[fixedDimensions[1]] = Number(fixedIndexBNode.value);
      syncSliceControls();
      renderSliceChart();
    });

    keyboardTargetNode.addEventListener("change", () => {
      sliceState.keyboardTarget = keyboardTargetNode.value;
    });

    seriesRealNode.addEventListener("change", () => {
      sliceState.selectedSeries.real = seriesRealNode.checked;
      renderSliceChart();
    });

    seriesImagNode.addEventListener("change", () => {
      sliceState.selectedSeries.imag = seriesImagNode.checked;
      renderSliceChart();
    });

    seriesMagnitudeNode.addEventListener("change", () => {
      sliceState.selectedSeries.magnitude = seriesMagnitudeNode.checked;
      renderSliceChart();
    });
```

- [ ] **Step 4: Run the full suite after the selectable-curve logic**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Expected:

- All automated tests still pass

- [ ] **Step 5: Manually verify the three curve modes in the browser**

Run:

```powershell
.\.venv\Scripts\python -m uvicorn analysis_service.app:app --reload
```

Expected:

- The page loads at `http://127.0.0.1:8000`
- With an analyzed file, selecting `实部`, `虚部`, `幅度` draws the expected combinations
- Clearing all three checkboxes leaves the chart empty and shows `请至少选择一条曲线。`

### Task 5: Add Keyboard Navigation And Document The New Viewer

**Files:**
- Modify: `analysis_service/frontend/index.html:446-504`
- Modify: `README.md:3-30`

- [ ] **Step 1: Add the keyboard handler**

Insert this listener near the bottom of the `<script>` block, before `refreshFiles();`:

```javascript
    document.addEventListener("keydown", (event) => {
      if (!lastResult || (event.key !== "ArrowUp" && event.key !== "ArrowDown")) {
        return;
      }

      const limits = getDimensionLimits();
      const direction = event.key === "ArrowUp" ? 1 : -1;
      const nextValue = sliceState.fixedIndices[sliceState.keyboardTarget] + direction;
      sliceState.fixedIndices[sliceState.keyboardTarget] = Math.min(
        Math.max(nextValue, 1),
        limits[sliceState.keyboardTarget],
      );

      syncSliceControls();
      renderSliceChart();
      event.preventDefault();
    });
```

- [ ] **Step 2: Update the README feature list and start-up guidance**

Edit `README.md` so the feature list becomes:

```markdown
## 功能

- 将 `data_analyse_origin.m` 的核心流程迁移到 Python。
- 支持输入位置、采样点数、发射天线个数、接收天线个数、相位累积个数、AD 位数。
- 支持手动输入文件路径，或自动使用当前目录唯一的 `.dat` 文件。
- 页面展示每个位置的最大幅度曲线和单位置热力图。
- 新增索引切片查看器，可按频率索引、通道索引、位置索引浏览一维曲线。
- 切片查看器支持实部、虚部、幅度的独立勾选，并支持 `ArrowUp` / `ArrowDown` 浏览固定索引。
- 同时提供 `GET /api/files` 和 `POST /api/analyze` 两个接口，便于二次集成。
```

Add this note under the startup section:

```markdown
网页中的“索引切片查看器”会在分析完成后出现。先选择横轴，再通过两个固定索引查看切片；“上下键控制”决定 `ArrowUp` / `ArrowDown` 调整哪一个固定索引。
```

- [ ] **Step 3: Run the full automated test suite**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Expected:

- All tests pass

- [ ] **Step 4: Do the final manual verification pass**

Run:

```powershell
.\.venv\Scripts\python -m uvicorn analysis_service.app:app --reload
```

Verify all of the following:

- Analyze a valid `.dat` file and confirm the original maximum-amplitude chart still renders.
- Confirm the FFT heatmap still changes with the existing position selector.
- Switch `横轴` among `频率索引` / `通道索引` / `位置索引` and confirm the slice chart re-renders each time.
- Change the two fixed indices manually and confirm the status line reflects the new values.
- Toggle `上下键控制` and verify `ArrowUp` / `ArrowDown` updates only the chosen fixed dimension.
- Confirm all indices display in `1..N` form, where `N` matches the current input values.

- [ ] **Step 5: Stop only after the implementation matches the spec**

Before considering the task done, cross-check the finished behavior against `docs/superpowers/specs/2026-04-14-slice-viewer-design.md` and verify there are no gaps in:

```text
- index-based axis display
- selectable curves
- keyboard-controlled fixed-index browsing
- preserved existing charts
- no extra API endpoint added
```
