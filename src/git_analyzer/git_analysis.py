"""Git repository analysis module."""

import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterator

from git import Repo
from git.objects.commit import Commit


@dataclass
class CommitInfo:
    """Information about a single commit."""

    sha: str
    author: str
    author_email: str
    date: datetime
    message: str
    files_changed: int
    insertions: int
    deletions: int


@dataclass
class ContributorStats:
    """Statistics for a contributor."""

    name: str
    email: str
    commits: int = 0
    insertions: int = 0
    deletions: int = 0
    files_changed: int = 0

    @property
    def total_changes(self) -> int:
        """Total lines changed (insertions + deletions)."""
        return self.insertions + self.deletions


@dataclass
class RepoStats:
    """Overall repository statistics."""

    total_files: int = 0
    total_lines: int = 0
    python_files: int = 0
    python_lines: int = 0
    modules: list[str] = field(default_factory=list)


@dataclass
class AnalysisResult:
    """Complete analysis result."""

    repo_path: str
    start_date: datetime
    end_date: datetime
    repo_stats: RepoStats
    commits: list[CommitInfo]
    contributors: dict[str, ContributorStats]

    @property
    def total_commits(self) -> int:
        """Total number of commits in the analysis period."""
        return len(self.commits)

    @property
    def total_insertions(self) -> int:
        """Total insertions across all commits."""
        return sum(c.insertions for c in self.commits)

    @property
    def total_deletions(self) -> int:
        """Total deletions across all commits."""
        return sum(c.deletions for c in self.commits)

    @property
    def total_changes(self) -> int:
        """Total lines changed."""
        return self.total_insertions + self.total_deletions


class GitAnalyzer:
    """Analyzes Git repositories for work and effort metrics."""

    # File extensions to count as code
    CODE_EXTENSIONS = {
        ".py",
        ".js",
        ".ts",
        ".jsx",
        ".tsx",
        ".java",
        ".c",
        ".cpp",
        ".h",
        ".hpp",
        ".cs",
        ".go",
        ".rs",
        ".rb",
        ".php",
        ".swift",
        ".kt",
        ".scala",
        ".vue",
        ".svelte",
    }

    def __init__(self, repo_path: str):
        """Initialize the analyzer with a repository path.

        Args:
            repo_path: Path to the Git repository.

        Raises:
            ValueError: If the path is not a valid Git repository.
        """
        self.repo_path = Path(repo_path).resolve()
        if not (self.repo_path / ".git").exists():
            raise ValueError(f"Not a valid Git repository: {repo_path}")
        self.repo = Repo(self.repo_path)

    def analyze(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> AnalysisResult:
        """Analyze the repository within a date range.

        Args:
            start_date: Start of the analysis period.
            end_date: End of the analysis period.

        Returns:
            AnalysisResult with all metrics.
        """
        # Get repository statistics
        repo_stats = self._get_repo_stats()

        # Get commits in date range
        commits = list(self._get_commits_in_range(start_date, end_date))

        # Aggregate contributor statistics
        contributors = self._aggregate_contributor_stats(commits)

        return AnalysisResult(
            repo_path=str(self.repo_path),
            start_date=start_date,
            end_date=end_date,
            repo_stats=repo_stats,
            commits=commits,
            contributors=contributors,
        )

    def _get_repo_stats(self) -> RepoStats:
        """Get current repository statistics."""
        stats = RepoStats()
        modules = set()

        for root, dirs, files in os.walk(self.repo_path):
            # Skip .git directory and common non-code directories
            dirs[:] = [
                d
                for d in dirs
                if d not in {".git", "__pycache__", "node_modules", ".venv", "venv", ".tox", "dist", "build"}
            ]

            rel_root = Path(root).relative_to(self.repo_path)

            for file in files:
                file_path = Path(root) / file
                ext = file_path.suffix.lower()

                # Count all files
                stats.total_files += 1

                # Count Python files and modules
                if ext == ".py":
                    stats.python_files += 1

                    # Track Python modules (directories with __init__.py)
                    if file == "__init__.py":
                        module_path = str(rel_root).replace(os.sep, ".")
                        if module_path and module_path != ".":
                            modules.add(module_path)

                    # Count lines
                    try:
                        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                            lines = sum(1 for _ in f)
                            stats.python_lines += lines
                            stats.total_lines += lines
                    except (OSError, IOError):
                        pass

                elif ext in self.CODE_EXTENSIONS:
                    # Count lines for other code files
                    try:
                        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                            stats.total_lines += sum(1 for _ in f)
                    except (OSError, IOError):
                        pass

        stats.modules = sorted(modules)
        return stats

    def _get_commits_in_range(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> Iterator[CommitInfo]:
        """Get commits within a date range.

        Args:
            start_date: Start of the period.
            end_date: End of the period.

        Yields:
            CommitInfo for each commit in the range.
        """
        try:
            commits = self.repo.iter_commits()
        except ValueError:
            # Repository has no commits
            return

        for commit in commits:
            commit_date = datetime.fromtimestamp(commit.committed_date)

            # Skip commits outside the date range
            if commit_date < start_date:
                break  # Commits are in reverse chronological order
            if commit_date > end_date:
                continue

            yield self._extract_commit_info(commit)

    def _extract_commit_info(self, commit: Commit) -> CommitInfo:
        """Extract information from a commit object.

        Args:
            commit: Git commit object.

        Returns:
            CommitInfo with commit details.
        """
        # Get diff statistics
        insertions = 0
        deletions = 0
        files_changed = 0

        try:
            if commit.parents:
                diff = commit.parents[0].diff(commit)
            else:
                # Initial commit - diff against empty tree
                diff = commit.diff(None)

            for d in diff:
                files_changed += 1

            # Get stats from commit
            stats = commit.stats
            insertions = stats.total["insertions"]
            deletions = stats.total["deletions"]
            files_changed = stats.total["files"]
        except Exception:
            # Some commits may have issues with diff calculation
            pass

        return CommitInfo(
            sha=commit.hexsha[:8],
            author=commit.author.name,
            author_email=commit.author.email,
            date=datetime.fromtimestamp(commit.committed_date),
            message=commit.message.strip(),
            files_changed=files_changed,
            insertions=insertions,
            deletions=deletions,
        )

    def _aggregate_contributor_stats(
        self,
        commits: list[CommitInfo],
    ) -> dict[str, ContributorStats]:
        """Aggregate statistics per contributor.

        Args:
            commits: List of commits to aggregate.

        Returns:
            Dictionary mapping contributor email to their stats.
        """
        contributors: dict[str, ContributorStats] = {}

        for commit in commits:
            email = commit.author_email.lower()
            if email not in contributors:
                contributors[email] = ContributorStats(
                    name=commit.author,
                    email=email,
                )

            stats = contributors[email]
            stats.commits += 1
            stats.insertions += commit.insertions
            stats.deletions += commit.deletions
            stats.files_changed += commit.files_changed

        return contributors
