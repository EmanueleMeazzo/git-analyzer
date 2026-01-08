"""Git repository analysis module."""

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterator

from git import Repo
from git.objects.commit import Commit


@dataclass
class MailmapEntry:
    """A single mailmap entry mapping an email/name to canonical values."""

    canonical_name: str
    canonical_email: str
    commit_name: str | None = None
    commit_email: str | None = None


class Mailmap:
    """Parses and applies .mailmap file mappings.

    The .mailmap format supports these patterns:
    - Proper Name <proper@email.com>
    - <proper@email.com> <commit@email.com>
    - Proper Name <proper@email.com> <commit@email.com>
    - Proper Name <proper@email.com> Commit Name <commit@email.com>

    See: https://git-scm.com/docs/gitmailmap
    """

    # Regex to parse mailmap lines
    # Matches: Name <email> [Name2 <email2>]
    MAILMAP_PATTERN = re.compile(
        r"^(?P<name1>[^<]*?)\s*<(?P<email1>[^>]+)>"
        r"(?:\s+(?P<name2>[^<]*?)\s*<(?P<email2>[^>]+)>)?$"
    )

    def __init__(self, repo_path: Path):
        """Initialize mailmap from a repository.

        Args:
            repo_path: Path to the Git repository.
        """
        self.entries: list[MailmapEntry] = []
        self._email_map: dict[str, tuple[str, str]] = {}  # email -> (name, email)
        self._name_email_map: dict[tuple[str, str], tuple[str, str]] = {}

        mailmap_path = repo_path / ".mailmap"
        if mailmap_path.exists():
            self._parse_mailmap(mailmap_path)

    def _parse_mailmap(self, mailmap_path: Path) -> None:
        """Parse a .mailmap file.

        Args:
            mailmap_path: Path to the .mailmap file.
        """
        try:
            content = mailmap_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return

        for line in content.splitlines():
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith("#"):
                continue

            match = self.MAILMAP_PATTERN.match(line)
            if not match:
                continue

            name1 = match.group("name1").strip()
            email1 = match.group("email1").strip().lower()
            name2 = match.group("name2")
            email2 = match.group("email2")

            if name2:
                name2 = name2.strip()
            if email2:
                email2 = email2.strip().lower()

            entry = MailmapEntry(
                canonical_name=name1 if name1 else None,
                canonical_email=email1,
                commit_name=name2,
                commit_email=email2,
            )
            self.entries.append(entry)

            # Build lookup maps
            if email2:
                # Map commit email to canonical
                self._email_map[email2] = (name1 or name2 or "", email1)
                if name2:
                    # Also map name+email combination
                    self._name_email_map[(name2.lower(), email2)] = (name1, email1)
            elif name1 and email1:
                # Just canonical name/email, map the email
                self._email_map[email1] = (name1, email1)

    def resolve(self, name: str, email: str) -> tuple[str, str]:
        """Resolve a name and email to canonical values.

        Args:
            name: Commit author name.
            email: Commit author email.

        Returns:
            Tuple of (canonical_name, canonical_email).
        """
        email_lower = email.lower()
        name_lower = name.lower()

        # First try exact name+email match
        if (name_lower, email_lower) in self._name_email_map:
            return self._name_email_map[(name_lower, email_lower)]

        # Then try email-only match
        if email_lower in self._email_map:
            canonical_name, canonical_email = self._email_map[email_lower]
            # If canonical name is empty, keep original name
            return (canonical_name or name, canonical_email)

        # No mapping found, return original
        return (name, email)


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
        self.mailmap = Mailmap(self.repo_path)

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

        # Apply mailmap to resolve canonical name/email
        author_name, author_email = self.mailmap.resolve(
            commit.author.name, commit.author.email
        )

        return CommitInfo(
            sha=commit.hexsha[:8],
            author=author_name,
            author_email=author_email,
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

        Uses canonical email (from mailmap) as the key for grouping.

        Args:
            commits: List of commits to aggregate.

        Returns:
            Dictionary mapping contributor email to their stats.
        """
        contributors: dict[str, ContributorStats] = {}

        for commit in commits:
            # Use canonical email as the key (already resolved via mailmap)
            email_key = commit.author_email.lower()

            if email_key not in contributors:
                contributors[email_key] = ContributorStats(
                    name=commit.author,
                    email=commit.author_email,
                )

            stats = contributors[email_key]
            stats.commits += 1
            stats.insertions += commit.insertions
            stats.deletions += commit.deletions
            stats.files_changed += commit.files_changed

        return contributors
