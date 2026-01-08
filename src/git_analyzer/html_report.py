"""HTML report generation module."""

import html
from datetime import datetime
from pathlib import Path

from .git_analysis import AnalysisResult
from .llm_analyzer import FeatureAnalysis


class HTMLReportGenerator:
    """Generates beautiful HTML reports from analysis results."""

    def generate(
        self,
        analysis: AnalysisResult,
        feature_analysis: FeatureAnalysis,
    ) -> str:
        """Generate a complete HTML report.

        Args:
            analysis: Git repository analysis results.
            feature_analysis: LLM-based feature analysis.

        Returns:
            HTML formatted report string.
        """
        repo_name = Path(analysis.repo_path).name

        # Prepare data
        contributors_html = self._generate_contributors_table(analysis)
        features_html = self._generate_features_section(feature_analysis)
        commits_html = self._generate_commits_table(analysis)

        # Calculate metrics
        num_features = len([f for f in feature_analysis.features if f.get("type") == "feature"])
        num_bugfixes = len([f for f in feature_analysis.features if f.get("type") == "bugfix"])
        num_other = len(feature_analysis.features) - num_features - num_bugfixes

        hours = feature_analysis.estimated_hours
        days = hours / 8 if hours > 0 else 0
        avg_per_contributor = hours / len(analysis.contributors) if analysis.contributors else 0

        return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Git Analysis Report - {html.escape(repo_name)}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-primary: #0a0e14;
            --bg-secondary: #0d1117;
            --bg-tertiary: #161b22;
            --bg-card: #1a1f26;
            --bg-card-hover: #21262d;
            --border-primary: #30363d;
            --border-accent: #238636;
            --text-primary: #e6edf3;
            --text-secondary: #8b949e;
            --text-muted: #6e7681;
            --accent-primary: #00d9ff;
            --accent-secondary: #7ee787;
            --accent-tertiary: #a371f7;
            --accent-warning: #d29922;
            --accent-danger: #f85149;
            --accent-glow: rgba(0, 217, 255, 0.15);
            --gradient-accent: linear-gradient(135deg, #00d9ff 0%, #7ee787 50%, #a371f7 100%);
            --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
            --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.4);
            --shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.5);
            --shadow-glow: 0 0 40px rgba(0, 217, 255, 0.1);
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        html {{
            scroll-behavior: smooth;
        }}

        body {{
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
            min-height: 100vh;
        }}

        /* Scrollbar */
        ::-webkit-scrollbar {{
            width: 8px;
            height: 8px;
        }}

        ::-webkit-scrollbar-track {{
            background: var(--bg-secondary);
        }}

        ::-webkit-scrollbar-thumb {{
            background: var(--border-primary);
            border-radius: 4px;
        }}

        ::-webkit-scrollbar-thumb:hover {{
            background: var(--text-muted);
        }}

        /* Layout */
        .layout {{
            display: flex;
            min-height: 100vh;
        }}

        /* Sidebar Navigation */
        .sidebar {{
            width: 280px;
            background: var(--bg-secondary);
            border-right: 1px solid var(--border-primary);
            position: fixed;
            top: 0;
            left: 0;
            height: 100vh;
            overflow-y: auto;
            z-index: 100;
            display: flex;
            flex-direction: column;
        }}

        .sidebar-header {{
            padding: 24px;
            border-bottom: 1px solid var(--border-primary);
            background: linear-gradient(180deg, var(--bg-tertiary) 0%, var(--bg-secondary) 100%);
        }}

        .logo {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
        }}

        .logo-icon {{
            width: 40px;
            height: 40px;
            background: var(--gradient-accent);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: 'JetBrains Mono', monospace;
            font-weight: 700;
            font-size: 18px;
            color: var(--bg-primary);
        }}

        .logo-text {{
            font-weight: 700;
            font-size: 18px;
            background: var(--gradient-accent);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}

        .repo-name {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 14px;
            color: var(--text-secondary);
            padding: 8px 12px;
            background: var(--bg-primary);
            border-radius: 6px;
            border: 1px solid var(--border-primary);
            word-break: break-all;
        }}

        .nav-section {{
            padding: 16px;
            flex: 1;
        }}

        .nav-label {{
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: var(--text-muted);
            padding: 8px 12px;
        }}

        .nav-item {{
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 12px 16px;
            color: var(--text-secondary);
            text-decoration: none;
            border-radius: 8px;
            margin-bottom: 4px;
            transition: all 0.2s ease;
            font-size: 14px;
            font-weight: 500;
        }}

        .nav-item:hover {{
            background: var(--bg-tertiary);
            color: var(--text-primary);
        }}

        .nav-item.active {{
            background: var(--accent-glow);
            color: var(--accent-primary);
            border: 1px solid rgba(0, 217, 255, 0.2);
        }}

        .nav-icon {{
            width: 20px;
            height: 20px;
            opacity: 0.7;
        }}

        .nav-item:hover .nav-icon,
        .nav-item.active .nav-icon {{
            opacity: 1;
        }}

        .sidebar-footer {{
            padding: 16px 24px;
            border-top: 1px solid var(--border-primary);
            font-size: 12px;
            color: var(--text-muted);
        }}

        .generated-date {{
            font-family: 'JetBrains Mono', monospace;
        }}

        /* Main Content */
        .main-content {{
            flex: 1;
            margin-left: 280px;
            min-height: 100vh;
        }}

        .hero {{
            background: linear-gradient(135deg, var(--bg-secondary) 0%, var(--bg-tertiary) 100%);
            border-bottom: 1px solid var(--border-primary);
            padding: 48px;
            position: relative;
            overflow: hidden;
        }}

        .hero::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background:
                radial-gradient(circle at 20% 50%, rgba(0, 217, 255, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 80% 20%, rgba(126, 231, 135, 0.06) 0%, transparent 40%),
                radial-gradient(circle at 40% 80%, rgba(163, 113, 247, 0.05) 0%, transparent 40%);
            pointer-events: none;
        }}

        .hero-content {{
            position: relative;
            max-width: 1200px;
            margin: 0 auto;
        }}

        .hero-title {{
            font-size: 36px;
            font-weight: 700;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 16px;
        }}

        .hero-badge {{
            font-size: 12px;
            font-weight: 600;
            padding: 4px 12px;
            background: var(--accent-glow);
            border: 1px solid rgba(0, 217, 255, 0.3);
            border-radius: 20px;
            color: var(--accent-primary);
        }}

        .hero-subtitle {{
            font-size: 16px;
            color: var(--text-secondary);
            margin-bottom: 24px;
        }}

        .hero-meta {{
            display: flex;
            gap: 32px;
            flex-wrap: wrap;
        }}

        .meta-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 14px;
            color: var(--text-secondary);
        }}

        .meta-item svg {{
            width: 16px;
            height: 16px;
            opacity: 0.7;
        }}

        .meta-value {{
            font-family: 'JetBrains Mono', monospace;
            color: var(--text-primary);
        }}

        /* Content Sections */
        .content {{
            padding: 48px;
            max-width: 1200px;
            margin: 0 auto;
        }}

        .section {{
            margin-bottom: 48px;
            opacity: 0;
            transform: translateY(20px);
            animation: fadeInUp 0.6s ease forwards;
        }}

        .section:nth-child(1) {{ animation-delay: 0.1s; }}
        .section:nth-child(2) {{ animation-delay: 0.2s; }}
        .section:nth-child(3) {{ animation-delay: 0.3s; }}
        .section:nth-child(4) {{ animation-delay: 0.4s; }}
        .section:nth-child(5) {{ animation-delay: 0.5s; }}
        .section:nth-child(6) {{ animation-delay: 0.6s; }}

        @keyframes fadeInUp {{
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        .section-header {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 24px;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--border-primary);
        }}

        .section-icon {{
            width: 32px;
            height: 32px;
            background: var(--bg-tertiary);
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        .section-icon svg {{
            width: 18px;
            height: 18px;
            color: var(--accent-primary);
        }}

        .section-title {{
            font-size: 20px;
            font-weight: 600;
        }}

        /* Stats Grid */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}

        .stat-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-primary);
            border-radius: 12px;
            padding: 20px;
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }}

        .stat-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: var(--gradient-accent);
            opacity: 0;
            transition: opacity 0.3s ease;
        }}

        .stat-card:hover {{
            border-color: var(--accent-primary);
            box-shadow: var(--shadow-glow);
            transform: translateY(-2px);
        }}

        .stat-card:hover::before {{
            opacity: 1;
        }}

        .stat-label {{
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: var(--text-muted);
            margin-bottom: 8px;
        }}

        .stat-value {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 28px;
            font-weight: 700;
            color: var(--text-primary);
            line-height: 1.2;
        }}

        .stat-value.accent {{
            color: var(--accent-primary);
        }}

        .stat-value.success {{
            color: var(--accent-secondary);
        }}

        .stat-value.purple {{
            color: var(--accent-tertiary);
        }}

        .stat-change {{
            font-size: 12px;
            color: var(--text-secondary);
            margin-top: 4px;
        }}

        /* Summary Card */
        .summary-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-primary);
            border-radius: 12px;
            padding: 24px;
            margin-top: 16px;
        }}

        .summary-title {{
            font-size: 14px;
            font-weight: 600;
            color: var(--accent-primary);
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .summary-text {{
            color: var(--text-secondary);
            line-height: 1.8;
            font-size: 15px;
            max-width: 900px;
            text-align: justify;
            hyphens: auto;
        }}

        .summary-text-formatted {{
            color: var(--text-secondary);
            line-height: 1.8;
            font-size: 15px;
            max-width: 900px;
        }}

        .summary-text-formatted p {{
            margin-bottom: 12px;
        }}

        .summary-text-formatted p:last-child {{
            margin-bottom: 0;
        }}

        .summary-text-formatted strong {{
            color: var(--text-primary);
            font-weight: 600;
        }}

        .summary-text-formatted ul {{
            margin: 12px 0;
            padding-left: 24px;
        }}

        .summary-text-formatted li {{
            margin-bottom: 6px;
        }}

        /* Tables */
        .table-container {{
            background: var(--bg-card);
            border: 1px solid var(--border-primary);
            border-radius: 12px;
            overflow: hidden;
        }}

        .table-wrapper {{
            overflow-x: auto;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
        }}

        th {{
            background: var(--bg-tertiary);
            padding: 14px 20px;
            text-align: left;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: var(--text-muted);
            border-bottom: 1px solid var(--border-primary);
            white-space: nowrap;
        }}

        td {{
            padding: 16px 20px;
            border-bottom: 1px solid var(--border-primary);
            font-size: 14px;
            vertical-align: middle;
        }}

        tr:last-child td {{
            border-bottom: none;
        }}

        tr:hover td {{
            background: var(--bg-card-hover);
        }}

        .contributor-cell {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}

        .contributor-avatar {{
            width: 36px;
            height: 36px;
            border-radius: 50%;
            background: var(--gradient-accent);
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 600;
            font-size: 14px;
            color: var(--bg-primary);
        }}

        .contributor-name {{
            font-weight: 500;
        }}

        .contributor-email {{
            font-size: 12px;
            color: var(--text-muted);
            font-family: 'JetBrains Mono', monospace;
        }}

        .number-cell {{
            font-family: 'JetBrains Mono', monospace;
            text-align: right;
        }}

        .additions {{
            color: var(--accent-secondary);
        }}

        .deletions {{
            color: var(--accent-danger);
        }}

        /* Feature Cards */
        .features-grid {{
            display: flex;
            flex-direction: column;
            gap: 16px;
        }}

        .feature-group {{
            margin-bottom: 24px;
        }}

        .feature-group-header {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
        }}

        .feature-group-title {{
            font-size: 16px;
            font-weight: 600;
        }}

        .feature-count {{
            font-size: 12px;
            font-weight: 600;
            padding: 4px 10px;
            background: var(--bg-tertiary);
            border-radius: 12px;
            color: var(--text-secondary);
        }}

        .feature-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-primary);
            border-radius: 10px;
            padding: 16px 20px;
            margin-bottom: 8px;
            transition: all 0.2s ease;
        }}

        .feature-card:hover {{
            border-color: var(--border-accent);
            background: var(--bg-card-hover);
        }}

        .feature-header {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 16px;
            margin-bottom: 8px;
        }}

        .feature-name {{
            font-weight: 600;
            font-size: 15px;
        }}

        .feature-type {{
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            padding: 4px 10px;
            border-radius: 6px;
            white-space: nowrap;
        }}

        .feature-type.feature {{
            background: rgba(0, 217, 255, 0.15);
            color: var(--accent-primary);
        }}

        .feature-type.bugfix {{
            background: rgba(248, 81, 73, 0.15);
            color: var(--accent-danger);
        }}

        .feature-type.refactor {{
            background: rgba(163, 113, 247, 0.15);
            color: var(--accent-tertiary);
        }}

        .feature-type.docs {{
            background: rgba(210, 153, 34, 0.15);
            color: var(--accent-warning);
        }}

        .feature-type.test {{
            background: rgba(126, 231, 135, 0.15);
            color: var(--accent-secondary);
        }}

        .feature-type.chore {{
            background: rgba(139, 148, 158, 0.15);
            color: var(--text-secondary);
        }}

        .feature-description {{
            font-size: 14px;
            color: var(--text-secondary);
            margin-bottom: 12px;
        }}

        .feature-commits {{
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }}

        .commit-sha {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 12px;
            padding: 4px 8px;
            background: var(--bg-tertiary);
            border-radius: 4px;
            color: var(--text-secondary);
        }}

        /* Effort Section */
        .effort-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 16px;
        }}

        .effort-card {{
            background: var(--bg-card);
            border: 1px solid var(--border-primary);
            border-radius: 12px;
            padding: 24px;
            text-align: center;
        }}

        .effort-card.highlight {{
            background: linear-gradient(135deg, rgba(0, 217, 255, 0.1) 0%, rgba(126, 231, 135, 0.05) 100%);
            border-color: rgba(0, 217, 255, 0.3);
        }}

        .effort-value {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 36px;
            font-weight: 700;
            color: var(--accent-primary);
            margin-bottom: 8px;
        }}

        .effort-label {{
            font-size: 14px;
            color: var(--text-secondary);
        }}

        .effort-note {{
            margin-top: 24px;
            padding: 16px;
            background: var(--bg-tertiary);
            border-radius: 8px;
            font-size: 13px;
            color: var(--text-muted);
            border-left: 3px solid var(--accent-warning);
        }}

        /* Commit Log */
        .commit-message {{
            max-width: 400px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}

        .commit-sha-cell {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
            color: var(--accent-primary);
        }}

        .commit-date {{
            font-family: 'JetBrains Mono', monospace;
            color: var(--text-muted);
            font-size: 13px;
        }}

        .commit-changes {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
            white-space: nowrap;
        }}

        /* Modules List */
        .modules-grid {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 16px;
        }}

        .module-tag {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 12px;
            padding: 6px 12px;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-primary);
            border-radius: 6px;
            color: var(--text-secondary);
            transition: all 0.2s ease;
        }}

        .module-tag:hover {{
            border-color: var(--accent-primary);
            color: var(--accent-primary);
        }}

        /* Collapsible Section */
        .collapsible-section {{
            margin-top: 8px;
        }}

        .collapsible-toggle {{
            display: flex;
            align-items: center;
            gap: 12px;
            width: 100%;
            padding: 16px 20px;
            background: var(--bg-card);
            border: 1px solid var(--border-primary);
            border-radius: 12px;
            color: var(--text-primary);
            font-size: 14px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s ease;
        }}

        .collapsible-toggle:hover {{
            background: var(--bg-card-hover);
            border-color: var(--accent-primary);
        }}

        .collapsible-toggle.active {{
            border-radius: 12px 12px 0 0;
            border-bottom: none;
        }}

        .toggle-icon {{
            display: flex;
            align-items: center;
            justify-content: center;
            width: 24px;
            height: 24px;
            background: var(--bg-tertiary);
            border-radius: 6px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 16px;
            font-weight: 600;
            color: var(--accent-primary);
            transition: transform 0.2s ease;
        }}

        .collapsible-toggle.active .toggle-icon {{
            transform: rotate(45deg);
        }}

        .collapsible-content {{
            border: 1px solid var(--border-primary);
            border-top: none;
            border-radius: 0 0 12px 12px;
            overflow: hidden;
            animation: slideDown 0.3s ease;
        }}

        .collapsible-content .table-container {{
            border: none;
            border-radius: 0;
        }}

        @keyframes slideDown {{
            from {{
                opacity: 0;
                max-height: 0;
            }}
            to {{
                opacity: 1;
                max-height: 5000px;
            }}
        }}

        /* Responsive */
        @media (max-width: 1024px) {{
            .sidebar {{
                transform: translateX(-100%);
                transition: transform 0.3s ease;
            }}

            .sidebar.open {{
                transform: translateX(0);
            }}

            .main-content {{
                margin-left: 0;
            }}

            .mobile-header {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                padding: 16px 24px;
                background: var(--bg-secondary);
                border-bottom: 1px solid var(--border-primary);
                position: sticky;
                top: 0;
                z-index: 50;
            }}

            .menu-toggle {{
                width: 40px;
                height: 40px;
                background: var(--bg-tertiary);
                border: 1px solid var(--border-primary);
                border-radius: 8px;
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
                color: var(--text-primary);
            }}

            .overlay {{
                display: none;
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                background: rgba(0, 0, 0, 0.5);
                z-index: 99;
            }}

            .overlay.active {{
                display: block;
            }}
        }}

        @media (min-width: 1025px) {{
            .mobile-header {{
                display: none;
            }}
        }}

        @media (max-width: 640px) {{
            .hero {{
                padding: 32px 24px;
            }}

            .hero-title {{
                font-size: 24px;
                flex-direction: column;
                align-items: flex-start;
            }}

            .hero-meta {{
                flex-direction: column;
                gap: 12px;
            }}

            .content {{
                padding: 24px;
            }}

            .stats-grid {{
                grid-template-columns: 1fr 1fr;
            }}

            .stat-value {{
                font-size: 22px;
            }}

            .effort-value {{
                font-size: 28px;
            }}
        }}
    </style>
