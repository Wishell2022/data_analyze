# Chart Readability And Layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rework the page into a top-toolbar plus full-width stacked chart layout, and add readable axes, ticks, and labels to all three charts.

**Architecture:** Keep the FastAPI app and single-file frontend structure unchanged, but refactor the HTML page into a compact toolbar followed by stacked result cards. Extend the existing canvas rendering code with shared axis/tick helpers so the line chart, heatmap, and slice chart all render readable coordinate systems without changing the backend API.

**Tech Stack:** Python 3.14, FastAPI, unittest, plain HTML/CSS/JavaScript

---

## File Structure

- Modify: `analysis_service/frontend/index.html`
  - Responsibility: replace the two-column page layout with a top toolbar and stacked chart cards; add chart titles; enlarge canvases; and add shared canvas helpers for axes, ticks, and labels.
- Modify: `tests/test_web.py`
  - Responsibility: lock the new page structure and confirm the axis-title copy is rendered in the HTML.
- Modify: `README.md`
  - Responsibility: document the new toolbar layout and the more readable chart displays.

This workspace is not a git repository, so use test checkpoints instead of commit steps.

### Task 1: Lock The New Page Structure With A Failing Smoke Test

**Files:**
- Modify: `tests/test_web.py`

- [ ] **Step 1: Replace the page smoke test with the new layout assertions**

Replace `test_index_page_loads_with_slice_viewer_controls` with:

```python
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
```

- [ ] **Step 2: Run the web test file and confirm the new test fails**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -p "test_web.py" -v
```

Expected:

- The new page smoke test fails
- Failure mentions missing `class="toolbar panel"` or one of the new chart-title strings

- [ ] **Step 3: Stop only when the failure proves the new layout is not implemented yet**

Do not change production code until the failure is confirmed.

### Task 2: Rebuild The Page Into A Top Toolbar And Stacked Result Cards

**Files:**
- Modify: `analysis_service/frontend/index.html`

- [ ] **Step 1: Replace the outer layout structure**

Update the body structure so the old `.layout` wrapper becomes a vertical shell with:

```html
    <section class="toolbar panel">
      <form class="toolbar-grid" id="analyze-form">
        ...
      </form>
    </section>

    <section class="results panel hidden" id="results">
      <div class="results-header">
        <h2>结果展示</h2>
        <p class="status" id="status">等待分析。</p>
      </div>
      ...
    </section>
```

Also move the existing metadata, charts, and slice viewer into this results section.

- [ ] **Step 2: Add stacked chart cards and axis-caption copy**

Wrap the charts in three cards:

```html
        <div class="chart-card">
          <div class="chart-copy">
            <h3>最大幅度曲线</h3>
            <p>横轴：位置索引</p>
            <p>纵轴：幅度值</p>
          </div>
          <canvas id="line-chart" width="1200" height="420"></canvas>
        </div>

        <div class="chart-card">
          <div class="chart-copy">
            <h3>FFT 热力图</h3>
            <p>横轴：通道索引</p>
            <p>纵轴：频率索引</p>
          </div>
          <canvas id="heatmap" width="1200" height="560"></canvas>
        </div>

        <section class="slice-viewer hidden" id="slice-viewer">
          ...
          <div class="chart-card">
            <div class="chart-copy">
              <h3>索引切片查看器</h3>
              <p>横轴：当前切片索引</p>
              <p>纵轴：数值</p>
            </div>
            <p class="status" id="slice-status">请先完成分析。</p>
            <canvas id="slice-chart" width="1200" height="460"></canvas>
          </div>
        </section>
```

- [ ] **Step 3: Replace the old two-column CSS with toolbar/result styles**

Add styles along these lines:

```css
    .shell {
      width: min(1480px, calc(100% - 32px));
      margin: 24px auto 40px;
      display: grid;
      gap: 20px;
    }

    .toolbar {
      padding: 18px 22px 22px;
    }

    .toolbar-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 12px;
      align-items: end;
    }

    .toolbar-grid .toolbar-span-2 {
      grid-column: span 2;
    }

    .results {
      display: grid;
      gap: 20px;
      padding: 24px;
    }

    .results-header {
      display: grid;
      gap: 8px;
    }

    .chart-card {
      display: grid;
      gap: 14px;
      padding: 18px;
      border: 1px solid var(--line);
      border-radius: 18px;
      background: rgba(248, 250, 252, 0.9);
    }

    .chart-copy {
      display: grid;
      gap: 4px;
    }
```

Make the long file chooser inputs span wider columns when space allows.

- [ ] **Step 4: Run the web test file and confirm the page smoke test now passes**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -p "test_web.py" -v
```

Expected:

