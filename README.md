# Git Analyzer

Git Analyzer is a Python-based tool that analyzes Git repositories to generate comprehensive reports about contributor work and effort. It leverages Azure OpenAI's Large Language Models (LLM) to intelligently group commits into features/work items and estimate the effort involved.

## Features

-   **Intelligent Analysis**: Uses Azure OpenAI to understand commit messages and group related changes into logical features or work items.
-   **Effort Estimation**: Provides estimated work hours for identified features.
-   **Visual Reports**: Generates interactive HTML reports with charts and summaries.
-   **Flexible Output**: Supports both HTML and Markdown report formats.
-   **Date Filtering**: Analyze commits within a specific date range.

## Sample Reports
Check out the [examples](examples/) folder for sample outputs:
-   [HTML Report Sample](examples/sample_report.html)
-   [Markdown Report Sample](examples/sample_report.md)

![Report Screenshot](examples/screenshot.png)



## Prerequisites

-   Python 3.12 or higher
-   Access to Azure OpenAI Service

## Installation

1.  Clone the repository:
    ```bash
    git clone https://github.com/yourusername/git-analyzer.git
    cd git-analyzer
    ```

2.  Install dependencies:

    ```bash
    uv sync
    ```

    This will create a virtual environment and install the package in editable mode.

3.  Activate the environment:
    ```bash
    # On Windows:
    .venv\Scripts\activate
    # On macOS/Linux:
    source .venv/bin/activate
    ```

## Configuration

This tool requires Azure OpenAI to function. Create a `.env` file in the root directory (or ensure environment variables are set) with your Azure OpenAI credentials:

```ini
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name
# Optional: Defaults to 2025-03-01-preview
OPENAI_API_VERSION=2024-02-15-preview
```

## Usage

The basic command to analyze a repository:

```bash
git-analyzer /path/to/repo
```

### Options

| Option | Short | Description |
|--------|-------|-------------|
| `--start` | `-s` | Start date in `YYYYMMDD` format (e.g., `20240101`). |
| `--end` | `-e` | End date in `YYYYMMDD` format. |
| `--output` | `-o` | Path to save the output report (default: auto-generated filename). |
| `--format` | `-f` | Output format: `html` (default) or `markdown`. |
| `--open` | `-O` | Automatically open the generated HTML report in your browser. |

### Examples

**Analyze a local repository:**

```bash
git-analyzer /path/to/my-project --start 20240101 --end 20241231
```

**Generate a Markdown report for a specific project:**

```bash
git-analyzer C:\Projects\webapp -f markdown -o webapp-report.md
```

**Analyze and open the report immediately:**

```bash
git-analyzer ../another-repo -O
```

## Development

This project uses `uv` for dependency management.

## License

[Apache 2.0](LICENSE)