</head>
<body>
    <div class="layout">
        <!-- Sidebar Navigation -->
        <nav class="sidebar" id="sidebar">
            <div class="sidebar-header">
                <div class="logo">
                    <div class="logo-icon">GA</div>
                    <span class="logo-text">Git Analyzer</span>
                </div>
                <div class="repo-name">{html.escape(repo_name)}</div>
            </div>

            <div class="nav-section">
                <div class="nav-label">Report Sections</div>
                <a href="#overview" class="nav-item active">
                    <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="3" y="3" width="7" height="7" rx="1"/>
                        <rect x="14" y="3" width="7" height="7" rx="1"/>
                        <rect x="14" y="14" width="7" height="7" rx="1"/>
                        <rect x="3" y="14" width="7" height="7" rx="1"/>
                    </svg>
                    Overview
                </a>
                <a href="#activity" class="nav-item">
                    <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="22,12 18,12 15,21 9,3 6,12 2,12"/>
                    </svg>
                    Activity Summary
                </a>
                <a href="#contributors" class="nav-item">
                    <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
                        <circle cx="9" cy="7" r="4"/>
                        <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
                        <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
                    </svg>
                    Contributors
                </a>
                <a href="#features" class="nav-item">
                    <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polygon points="12,2 15.09,8.26 22,9.27 17,14.14 18.18,21.02 12,17.77 5.82,21.02 7,14.14 2,9.27 8.91,8.26"/>
                    </svg>
                    Features
                </a>
                <a href="#effort" class="nav-item">
                    <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"/>
                        <polyline points="12,6 12,12 16,14"/>
                    </svg>
                    Effort Estimate
                </a>
                <a href="#commits" class="nav-item">
                    <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="4"/>
                        <line x1="1.05" y1="12" x2="7" y2="12"/>
                        <line x1="17.01" y1="12" x2="22.96" y2="12"/>
                    </svg>
                    Commit Log
                </a>
            </div>

            <div class="sidebar-footer">
                <div>Generated by Git Analyzer</div>
                <div class="generated-date">{datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
            </div>
        </nav>

        <!-- Overlay for mobile -->
        <div class="overlay" id="overlay" onclick="toggleSidebar()"></div>

        <!-- Main Content -->
        <main class="main-content">
            <!-- Mobile Header -->
            <div class="mobile-header">
                <div class="logo">
                    <div class="logo-icon" style="width:32px;height:32px;font-size:14px;">GA</div>
                    <span class="logo-text" style="font-size:16px;">Git Analyzer</span>
                </div>
                <button class="menu-toggle" onclick="toggleSidebar()">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="3" y1="12" x2="21" y2="12"/>
                        <line x1="3" y1="6" x2="21" y2="6"/>
                        <line x1="3" y1="18" x2="21" y2="18"/>
                    </svg>
                </button>
            </div>

            <!-- Hero Section -->
            <div class="hero">
                <div class="hero-content">
                    <h1 class="hero-title">
                        Repository Analysis Report
                        <span class="hero-badge">AI-Powered</span>
                    </h1>
                    <p class="hero-subtitle">Comprehensive analysis of development activity, contributions, and effort estimation</p>
                    <div class="hero-meta">
                        <div class="meta-item">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
                            </svg>
                            <span class="meta-value">{html.escape(str(analysis.repo_path))}</span>
                        </div>
                        <div class="meta-item">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>
                                <line x1="16" y1="2" x2="16" y2="6"/>
                                <line x1="8" y1="2" x2="8" y2="6"/>
                                <line x1="3" y1="10" x2="21" y2="10"/>
                            </svg>
                            <span class="meta-value">{analysis.start_date.strftime('%Y-%m-%d')}</span>
                            <span>to</span>
                            <span class="meta-value">{analysis.end_date.strftime('%Y-%m-%d')}</span>
                        </div>
                    </div>
                </div>
            </div>

            <div class="content">
                <!-- Repository Overview -->
                <section class="section" id="overview">
                    <div class="section-header">
                        <div class="section-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <rect x="3" y="3" width="7" height="7" rx="1"/>
                                <rect x="14" y="3" width="7" height="7" rx="1"/>
                                <rect x="14" y="14" width="7" height="7" rx="1"/>
                                <rect x="3" y="14" width="7" height="7" rx="1"/>
                            </svg>
                        </div>
                        <h2 class="section-title">Repository Overview</h2>
                    </div>

                    <div class="stats-grid">
                        <div class="stat-card">
                            <div class="stat-label">Total Files</div>
                            <div class="stat-value">{analysis.repo_stats.total_files:,}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Total Lines of Code</div>
                            <div class="stat-value accent">{analysis.repo_stats.total_lines:,}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Python Files</div>
                            <div class="stat-value">{analysis.repo_stats.python_files:,}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Python Modules</div>
                            <div class="stat-value purple">{len(analysis.repo_stats.modules)}</div>
                        </div>
                    </div>

                    {self._generate_modules_section(analysis)}
                </section>

                <!-- Activity Summary -->
                <section class="section" id="activity">
                    <div class="section-header">
                        <div class="section-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <polyline points="22,12 18,12 15,21 9,3 6,12 2,12"/>
                            </svg>
                        </div>
                        <h2 class="section-title">Activity Summary</h2>
                    </div>

                    <div class="stats-grid">
                        <div class="stat-card">
                            <div class="stat-label">Total Commits</div>
                            <div class="stat-value accent">{analysis.total_commits}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Lines Changed</div>
                            <div class="stat-value">{analysis.total_changes:,}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Lines Added</div>
                            <div class="stat-value success">+{analysis.total_insertions:,}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Lines Deleted</div>
                            <div class="stat-value" style="color: var(--accent-danger);">-{analysis.total_deletions:,}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Contributors</div>
                            <div class="stat-value purple">{len(analysis.contributors)}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Features</div>
                            <div class="stat-value">{num_features}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Bug Fixes</div>
                            <div class="stat-value">{num_bugfixes}</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-label">Other Changes</div>
                            <div class="stat-value">{num_other}</div>
                        </div>
                    </div>

                    <div class="summary-card">
                        <div class="summary-title">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                            </svg>
                            AI Analysis Summary
                        </div>
                        <div class="summary-text-formatted">{self._format_summary_html(feature_analysis.summary)}</div>
                    </div>
                </section>

                <!-- Contributors -->
                <section class="section" id="contributors">
                    <div class="section-header">
                        <div class="section-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
                                <circle cx="9" cy="7" r="4"/>
                                <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
                                <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
                            </svg>
                        </div>
                        <h2 class="section-title">Contributors</h2>
                    </div>

                    {contributors_html}
                </section>

                <!-- Features -->
                <section class="section" id="features">
                    <div class="section-header">
                        <div class="section-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <polygon points="12,2 15.09,8.26 22,9.27 17,14.14 18.18,21.02 12,17.77 5.82,21.02 7,14.14 2,9.27 8.91,8.26"/>
                            </svg>
                        </div>
                        <h2 class="section-title">Features & Work Items</h2>
                    </div>

                    {features_html}
                </section>

                <!-- Effort Estimation -->
                <section class="section" id="effort">
                    <div class="section-header">
                        <div class="section-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <circle cx="12" cy="12" r="10"/>
                                <polyline points="12,6 12,12 16,14"/>
                            </svg>
                        </div>
                        <h2 class="section-title">Effort Estimation</h2>
                    </div>

                    <div class="effort-grid">
                        <div class="effort-card highlight">
                            <div class="effort-value">{hours:.1f}h</div>
                            <div class="effort-label">Estimated Total Hours</div>
                        </div>
                        <div class="effort-card">
                            <div class="effort-value" style="color: var(--accent-secondary);">{days:.1f}</div>
                            <div class="effort-label">Work Days (8h/day)</div>
                        </div>
                        <div class="effort-card">
                            <div class="effort-value" style="color: var(--accent-tertiary);">{avg_per_contributor:.1f}h</div>
                            <div class="effort-label">Average per Contributor</div>
                        </div>
                        <div class="effort-card">
                            <div class="effort-value" style="color: var(--accent-warning);">{hours / analysis.total_commits if analysis.total_commits else 0:.1f}h</div>
                            <div class="effort-label">Average per Commit</div>
                        </div>
                    </div>

                    <div class="effort-note">
                        <strong>Note:</strong> These estimates are based on AI analysis of commit messages and change volumes.
                        Actual effort may vary based on code complexity, testing requirements, code review time, and team dynamics.
                    </div>
                </section>

                <!-- Commit Log -->
                <section class="section" id="commits">
                    <div class="section-header">
                        <div class="section-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <circle cx="12" cy="12" r="4"/>
                                <line x1="1.05" y1="12" x2="7" y2="12"/>
                                <line x1="17.01" y1="12" x2="22.96" y2="12"/>
                            </svg>
                        </div>
                        <h2 class="section-title">Commit Log</h2>
                    </div>

                    {commits_html}
                </section>
            </div>
        </main>
    </div>

    <script>
        // Smooth scroll navigation
        document.querySelectorAll('.nav-item').forEach(item => {{
            item.addEventListener('click', function(e) {{
                document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
                this.classList.add('active');

                // Close mobile sidebar
                if (window.innerWidth < 1025) {{
                    toggleSidebar();
                }}
            }});
        }});

        // Update active nav on scroll
        const sections = document.querySelectorAll('.section');
        const navItems = document.querySelectorAll('.nav-item');

        window.addEventListener('scroll', () => {{
            let current = '';
            sections.forEach(section => {{
                const sectionTop = section.offsetTop;
                const sectionHeight = section.clientHeight;
                if (scrollY >= sectionTop - 200) {{
                    current = section.getAttribute('id');
                }}
            }});

            navItems.forEach(item => {{
                item.classList.remove('active');
                if (item.getAttribute('href') === '#' + current) {{
                    item.classList.add('active');
                }}
            }});
        }});

        // Mobile sidebar toggle
        function toggleSidebar() {{
            document.getElementById('sidebar').classList.toggle('open');
            document.getElementById('overlay').classList.toggle('active');
        }}

        // Commit log toggle
        function toggleCommitLog(button) {{
            const content = button.nextElementSibling;
            const toggleText = button.querySelector('.toggle-text');
            const isHidden = content.style.display === 'none';

            if (isHidden) {{
                content.style.display = 'block';
                button.classList.add('active');
                toggleText.textContent = toggleText.textContent.replace('Show', 'Hide');
            }} else {{
                content.style.display = 'none';
                button.classList.remove('active');
                toggleText.textContent = toggleText.textContent.replace('Hide', 'Show');
            }}
        }}
    </script>
</body>
</html>'''

    def _format_summary_html(self, summary: str) -> str:
        """Format summary text into readable HTML paragraphs.

        Args:
            summary: Raw summary text from LLM.

        Returns:
            Formatted HTML with paragraphs and highlights.
        """
        import re

        if not summary:
            return "<p>No summary available.</p>"

        # Escape HTML first
        text = html.escape(summary)

        # Split on sentence boundaries followed by topic changes
        # Look for patterns like ". The" or ". In" at natural break points
        # Split into paragraphs at major topic shifts
        paragraphs = []

        # Split on double newlines first (if any)
        parts = re.split(r'\n\n+', text)

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # If the part is very long (>400 chars), try to split it further
            if len(part) > 400:
                # Split at sentence boundaries after certain words that indicate new topics
                sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', part)
                current_para = []
                current_len = 0

                for sentence in sentences:
                    current_para.append(sentence)
                    current_len += len(sentence)

                    # Start new paragraph after ~300-400 chars at sentence boundary
                    if current_len > 300:
                        paragraphs.append(' '.join(current_para))
                        current_para = []
                        current_len = 0

                if current_para:
                    paragraphs.append(' '.join(current_para))
            else:
                paragraphs.append(part)

        # Wrap each paragraph in <p> tags
        formatted_paragraphs = [f"<p>{p}</p>" for p in paragraphs if p.strip()]

        return "\n".join(formatted_paragraphs) if formatted_paragraphs else "<p>No summary available.</p>"

    def _generate_modules_section(self, analysis: AnalysisResult) -> str:
        """Generate modules display section."""
        if not analysis.repo_stats.modules:
            return ""

        modules = analysis.repo_stats.modules[:30]  # Limit to 30
        tags = "".join(f'<span class="module-tag">{html.escape(m)}</span>' for m in modules)

        more = ""
        if len(analysis.repo_stats.modules) > 30:
            more = f'<span class="module-tag">+{len(analysis.repo_stats.modules) - 30} more</span>'

        return f'''<div class="summary-card">
            <div class="summary-title">Python Modules</div>
            <div class="modules-grid">{tags}{more}</div>
        </div>'''

    def _generate_contributors_table(self, analysis: AnalysisResult) -> str:
        """Generate contributors table HTML."""
        if not analysis.contributors:
            return '<p style="color: var(--text-muted);">No contributors found in the analysis period.</p>'

        sorted_contributors = sorted(
            analysis.contributors.values(),
            key=lambda c: c.total_changes,
            reverse=True,
        )

        rows = []
        for c in sorted_contributors:
            initials = "".join(word[0].upper() for word in c.name.split()[:2]) or "?"
            rows.append(f'''<tr>
                <td>
                    <div class="contributor-cell">
                        <div class="contributor-avatar">{html.escape(initials)}</div>
                        <div>
                            <div class="contributor-name">{html.escape(c.name)}</div>
                            <div class="contributor-email">{html.escape(c.email)}</div>
                        </div>
                    </div>
                </td>
                <td class="number-cell">{c.commits}</td>
                <td class="number-cell additions">+{c.insertions:,}</td>
                <td class="number-cell deletions">-{c.deletions:,}</td>
                <td class="number-cell">{c.total_changes:,}</td>
            </tr>''')

        return f'''<div class="table-container">
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Contributor</th>
                            <th style="text-align:right;">Commits</th>
                            <th style="text-align:right;">Additions</th>
                            <th style="text-align:right;">Deletions</th>
                            <th style="text-align:right;">Total Changes</th>
                        </tr>
                    </thead>
                    <tbody>{"".join(rows)}</tbody>
                </table>
            </div>
        </div>'''

    def _generate_features_section(self, feature_analysis: FeatureAnalysis) -> str:
        """Generate features section HTML."""
        if not feature_analysis.features:
            return '<p style="color: var(--text-muted);">No features identified in the analysis period.</p>'

        # Group by type
        by_type: dict[str, list[dict]] = {}
        for f in feature_analysis.features:
            ftype = f.get("type", "other")
            if ftype not in by_type:
                by_type[ftype] = []
            by_type[ftype].append(f)

        type_labels = {
            "feature": ("New Features", "feature"),
            "bugfix": ("Bug Fixes", "bugfix"),
            "refactor": ("Refactoring", "refactor"),
            "docs": ("Documentation", "docs"),
            "test": ("Testing", "test"),
            "chore": ("Maintenance", "chore"),
            "other": ("Other", "chore"),
        }

        sections = []
        for ftype, (label, css_class) in type_labels.items():
            if ftype not in by_type:
                continue

            items = by_type[ftype]
            cards = []
            for item in items:
                commits = item.get("commits", [])[:5]
                commit_tags = "".join(f'<span class="commit-sha">{html.escape(sha)}</span>' for sha in commits)
                if len(item.get("commits", [])) > 5:
                    commit_tags += '<span class="commit-sha">...</span>'

                cards.append(f'''<div class="feature-card">
                    <div class="feature-header">
                        <span class="feature-name">{html.escape(item.get("name", "Unknown"))}</span>
                        <span class="feature-type {css_class}">{ftype}</span>
                    </div>
                    <p class="feature-description">{html.escape(item.get("description", "No description"))}</p>
                    <div class="feature-commits">{commit_tags}</div>
                </div>''')

            sections.append(f'''<div class="feature-group">
                <div class="feature-group-header">
                    <h3 class="feature-group-title">{label}</h3>
                    <span class="feature-count">{len(items)}</span>
                </div>
                {"".join(cards)}
            </div>''')

        return f'<div class="features-grid">{"".join(sections)}</div>'

    def _generate_commits_table(self, analysis: AnalysisResult) -> str:
        """Generate commits table HTML with collapsible section."""
        if not analysis.commits:
            return '<p style="color: var(--text-muted);">No commits found in the analysis period.</p>'

        # Include ALL commits
        commits = analysis.commits

        rows = []
        for c in commits:
            msg = c.message.split("\n")[0][:80]
            if len(c.message.split("\n")[0]) > 80:
                msg += "..."

            rows.append(f'''<tr>
                <td class="commit-sha-cell">{html.escape(c.sha)}</td>
                <td class="commit-date">{c.date.strftime('%Y-%m-%d')}</td>
                <td>{html.escape(c.author)}</td>
                <td class="commit-message">{html.escape(msg)}</td>
                <td class="commit-changes"><span class="additions">+{c.insertions}</span> <span class="deletions">-{c.deletions}</span></td>
            </tr>''')

        return f'''<div class="collapsible-section">
            <button class="collapsible-toggle" onclick="toggleCommitLog(this)">
                <span class="toggle-icon">+</span>
                <span class="toggle-text">Show all {len(commits)} commits</span>
            </button>
            <div class="collapsible-content" style="display: none;">
                <div class="table-container">
                    <div class="table-wrapper">
                        <table>
                            <thead>
                                <tr>
                                    <th>SHA</th>
                                    <th>Date</th>
                                    <th>Author</th>
                                    <th>Message</th>
                                    <th style="text-align:right;">Changes</th>
                                </tr>
                            </thead>
                            <tbody>{"".join(rows)}</tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>'''

    def save(self, report: str, output_path: str | Path) -> Path:
        """Save report to a file."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        return output_path
