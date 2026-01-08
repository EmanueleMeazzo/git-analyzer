"""Report generation module."""

from datetime import datetime
from pathlib import Path

from .git_analysis import AnalysisResult
from .llm_analyzer import FeatureAnalysis


class ReportGenerator:
    """Generates Markdown reports from analysis results."""

    def generate(
        self,
        analysis: AnalysisResult,
        feature_analysis: FeatureAnalysis,
    ) -> str:
        """Generate a complete Markdown report.

        Args:
            analysis: Git repository analysis results.
            feature_analysis: LLM-based feature analysis.

        Returns:
            Markdown formatted report string.
        """
        sections = [
            self._generate_header(analysis),
            self._generate_repo_overview(analysis),
            self._generate_activity_summary(analysis, feature_analysis),
            self._generate_contributor_breakdown(analysis),
            self._generate_features_section(feature_analysis),
            self._generate_effort_estimate(analysis, feature_analysis),
            self._generate_commit_log(analysis),
            self._generate_footer(),
        ]

        return "\n\n".join(sections)

    def _generate_header(self, analysis: AnalysisResult) -> str:
        """Generate report header."""
        repo_name = Path(analysis.repo_path).name
        return f"""# Git Repository Analysis Report

**Repository:** `{repo_name}`
**Path:** `{analysis.repo_path}`
**Analysis Period:** {analysis.start_date.strftime('%Y-%m-%d')} to {analysis.end_date.strftime('%Y-%m-%d')}
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

    def _generate_repo_overview(self, analysis: AnalysisResult) -> str:
        """Generate repository overview section."""
        stats = analysis.repo_stats

        modules_list = ""
        if stats.modules:
            modules_list = "\n\n**Python Modules:**\n" + "\n".join(
                f"- `{m}`" for m in stats.modules[:20]  # Limit to 20 modules
            )
            if len(stats.modules) > 20:
                modules_list += f"\n- ... and {len(stats.modules) - 20} more"

        return f"""## Repository Overview

| Metric | Value |
|--------|-------|
| Total Files | {stats.total_files:,} |
| Total Lines of Code | {stats.total_lines:,} |
| Python Files | {stats.python_files:,} |
| Python Lines | {stats.python_lines:,} |
| Python Modules | {len(stats.modules)} |{modules_list}"""

    def _generate_activity_summary(
        self,
        analysis: AnalysisResult,
        feature_analysis: FeatureAnalysis,
    ) -> str:
        """Generate activity summary section."""
        num_features = len(
            [f for f in feature_analysis.features if f.get("type") == "feature"]
        )
        num_bugfixes = len(
            [f for f in feature_analysis.features if f.get("type") == "bugfix"]
        )
        num_other = len(feature_analysis.features) - num_features - num_bugfixes

        return f"""## Activity Summary

| Metric | Value |
|--------|-------|
| Total Commits | {analysis.total_commits} |
| Total Lines Changed | {analysis.total_changes:,} |
| Lines Added | {analysis.total_insertions:,} |
| Lines Deleted | {analysis.total_deletions:,} |
| Contributors | {len(analysis.contributors)} |
| Features Developed | {num_features} |
| Bug Fixes | {num_bugfixes} |
| Other Changes | {num_other} |

### LLM Analysis Summary

{feature_analysis.summary}"""

    def _generate_contributor_breakdown(self, analysis: AnalysisResult) -> str:
        """Generate contributor breakdown section."""
        if not analysis.contributors:
            return "## Contributors\n\nNo commits found in the analysis period."

        # Sort contributors by total changes
        sorted_contributors = sorted(
            analysis.contributors.values(),
            key=lambda c: c.total_changes,
            reverse=True,
        )

        rows = []
        for c in sorted_contributors:
            rows.append(
                f"| {c.name} | {c.commits} | {c.insertions:,} | {c.deletions:,} | {c.total_changes:,} |"
            )

        table = "\n".join(rows)

        return f"""## Contributors

| Name | Commits | Insertions | Deletions | Total Changes |
|------|---------|------------|-----------|---------------|
{table}"""

    def _generate_features_section(self, feature_analysis: FeatureAnalysis) -> str:
        """Generate features section."""
        if not feature_analysis.features:
            return "## Features & Work Items\n\nNo features identified in the analysis period."

        # Group by type
        by_type: dict[str, list[dict]] = {}
        for f in feature_analysis.features:
            ftype = f.get("type", "other")
            if ftype not in by_type:
                by_type[ftype] = []
            by_type[ftype].append(f)

        sections = ["## Features & Work Items"]

        type_labels = {
            "feature": "New Features",
            "bugfix": "Bug Fixes",
            "refactor": "Refactoring",
            "docs": "Documentation",
            "test": "Testing",
            "chore": "Maintenance",
            "other": "Other",
        }

        for ftype, label in type_labels.items():
            if ftype in by_type:
                items = by_type[ftype]
                sections.append(f"\n### {label} ({len(items)})\n")
                for item in items:
                    commits = ", ".join(item.get("commits", [])[:5])
                    if len(item.get("commits", [])) > 5:
                        commits += "..."
                    sections.append(
                        f"- **{item.get('name', 'Unknown')}**: {item.get('description', 'No description')}\n"
                        f"  - Commits: `{commits}`"
                    )

        return "\n".join(sections)

    def _generate_effort_estimate(
        self,
        analysis: AnalysisResult,
        feature_analysis: FeatureAnalysis,
    ) -> str:
        """Generate effort estimation section."""
        hours = feature_analysis.estimated_hours

        # Calculate days (assuming 8-hour workdays)
        days = hours / 8 if hours > 0 else 0

        # Calculate per-contributor average
        avg_per_contributor = (
            hours / len(analysis.contributors) if analysis.contributors else 0
        )

        return f"""## Effort Estimation

Based on LLM analysis of commit complexity and volume:

| Metric | Value |
|--------|-------|
| **Estimated Total Hours** | {hours:.1f} hours |
| **Estimated Work Days** | {days:.1f} days (8-hour days) |
| **Average per Contributor** | {avg_per_contributor:.1f} hours |
| **Hours per Commit** | {hours / analysis.total_commits:.1f} hours | (average)

> **Note:** These estimates are based on AI analysis of commit messages and change volumes.
> Actual effort may vary based on code complexity, testing requirements, and team dynamics."""

    def _generate_commit_log(self, analysis: AnalysisResult) -> str:
        """Generate commit log section with collapsible details."""
        if not analysis.commits:
            return "## Commit Log\n\nNo commits found in the analysis period."

        # Include ALL commits
        commits = analysis.commits

        rows = []
        for c in commits:
            # Truncate long messages
            msg = c.message.split("\n")[0][:60]
            if len(c.message.split("\n")[0]) > 60:
                msg += "..."
            rows.append(
                f"| `{c.sha}` | {c.date.strftime('%Y-%m-%d')} | {c.author} | {msg} | +{c.insertions}/-{c.deletions} |"
            )

        table = "\n".join(rows)

        # Use HTML details/summary for collapsible section (works in GitHub Markdown)
        return f"""## Commit Log

<details>
<summary>Click to expand all {len(commits)} commits</summary>

| SHA | Date | Author | Message | Changes |
|-----|------|--------|---------|---------|
{table}

</details>"""

    def _generate_footer(self) -> str:
        """Generate report footer."""
        return """---

*Report generated by Git Analyzer*"""

    def save(
        self,
        report: str,
        output_path: str | Path,
    ) -> Path:
        """Save report to a file.

        Args:
            report: The report content.
            output_path: Path to save the report.

        Returns:
            Path to the saved report.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        return output_path
