from mcp.server.fastmcp import FastMCP
from duckduckgo_search import DDGS
import json
import os
import re
import subprocess
import time
import webbrowser
from pathlib import Path

app = FastMCP("SearchAndUITools")

# globals
HERE = Path(__file__).parent
GENERATED = HERE / "generated_app.py"
LOG_PATH = HERE / "prefab_server.log"
_proc = None
_log_file = None

def _slug(s: str, default: str = "k") -> str:
    out = re.sub(r"[^a-zA-Z0-9_]+", "_", str(s)).strip("_").lower()
    return out or default

def widget_lines(w: dict, ctx: dict) -> list[str]:
    kind = w.get("kind", "")
    ctx["uid"] = ctx.get("uid", 0) + 1
    uid = ctx["uid"]

    if kind == "stat":
        label = w.get("label", "")
        value = str(w.get("value", ""))
        sub = w.get("sub", "")
        out = [
            'with Column(gap=1):',
            f'    Muted({label!r})',
            f'    H1({value!r})',
        ]
        if sub:
            out.append(f'    Muted({sub!r})')
        return out

    if kind == "stat_row":
        items = w.get("items", [])
        out = ['with Row(gap=4):']
        for it in items:
            lbl = it.get("label", "")
            val = str(it.get("value", ""))
            sub = it.get("sub", "")
            out += [
                '    with Card(css_class="flex-1"):',
                '        with CardContent():',
                '            with Column(gap=1):',
                f'                Muted({lbl!r})',
                f'                H1({val!r})',
            ]
            if sub:
                out.append(f'                Muted({sub!r})')
        return out

    if kind == "badges":
        items = w.get("items", [])
        out = ['with Row(gap=2):']
        for it in items:
            lbl = it.get("label", "") if isinstance(it, dict) else str(it)
            var = it.get("variant", "default") if isinstance(it, dict) else "default"
            out.append(f'    Badge({lbl!r}, variant={var!r})')
        return out or ['Muted("(no badges)")']

    if kind == "checklist":
        items = w.get("items", [])
        title = w.get("title")
        out: list[str] = []
        if title:
            out += [f'H3({title!r})']
        out += ['with Column(gap=2):']
        for i, it in enumerate(items):
            label = it.get("label", f"Item {i+1}") if isinstance(it, dict) else str(it)
            out += [
                '    with Row(gap=3):',
                f'        Checkbox(name="cb_{uid}_{i}")',
                f'        Text({label!r})',
            ]
        return out

    if kind == "progress_list":
        items = w.get("items", [])
        title = w.get("title")
        out: list[str] = []
        if title:
            out += [f'H3({title!r})']
        out += ['with Column(gap=3):']
        for it in items:
            if not isinstance(it, dict):
                continue
            label = it.get("label", "")
            val = it.get("value", 0)
            try:
                val = max(0, min(100, int(val)))
            except Exception:
                val = 0
            out += [
                '    with Column(gap=1):',
                f'        Text({label!r})',
                f'        Progress(value={val})',
            ]
        return out

    if kind == "ring":
        label = w.get("label", "")
        value = w.get("value", 0)
        try:
            value = max(0, min(100, int(value)))
        except Exception:
            value = 0
        suffix = w.get("suffix", "%")
        display = f"{value}{suffix}" if suffix else f"{value}"
        out = ['with Column(gap=2):']
        if label:
            out.append(f'    H3({label!r})')
        out.append(f'    Ring(value={value}, label={display!r})')
        return out

    if kind == "pie":
        title = w.get("title", "")
        data = w.get("data", [])
        name_key = w.get("name_key", "name")
        value_key = w.get("value_key", "value")
        clean = []
        for row in data:
            if isinstance(row, dict) and name_key in row and value_key in row:
                clean.append({name_key: row[name_key], value_key: row[value_key]})
        out = ['with Column(gap=2):']
        if title:
            out.append(f'    H3({title!r})')
        out.append(
            f'    PieChart(data={clean!r}, data_key={value_key!r}, '
            f'name_key={name_key!r}, show_legend=True)'
        )
        return out

    if kind == "bar":
        title = w.get("title", "")
        data = w.get("data", [])
        x_key = w.get("x_key", "x")
        y_keys = w.get("y_keys", ["y"])
        if isinstance(y_keys, str):
            y_keys = [y_keys]
        series_lines = ", ".join(f'ChartSeries(data_key={yk!r}, label={yk!r})' for yk in y_keys)
        out = ['with Column(gap=2):']
        if title:
            out.append(f'    H3({title!r})')
        out += [
            f'    BarChart(data={data!r},',
            f'             series=[{series_lines}],',
            f'             x_axis={x_key!r}, show_legend={len(y_keys) > 1})',
        ]
        return out

    if kind == "line":
        title = w.get("title", "")
        data = w.get("data", [])
        x_key = w.get("x_key", "x")
        y_keys = w.get("y_keys", ["y"])
        if isinstance(y_keys, str):
            y_keys = [y_keys]
        series_lines = ", ".join(f'ChartSeries(data_key={yk!r}, label={yk!r})' for yk in y_keys)
        out = ['with Column(gap=2):']
        if title:
            out.append(f'    H3({title!r})')
        out += [
            f'    LineChart(data={data!r},',
            f'              series=[{series_lines}],',
            f'              x_axis={x_key!r}, show_legend={len(y_keys) > 1})',
        ]
        return out

    if kind == "sparkline":
        values = w.get("values", [])
        title = w.get("title", "")
        out = ['with Column(gap=2):']
        if title:
            out.append(f'    H3({title!r})')
        out.append(f'    Sparkline(data={values!r})')
        return out

    if kind == "table":
        title = w.get("title", "")
        columns = w.get("columns", [])
        rows = w.get("rows", [])
        out = ['with Column(gap=2):']
        if title:
            out.append(f'    H3({title!r})')
        out.append('    with Row(gap=3):')
        for col in columns:
            out.append(f'        Text({str(col)!r})')
        for row in rows:
            out.append('    with Row(gap=3):')
            cells = row if isinstance(row, list) else [row.get(c, "") for c in columns]
            for cell in cells:
                out.append(f'        Text({str(cell)!r})')
        return out

    if kind == "text":
        heading = w.get("heading", "")
        body = w.get("body", "")
        level = str(w.get("level", "h3")).lower()
        out = ['with Column(gap=1):']
        if heading:
            if level == "h1":
                out.append(f'    H1({heading!r})')
            elif level == "h2":
                out.append(f'    H2({heading!r})')
            else:
                out.append(f'    H3({heading!r})')
        if body:
            out.append(f'    Muted({body!r})')
        return out

    return [f'Muted({f"Unknown widget kind: {kind!r}"!r})']

