# Farinam Data Studio

A ready-to-use VS Code environment for learning Python and exploring data in Jupyter. It sets up a separate Studio window with a Python environment, notebook tools, and context-aware suggestions.

[Install from VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=farinamfoghi.data-science-notebook-assist) · [Download the full installer](https://github.com/farinamfoghi/farinam-data-studio/releases/latest) · [Illustrated setup guide](docs/installation.md) · [Practice notebook](examples/first-notebook.ipynb)

![Farinam Data Studio showing a Python notebook with a Pandas table and a Plotly chart](docs/images/04-first-notebook.png)

## Get started

1. Install [VS Code Desktop](https://code.visualstudio.com/download) and [Python 3.13](https://www.python.org/downloads/). The first installation downloads Python packages and VS Code extensions.
2. Download the versioned Studio ZIP from [Releases](https://github.com/farinamfoghi/farinam-data-studio/releases/latest) and extract the whole archive.
3. Run **Install on Mac.command** on macOS, **Install on Windows.cmd** on Windows, or `python3 install.py` from the extracted folder on Linux.
4. In the Studio window, open `examples/first-notebook.ipynb` and select the Studio Python environment as its kernel. Run the first code cell with **Shift+Enter**.

Open Studio again using the launcher path printed by the installer. The [illustrated guide](docs/installation.md) covers the operating system commands and the first notebook run. To add the standalone extension to your existing VS Code setup, open the Marketplace link above and click **Install**.

## What you can do

- Discover available methods and parameters while typing Pandas, NumPy, Plotly, Matplotlib, Seaborn, SciPy, scikit-learn, Statsmodels, and other supported APIs. The suggestions use the libraries in your Python environment.
- See unused parameter names after a comma, available keyword values, and faint hints at the cursor. The hints disappear after the cell runs.
- Pick a live DataFrame column in Pandas or a chart call after the data creation cell has run.
- Inspect an executed DataFrame in **View data** with column summaries, sorting, and filtering in Data Wrangler.
- Format and run a Python notebook cell with **Shift+Enter**. VS Code's **Insert Snippet** command also has templates for common operations.

The package installs a Jupyter kernel, Python and Jupyter extensions, Ruff, Data Wrangler, a dark theme, and the Farinam Data Studio Notebook Assist extension. Its completion engine uses local analysis. Generative AI features are disabled in the default Studio settings.

The full installer and sample notebook were tested on macOS with Python 3.13. Windows and Linux installation instructions are provided for those platforms.

## Preview or update

If you already use Studio, extract the new ZIP and run the installer again. Use the same installation folder. The installer updates the bundled extension and stock snippets. Your custom snippet edits stay in place.

## Author and license

Created by **Farinam Foghi**. See [LICENSE](LICENSE) for use and redistribution terms and the bundled pandas-stubs license for its own terms.
