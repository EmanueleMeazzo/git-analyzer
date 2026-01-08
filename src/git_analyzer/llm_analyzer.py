"""LLM-based commit analysis using Azure OpenAI via LangChain."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI


@dataclass
class FeatureAnalysis:
    """Analysis of features from commits."""

    features: list[dict[str, str]]
    estimated_hours: float
    summary: str


class LLMAnalyzer:
    """Analyzes Git commits using Azure OpenAI LLM."""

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

        try:
            self.llm = AzureChatOpenAI(
                azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
                api_version=os.environ.get("OPENAI_API_VERSION", "2025-03-01-preview"),
                temperature=0,
                max_tokens=4096,
            )
        except Exception as e:
            self.llm = AzureChatOpenAI(
                azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT_NAME"],
                api_version=os.environ.get("OPENAI_API_VERSION", "2025-03-01-preview"),
                max_tokens=4096,)

    def analyze_commits(self, commits_data: list[dict]) -> FeatureAnalysis:
        """Analyze commits to identify features and estimate effort.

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

        # Prepare commit summary for LLM
        commits_text = self._format_commits_for_analysis(commits_data)

        # Create the analysis prompt
        prompt = f"""Analyze the following Git commits and provide:
1. A list of distinct features/work items developed (group related commits together)
2. An estimate of total working hours based on the complexity and volume of changes
3. A brief summary of the development activity

For each feature, provide:
- name: A short descriptive name
- type: One of "feature", "bugfix", "refactor", "docs", "chore", "test"
- description: Brief description of what was done
- commits: List of commit SHAs that belong to this feature

Use these guidelines for hour estimation:
- Simple commits (typos, config changes): 0.25-0.5 hours
- Small features/fixes: 1-2 hours
- Medium features: 2-4 hours
- Large features: 4-8 hours
- Complex features spanning multiple commits: 8-16+ hours

Consider that experienced developers work faster, but also account for:
- Code review time
- Testing time
- Documentation time
- Context switching between tasks

COMMITS:
{commits_text}

Respond in this exact JSON format:
{{
    "features": [
        {{
            "name": "Feature name",
            "type": "feature|bugfix|refactor|docs|chore|test",
            "description": "Brief description",
            "commits": ["sha1", "sha2"]
        }}
    ],
    "estimated_hours": 10.5,
    "summary": "Overall summary of development activity"
}}

IMPORTANT: Return ONLY valid JSON, no additional text or markdown formatting."""

        # Call the LLM
        response = self.llm.invoke(prompt)
        content = response.content

        # Parse the response
        return self._parse_llm_response(content)

    def _format_commits_for_analysis(self, commits_data: list[dict]) -> str:
        """Format commits for LLM analysis.

        Args:
            commits_data: List of commit dictionaries.

        Returns:
            Formatted string of commits.
        """
        lines = []
        for c in commits_data:
            lines.append(
                f"[{c['sha']}] {c['date']} by {c['author']}\n"
                f"  Message: {c['message']}\n"
                f"  Changes: +{c['insertions']}/-{c['deletions']} in {c['files_changed']} files"
            )
        return "\n\n".join(lines)

    def _parse_llm_response(self, content: str) -> FeatureAnalysis:
        """Parse LLM response into FeatureAnalysis.

        Args:
            content: Raw LLM response content.

        Returns:
            FeatureAnalysis object.
        """
        import json

        try:
            # Clean up potential markdown formatting
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

            data = json.loads(content)

            return FeatureAnalysis(
                features=data.get("features", []),
                estimated_hours=float(data.get("estimated_hours", 0)),
                summary=data.get("summary", "Unable to generate summary."),
            )
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            # Return a fallback if parsing fails
            return FeatureAnalysis(
                features=[],
                estimated_hours=0,
                summary=f"Failed to parse LLM response: {e}. Raw response: {content[:500]}",
            )

    def estimate_hours_for_changes(
        self,
        total_insertions: int,
        total_deletions: int,
        num_commits: int,
        num_contributors: int,
    ) -> float:
        """Provide a rough hour estimate based on change metrics.

        This is a supplementary estimation that can be used alongside LLM analysis.

        Args:
            total_insertions: Total lines added.
            total_deletions: Total lines deleted.
            num_commits: Number of commits.
            num_contributors: Number of unique contributors.

        Returns:
            Estimated hours.
        """
        # Base estimation: ~20 lines of production code per hour
        # This accounts for design, implementation, testing, review
        lines_per_hour = 20

        total_changes = total_insertions + total_deletions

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
