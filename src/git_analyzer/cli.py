"""Command-line interface for Git Analyzer."""

import sys
import webbrowser
from datetime import datetime
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from .git_analysis import GitAnalyzer
from .html_report import HTMLReportGenerator
from .llm_analyzer import LLMAnalyzer
from .report import ReportGenerator

# Use ASCII-only output for Windows compatibility
console = Console(force_terminal=True, legacy_windows=True)


def parse_date(date_str: str) -> datetime:
    """Parse ISO date string (YYYYMMDD) to datetime.

    Args:
        date_str: Date string in YYYYMMDD format.

    Returns:
        datetime object.

    Raises:
        click.BadParameter: If date format is invalid.
    """
    try:
        return datetime.strptime(date_str, "%Y%m%d")
    except ValueError:
        raise click.BadParameter(
            f"Invalid date format: {date_str}. Use YYYYMMDD (e.g., 20240101)"
        )


def prompt_for_path() -> str:
    """Prompt user for repository path."""
    return console.input("[bold cyan]Enter repository path:[/bold cyan] ").strip()


def prompt_for_dates() -> tuple[str, str]:
    """Prompt user for date range."""
    start = console.input(
        "[bold cyan]Enter start date (YYYYMMDD):[/bold cyan] "
    ).strip()
    end = console.input("[bold cyan]Enter end date (YYYYMMDD):[/bold cyan] ").strip()
    return start, end