- The new page smoke test passes
- The analyze endpoint test still passes

### Task 3: Add Shared Axis And Tick Helpers For Canvas Rendering

**Files:**
- Modify: `analysis_service/frontend/index.html`

- [ ] **Step 1: Add chart utility helpers before the chart-specific functions**

Introduce helpers similar to:

```javascript
    function getTickValues(minValue, maxValue, tickCount = 5) {
      if (minValue === maxValue) {
        return [minValue];
      }
      const step = (maxValue - minValue) / Math.max(tickCount - 1, 1);
      return Array.from({length: tickCount}, (_, index) => minValue + step * index);
    }

    function getIndexTicks(length, maxTicks = 6) {
      if (length <= 1) {
        return [1];
      }
      const step = Math.max(1, Math.ceil((length - 1) / Math.max(maxTicks - 1, 1)));
      const ticks = [];
      for (let value = 1; value <= length; value += step) {
        ticks.push(value);
      }
      if (ticks[ticks.length - 1] !== length) {
        ticks.push(length);
      }
      return ticks;
    }

    function drawAxes(context, bounds, xTicks, yTicks, xLabel, yLabel) {
      // draw grid, axis lines, tick labels, and axis titles
    }
```
```

- [ ] **Step 2: Update `drawLineChart` to render axes and ticks**

Refactor it so it:

- reserves larger margins
- uses `getIndexTicks(values.length)` for x ticks
- uses `getTickValues(minValue, maxValue)` for y ticks
- calls `drawAxes(..., "位置索引", "幅度值")`

- [ ] **Step 3: Update `drawHeatmap` to render channel/frequency ticks**

Refactor it so it:

- draws the heatmap inside an inner plotting rectangle
- uses channel ticks on the bottom axis
- uses frequency ticks on the left axis
- calls `drawAxes(..., "通道索引", "频率索引")`
- keeps the color-range badge visible but away from the plotting center

- [ ] **Step 4: Update `drawSliceChart` to render dynamic axes**

Refactor it so it:

- computes index ticks from `series.length`
- computes y ticks from the selected series values
- calls `drawAxes(..., getAxisLabel(sliceState.axisMode), "数值")`

- [ ] **Step 5: Run the full automated suite after the chart helper refactor**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Expected:

- All tests pass

### Task 4: Reconnect The New Results Container And Document The Layout

**Files:**
- Modify: `analysis_service/frontend/index.html`
- Modify: `README.md`

- [ ] **Step 1: Show and hide the new `results` container instead of the old split layout state**

Add a DOM reference:

```javascript
    const resultsNode = document.getElementById("results");
```

Then update result/error flows:

```javascript
      resultsNode.classList.remove("hidden");
```

and on analyze failure:

```javascript
        resultsNode.classList.add("hidden");
```

while preserving the existing slice viewer hide/reset behavior.

- [ ] **Step 2: Update the README feature/startup copy**

Add wording like:

```markdown
- 页面采用顶部参数工具条与纵向大图结果区布局，便于查看细节。
- 三张图均提供更清晰的横纵坐标、刻度与标签。
```

And add a note that analysis results now appear in stacked cards below the toolbar.

- [ ] **Step 3: Run the full automated suite again**

Run:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Expected:

- All tests pass

### Task 5: Manually Verify Readability And Layout

**Files:**
- Modify: `analysis_service/frontend/index.html` if manual fixes are needed

- [ ] **Step 1: Launch the app**

Run:

```powershell
.\.venv\Scripts\python -m uvicorn analysis_service.app:app --reload
```

- [ ] **Step 2: Verify the new layout**

Confirm:

- The parameter controls sit in a compact toolbar near the top
- The results appear below in full-width stacked cards
- The charts are visibly larger than before

- [ ] **Step 3: Verify axes and ticks on all charts**

Confirm:

- The maximum-amplitude chart shows `位置索引` and `幅度值`
- The heatmap shows `通道索引` and `频率索引`
- The slice chart shows the current axis label and `数值`
- Tick labels remain readable and do not collapse into each other at common sizes

- [ ] **Step 4: Verify no interaction regressions**

Confirm:

- Position switching still updates the heatmap
- Slice axis switching still updates the slice chart
- Keyboard navigation still updates only the chosen fixed index
- Clearing all slice-series checkboxes still shows `请至少选择一条曲线。`

- [ ] **Step 5: Stop only when the finished page matches the spec**

Cross-check against `docs/superpowers/specs/2026-04-14-chart-readability-layout-design.md` and ensure there are no gaps in:

```text
- top toolbar layout
- vertically stacked large charts
- axes and tick labels on all charts
- preserved slice-viewer behavior
- no backend API changes
```
