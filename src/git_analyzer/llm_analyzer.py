"""LLM-based commit analysis using Azure OpenAI via LangChain."""

import os
import sys
from dataclasses import dataclass, field

from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from pydantic import BaseModel, Field


# Pydantic schemas for structured output
class FeatureItem(BaseModel):
    """A single feature or work item identified from commits."""

    name: str = Field(description="Short descriptive name for this feature/work item")
    type: str = Field(
        description="Type of work: feature, bugfix, refactor, docs, chore, or test"
    )
    description: str = Field(description="Brief description of what was done")
    commits: list[str] = Field(
        description="List of commit SHAs that belong to this feature"
    )


class CommitAnalysisResult(BaseModel):
    """Structured result from analyzing commits."""

    features: list[FeatureItem] = Field(
        description="List of distinct features/work items identified"
    )
    estimated_hours: float = Field(
        description="Estimated total working hours for all changes"
    )
    summary: str = Field(
        description="Brief summary of the overall development activity"
    )


@dataclass
class FeatureAnalysis:
    """Analysis of features from commits."""

    features: list[dict[str, str]] = field(default_factory=list)
    estimated_hours: float = 0.0
    summary: str = ""


class LLMAnalyzer:
    """Analyzes Git commits using Azure OpenAI LLM."""

    # Maximum commits per batch to avoid context overflow
    MAX_COMMITS_PER_BATCH = 50

    def __init__(self):
        """Initialize the LLM analyzer with Azure OpenAI.

        Raises:
            ValueError: If required environment variables are not set.
        """
        # Load environment variables from .env file
        load_dotenv()

        # Validate required environment variables
        required_vars = [
            "AZURE_OPENAI_API_KEY",
            "AZURE_OPENAI_ENDPOINT",
            "AZURE_OPENAI_DEPLOYMENT_NAME",
        ]
        missing = [var for var in required_vars if not os.environ.get(var)]
        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}. "
                "Please configure your .env file with Azure OpenAI credentials."
            )

        # Initialize base LLM
        try:
            self.llm = AzureChatOpenAI(
                azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
                api_version=os.environ.get("OPENAI_API_VERSION", "2025-03-01-preview"),
                temperature=0,
                max_tokens=4096,
            )
        except Exception:
            self.llm = AzureChatOpenAI(
                azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
                api_version=os.environ.get("OPENAI_API_VERSION", "2025-03-01-preview"),
                max_tokens=4096,
            )

        # Create structured output version for commit analysis
        self.structured_llm = self.llm.with_structured_output(CommitAnalysisResult)

    def analyze_commits(self, commits_data: list[dict]) -> FeatureAnalysis:
        """Analyze commits to identify features and estimate effort.

        For large commit sets, processes in batches to avoid context overflow.

        Args:
            commits_data: List of commit dictionaries with sha, author, date, message.

        Returns:
            FeatureAnalysis with identified features and estimated hours.
        """
        if not commits_data:
            return FeatureAnalysis(
                features=[],
                estimated_hours=0,
                summary="No commits to analyze.",
            )

        # Calculate fallback estimation in case LLM fails
        fallback_hours = self._estimate_hours_heuristic(commits_data)

        # If we have many commits, process in batches
        if len(commits_data) > self.MAX_COMMITS_PER_BATCH:
            return self._analyze_in_batches(commits_data, fallback_hours)

        # Single batch analysis
        return self._analyze_batch(commits_data, fallback_hours)

    def _analyze_in_batches(
        self, commits_data: list[dict], fallback_hours: float
    ) -> FeatureAnalysis:
        """Analyze commits in batches and merge results.

        Args:
            commits_data: All commits to analyze.
            fallback_hours: Fallback hour estimation if LLM fails.

        Returns:
            Merged FeatureAnalysis from all batches.
        """
        all_features = []
        total_hours = 0.0
        batch_summaries = []
        successful_batches = 0

        # Split into batches
        batches = [
            commits_data[i : i + self.MAX_COMMITS_PER_BATCH]
            for i in range(0, len(commits_data), self.MAX_COMMITS_PER_BATCH)
        ]

        print(
            f"  Processing {len(commits_data)} commits in {len(batches)} batches...",
            file=sys.stderr,
        )

        for i, batch in enumerate(batches):
            print(
                f"  Analyzing batch {i + 1}/{len(batches)} ({len(batch)} commits)...",
                file=sys.stderr,
            )

            try:
                result = self._analyze_batch(batch, fallback_hours=0)

                if result.features or result.estimated_hours > 0:
                    all_features.extend(result.features)
                    total_hours += result.estimated_hours
                    if result.summary and "failed" not in result.summary.lower():
                        batch_summaries.append(result.summary)
                    successful_batches += 1
            except Exception as e:
                print(f"  Warning: Batch {i + 1} failed: {e}", file=sys.stderr)
                continue

        # If all batches failed, use fallback
        if successful_batches == 0:
            return FeatureAnalysis(
                features=[],
                estimated_hours=fallback_hours,
                summary=f"LLM analysis failed for all batches. Using heuristic estimation: ~{fallback_hours:.1f} hours based on {len(commits_data)} commits and code changes.",
            )

        # Generate overall summary if we have batch summaries
        if batch_summaries:
            overall_summary = self._generate_overall_summary(
                batch_summaries, len(commits_data), total_hours, len(all_features)
            )
        else:
            overall_summary = f"Analyzed {len(commits_data)} commits identifying {len(all_features)} work items with estimated {total_hours:.1f} hours of effort."

        return FeatureAnalysis(
            features=all_features,
            estimated_hours=total_hours,
            summary=overall_summary,
        )

    def _analyze_batch(
        self, commits_data: list[dict], fallback_hours: float
    ) -> FeatureAnalysis:
        """Analyze a single batch of commits using structured output.

        Args:
            commits_data: Commits in this batch.
            fallback_hours: Fallback hours if LLM fails.

        Returns:
            FeatureAnalysis for this batch.
        """
        # Prepare commit summary for LLM
        commits_text = self._format_commits_for_analysis(commits_data)

        # Create the analysis prompt (schema is enforced by structured output)
        prompt = f"""Analyze the following Git commits and identify:
1. Distinct features/work items (group related commits together)
2. Estimated total working hours based on complexity and volume
3. A brief summary of the development activity

Guidelines for classification:
- feature: New functionality or capabilities
- bugfix: Bug fixes and error corrections
- refactor: Code restructuring without behavior change
- docs: Documentation updates
- chore: Maintenance, dependencies, configuration
- test: Test additions or modifications

Guidelines for hour estimation:
- Simple commits (typos, config): 0.25-0.5 hours
- Small features/fixes: 1-2 hours
- Medium features: 2-4 hours
- Large features: 4-8 hours
- Complex multi-commit features: 8-16+ hours

Account for code review, testing, and context switching time.

COMMITS TO ANALYZE:
{commits_text}"""

        try:
            # Call the LLM with structured output - guaranteed to match schema
            result: CommitAnalysisResult = self.structured_llm.invoke(prompt)

            # Convert Pydantic model to our dataclass format
            features = [
                {
                    "name": f.name,
                    "type": f.type,
                    "description": f.description,
                    "commits": f.commits,
                }
                for f in result.features
            ]

            return FeatureAnalysis(
                features=features,
                estimated_hours=result.estimated_hours,
                summary=result.summary,
            )

        except Exception as e:
            print(f"  LLM call failed: {e}", file=sys.stderr)
            # Return fallback on any error
            if fallback_hours > 0:
                return FeatureAnalysis(
                    features=[],
                    estimated_hours=fallback_hours,
                    summary=f"LLM analysis failed ({type(e).__name__}). Using heuristic estimation.",
                )
            return FeatureAnalysis(features=[], estimated_hours=0, summary="")

    def _format_commits_for_analysis(self, commits_data: list[dict]) -> str:
        """Format commits for LLM analysis.

        Args:
            commits_data: List of commit dictionaries.

        Returns:
            Formatted string of commits.
        """
        lines = []
        for c in commits_data:
            # Truncate very long commit messages
            message = c["message"]
            if len(message) > 200:
                message = message[:200] + "..."

            lines.append(
                f"[{c['sha']}] {c['date']} by {c['author']}\n"
                f"  Message: {message}\n"
                f"  Changes: +{c['insertions']}/-{c['deletions']} in {c['files_changed']} files"
            )
        return "\n\n".join(lines)

    def _generate_overall_summary(
        self,
        batch_summaries: list[str],
        total_commits: int,
        total_hours: float,
        total_features: int,
    ) -> str:
        """Generate an overall summary from batch summaries.

        Args:
            batch_summaries: Summaries from each batch.
            total_commits: Total number of commits analyzed.
            total_hours: Total estimated hours.
            total_features: Total features identified.

        Returns:
            Overall summary string.
        """
        try:
            # Try to use LLM to synthesize summaries
            summaries_text = "\n\n".join(
                f"- {s}" for s in batch_summaries[:10]  # Limit to 10 summaries
            )

            prompt = f"""Synthesize these batch analysis summaries into a single coherent summary paragraph (2-3 sentences) about the overall development activity:

{summaries_text}

Context: {total_commits} total commits, {total_features} work items identified, ~{total_hours:.1f} estimated hours.

Return ONLY the summary paragraph."""

            response = self.llm.invoke(prompt)
            if response.content and len(response.content.strip()) > 20:
                return response.content.strip()
        except Exception:
            pass

        # Fallback to simple summary
        return f"Analyzed {total_commits} commits across the period, identifying {total_features} distinct work items. The development effort is estimated at approximately {total_hours:.1f} hours."

    def _estimate_hours_heuristic(self, commits_data: list[dict]) -> float:
        """Estimate hours using heuristics when LLM fails.

        Args:
            commits_data: List of commit dictionaries.

        Returns:
            Estimated hours.
        """
        total_insertions = sum(c.get("insertions", 0) for c in commits_data)
        total_deletions = sum(c.get("deletions", 0) for c in commits_data)
        num_commits = len(commits_data)

        # Base estimation: ~20 lines of production code per hour
        lines_per_hour = 20

        # Deletions typically require less effort than insertions
        weighted_lines = total_insertions + (total_deletions * 0.3)

        # Base hours from line changes
        hours = weighted_lines / lines_per_hour

        # Add overhead for each commit (context switching, testing, review)
        hours += num_commits * 0.25

        # Cap at reasonable bounds
        min_hours = num_commits * 0.1  # At least 6 min per commit
        max_hours = num_commits * 4  # At most 4 hours per commit

        return round(max(min_hours, min(hours, max_hours)), 1)

    def estimate_hours_for_changes(
        self,
        total_insertions: int,
        total_deletions: int,
        num_commits: int,
        num_contributors: int,
    ) -> float:
        """Provide a rough hour estimate based on change metrics.

        Args:
            total_insertions: Total lines added.
            total_deletions: Total lines deleted.
            num_commits: Number of commits.
            num_contributors: Number of unique contributors.

        Returns:
            Estimated hours.
        """
        # Base estimation: ~20 lines of production code per hour
        lines_per_hour = 20

        # Deletions typically require less effort than insertions
        weighted_lines = total_insertions + (total_deletions * 0.5)

        # Base hours from line changes
        hours = weighted_lines / lines_per_hour

        # Add overhead for context switching between commits
        hours += num_commits * 0.1

        # Add overhead for coordination if multiple contributors
        if num_contributors > 1:
            hours *= 1 + (num_contributors - 1) * 0.1

        return round(hours, 1)