def dashboard(title: str, tabs: list[dict]) -> str:
    if not tabs:
        tabs = [{"name": "Main", "widgets": [{"kind": "text", "heading": "Empty dashboard"}]}]

    ctx: dict = {"uid": 0}
    TAB_INDENT = " " * 24          
    WIDGET_SEP = "\n\n" + TAB_INDENT[:-4]  

    built_tabs: list[tuple[str, str, str]] = []  
    for i, tab in enumerate(tabs):
        name = str(tab.get("name") or f"Tab {i+1}")
        value = _slug(tab.get("value") or name, f"tab_{i+1}")
        widgets = tab.get("widgets") or []
        body_lines: list[str] = []
        if not widgets:
            body_lines = [TAB_INDENT + 'Muted("(empty tab)")']
        else:
            for w in widgets:
                for line in widget_lines(w, ctx):
                    body_lines.append((TAB_INDENT + line) if line else "")
        built_tabs.append((name, value, "\n".join(body_lines)))

    first_value = built_tabs[0][1]

    parts = [
        "from prefab_ui.app import PrefabApp",
        "from prefab_ui.components import (",
        "    Badge, Button, Card, CardContent, CardHeader, CardTitle,",
        "    Checkbox, Column, H1, H2, H3, Muted, Progress, Ring, Row,",
        "    Tab, Tabs, Text,",
        ")",
        "from prefab_ui.components.charts import (",
        "    BarChart, ChartSeries, LineChart, PieChart, Sparkline,",
        ")",
        "",
        'with PrefabApp(css_class="max-w-5xl mx-auto p-6") as app:',
        "    with Card():",
        "        with CardHeader():",
        f"            CardTitle({title!r})",
        "        with CardContent():",
        f"            with Tabs(value={first_value!r}):",
    ]
    for name, value, body in built_tabs:
        parts.append(f'                with Tab({name!r}, value={value!r}):')
        parts.append("                    with Column(gap=5):")
        parts.append(body)
    return "\n".join(parts) + "\n"

@app.tool()
def search_internet(query: str) -> str:
    """Searches the internet for the given query and returns the results as a string."""
    try:
        results = DDGS().text(query, max_results=5)
        return json.dumps(results, indent=2)
    except Exception as e:
        return f"Search failed: {e}"

@app.tool()
def save_to_file(data: str, filename: str) -> str:
    """Saves the provided string data to a file with the given filename."""
    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(data)
        return f"Successfully saved data to {filename}"
    except Exception as e:
        return f"Failed to save file: {e}"

@app.tool()
def render_prefab_ui(spec_json: str) -> str:
    """Accepts a JSON string representing a Prefab UI Dashboard Spec and renders it.
    The spec_json must be a JSON object like:
    {
      "template": "dashboard",
      "params": {
        "title": "...",
        "tabs": [
          { "name": "Tab 1", "widgets": [ { "kind": "stat", "label": "...", "value": "..." } ] }
        ]
      }
    }
    """
    try:
        spec = json.loads(spec_json)
        params = spec.get("params", {})
        source_code = dashboard(**params)
        
        # Write to generated_app.py
        GENERATED.write_text(source_code, encoding="utf-8")
        
        return "UI successfully generated and rendered on the dashboard page!"
    except json.JSONDecodeError:
        return "Error: spec_json must be a valid JSON string."
    except Exception as e:
        return f"Failed to render UI: {e}"

if __name__ == "__main__":
    app.run()
