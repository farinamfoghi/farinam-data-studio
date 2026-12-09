"""Load table-column suggestions inside the isolated Studio kernel only."""
def _load_studio_columns():
    from pathlib import Path
    from runpy import run_path
    from IPython import get_ipython

    kernel = get_ipython()
    if type(kernel).__name__ == "ZMQInteractiveShell":
        helper = Path(__file__).parent.parent / "pandas_column_completion.py"
        run_path(str(helper))["install"](kernel)

_load_studio_columns()
del _load_studio_columns
