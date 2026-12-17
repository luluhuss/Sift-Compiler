"""Small pandas/matplotlib helpers used by the generated Python."""
from io import BytesIO
from pathlib import Path
import traceback

import pandas as pd
from matplotlib.figure import Figure


def run_python(code, *, uploaded_files=None, data_dir=None, line_map=None):
    """Execute generated (not arbitrary user-supplied) Python, collecting outputs.

    uploaded_files maps CSV filenames to bytes. Otherwise, local CSVs are read
    relative to data_dir, defaulting to this project's directory.
    """
    outputs = []
    uploaded_files = uploaded_files or {}
    data_dir = Path(data_dir or Path(__file__).resolve().parent).resolve()
    line_map = line_map or {}

    def load_csv(filename, columns):
        if filename in uploaded_files:
            source = BytesIO(uploaded_files[filename])
        else:
            source = (data_dir / filename).resolve()
            if not source.is_relative_to(data_dir) or source.suffix.lower() != ".csv":
                raise ValueError(f"'{filename}' must be a CSV file in the project or an uploaded CSV.")
            if not source.is_file():
                raise FileNotFoundError(f"CSV file '{filename}' was not found. Upload it or put it in the project folder.")

        try:
            # Read only the declared columns. Preserve text values (e.g. 001).
            df = pd.read_csv(source, usecols=list(columns),
                             dtype={c: str for c, t in columns.items() if t == "text"})
        except ValueError as exc:
            if "Usecols do not match columns" in str(exc):
                # Pandas does not always present missing columns in a readable order.
                if isinstance(source, BytesIO):
                    source.seek(0)
                headers = pd.read_csv(source, nrows=0).columns
                missing = [c for c in columns if c not in headers]
                if missing:
                    raise ValueError(f"{filename} has no column called {', '.join(missing)}.") from exc
            raise
        for col, col_type in columns.items():
            if col_type == "number":
                try:
                    df[col] = pd.to_numeric(df[col], errors="raise")
                except (ValueError, TypeError) as exc:
                    raise ValueError(f"{filename}: column '{col}' contains non-numeric data.") from exc
        return df[list(columns)]

    def show(value):
        if isinstance(value, pd.DataFrame):
            outputs.append(("table", value.head(10).copy()))
        else:
            outputs.append(("text", str(value)))

    def plot(kind, table, y_col, x_col):
        fig = Figure(figsize=(7, 4), layout="constrained")
        ax = fig.subplots()
        # Text labels and numeric axes are both supported.
        x, y = table[x_col], table[y_col]
        if kind == "bar":
            ax.bar(x, y)
        elif kind == "line":
            ax.plot(x, y, marker="o")
        else:
            raise ValueError(f"Unknown chart type '{kind}'.")
        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
        ax.set_title(f"{y_col} by {x_col}")
        if not pd.api.types.is_numeric_dtype(x):
            ax.tick_params(axis="x", labelrotation=30)
        outputs.append(("chart", fig))

    def column_text(series):
        return series.astype(str)

    # A fresh, restricted namespace per run; only fixed generated templates
    # and quoted literals are passed in by the compiler.
    namespace = {
        "__builtins__": {"str": str, "len": len},
        "load_csv": load_csv, "show": show, "plot": plot,
        "_sift_text": column_text,
    }
    try:
        exec(compile(code, "<sift-generated>", "exec"), namespace)
        return {"success": True, "outputs": outputs, "error": None}
    except Exception as exc:
        frames = traceback.extract_tb(exc.__traceback__)
        generated_line = next((f.lineno for f in reversed(frames)
                               if f.filename == "<sift-generated>"), None)
        sift_line = line_map.get(generated_line)
        prefix = f"Line {sift_line}: " if sift_line is not None else ""
        return {"success": False, "outputs": outputs, "error": prefix + str(exc)}