@click.command()
@click.argument("repo_path", required=False, type=click.Path(exists=True))
@click.option(
    "--start",
    "-s",
    "start_date",
    help="Start date in YYYYMMDD format",
)
@click.option(
    "--end",
    "-e",
    "end_date",
    help="End date in YYYYMMDD format",
)
@click.option(
    "--output",
    "-o",
    "output_path",
    type=click.Path(),
    help="Output file path for the report",
)
@click.option(
    "--format",
    "-f",
    "output_format",
    type=click.Choice(["html", "markdown", "md"], case_sensitive=False),
    default="html",
    help="Output format: html (default) or markdown",
)
@click.option(
    "--open",
    "-O",
    "open_browser",
    is_flag=True,
    default=False,
    help="Open HTML report in browser after generation",
)
def main(
    repo_path: str | None,
    start_date: str | None,
    end_date: str | None,
    output_path: str | None,
    output_format: str,
    open_browser: bool,
) -> None:
    """Analyze a Git repository and generate a work/effort report.

    REPO_PATH is the path to the Git repository to analyze.
    If not provided, you will be prompted to enter it.

    Examples:

        git-analyzer ./my-project --start 20240101 --end 20240131

        git-analyzer ./my-project -s 20240101 -e 20240131 --format html --open

        git-analyzer  # Interactive mode
    """
    console.print(
        Panel.fit(
            "[bold blue]Git Repository Analyzer[/bold blue]\n"
            "Analyze Git repositories for work and effort metrics",
            border_style="blue",
        )
    )

    # Get repository path
    if not repo_path:
        repo_path = prompt_for_path()
        if not repo_path:
            console.print("[red]Error: Repository path is required[/red]")
            raise SystemExit(1)

    repo_path = str(Path(repo_path).resolve())

    # Get date range
    if not start_date or not end_date:
        if not start_date and not end_date:
            console.print("\n[dim]No date range specified, prompting...[/dim]")
            start_date, end_date = prompt_for_dates()
        elif not start_date:
            start_date = console.input(
                "[bold cyan]Enter start date (YYYYMMDD):[/bold cyan] "
            ).strip()
        elif not end_date:
            end_date = console.input(
                "[bold cyan]Enter end date (YYYYMMDD):[/bold cyan] "
            ).strip()

    # Parse dates
    start_dt = parse_date(start_date)
    end_dt = parse_date(end_date)

    # Ensure end date includes the full day
    end_dt = end_dt.replace(hour=23, minute=59, second=59)

    if start_dt > end_dt:
        console.print("[red]Error: Start date must be before end date[/red]")
        raise SystemExit(1)

    # Determine output format and extension
    is_html = output_format.lower() == "html"
    extension = ".html" if is_html else ".md"

    # Set default output path
    if not output_path:
        output_path = f"report_{start_date}_{end_date}{extension}"
    elif not output_path.endswith(extension):
        # Ensure correct extension
        output_path = str(Path(output_path).with_suffix(extension))

    console.print(f"\n[dim]Repository:[/dim] {repo_path}")
    console.print(f"[dim]Period:[/dim] {start_dt.date()} to {end_dt.date()}")
    console.print(f"[dim]Format:[/dim] {'HTML' if is_html else 'Markdown'}")
    console.print(f"[dim]Output:[/dim] {output_path}\n")

    try:
        with Progress(
            SpinnerColumn(spinner_name="line"),  # ASCII-compatible spinner
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            # Initialize Git analyzer
            task = progress.add_task("Initializing Git analyzer...", total=None)
            git_analyzer = GitAnalyzer(repo_path)
            progress.update(task, description="[green]Git analyzer initialized[/green]")

            # Analyze repository
            progress.update(task, description="Analyzing Git repository...")
            analysis = git_analyzer.analyze(start_dt, end_dt)
            progress.update(
                task, description=f"[green]Found {analysis.total_commits} commits[/green]"
            )

            # Initialize LLM analyzer
            progress.update(task, description="Initializing LLM analyzer...")
            llm_analyzer = LLMAnalyzer()
            progress.update(task, description="[green]LLM analyzer ready[/green]")

            # Analyze commits with LLM
            progress.update(
                task, description="Analyzing commits with Azure OpenAI..."
            )
            commits_data = [
                {
                    "sha": c.sha,
                    "author": c.author,
                    "date": c.date.strftime("%Y-%m-%d %H:%M"),
                    "message": c.message,
                    "insertions": c.insertions,
                    "deletions": c.deletions,
                    "files_changed": c.files_changed,
                }
                for c in analysis.commits
            ]
            feature_analysis = llm_analyzer.analyze_commits(commits_data)
            progress.update(
                task,
                description=f"[green]Identified {len(feature_analysis.features)} work items[/green]",
            )

            # Generate report
            progress.update(task, description="Generating report...")
            if is_html:
                report_gen = HTMLReportGenerator()
            else:
                report_gen = ReportGenerator()
            report = report_gen.generate(analysis, feature_analysis)
            report_path = report_gen.save(report, output_path)
            progress.update(task, description="[green]Report generated[/green]")

        # Display summary
        console.print("\n")
        _display_summary(analysis, feature_analysis)

        console.print(f"\n[green bold]Report saved to:[/green bold] {report_path}")

        # Open in browser if requested
        if open_browser and is_html:
            console.print("[dim]Opening report in browser...[/dim]")
            webbrowser.open(f"file://{report_path.resolve()}")

    except ValueError as e:
        console.print(f"\n[red bold]Error:[/red bold] {e}")
        raise SystemExit(1)
    except Exception as e:
        console.print(f"\n[red bold]Unexpected error:[/red bold] {e}")
        raise SystemExit(1)


def _display_summary(analysis, feature_analysis) -> None:
    """Display a summary table in the console."""
    table = Table(title="Analysis Summary", show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="dim")
    table.add_column("Value", justify="right")

    table.add_row("Total Commits", str(analysis.total_commits))
    table.add_row("Contributors", str(len(analysis.contributors)))
    table.add_row("Lines Changed", f"{analysis.total_changes:,}")
    table.add_row("Work Items Identified", str(len(feature_analysis.features)))
    table.add_row("Estimated Hours", f"{feature_analysis.estimated_hours:.1f}")

    console.print(table)


if __name__ == "__main__":
    main()
