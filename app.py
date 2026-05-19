import streamlit as st
import os
import shutil
import plotly.express as px
import pandas as pd
from dotenv import load_dotenv

# Import our custom modules
from core.clone_repo import clone_repository
from core.utils import get_python_files
from core.parser import parse_python_file
from core.chunker import chunk_code
from core.prompts import get_prompt_for_mode
from core.reviewer import review_entire_file, generate_project_summary

# Load .env variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="AI Code Review Agent",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium dark theme styling
st.markdown("""
<style>
    /* Dark glassmorphic styling */
    .stApp {
        background-color: #0d1117;
        color: #c9d1d9;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }
    
    /* Header customization */
    .main-title {
        background: linear-gradient(135deg, #58a6ff, #bc8cff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.8rem;
        font-weight: 800;
        margin-bottom: 0.2rem;
        text-align: left;
    }
    .sub-title {
        color: #8b949e;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    /* Custom container designs */
    .metric-card {
        background: rgba(22, 27, 34, 0.8);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        text-align: center;
        transition: transform 0.2s, border-color 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: #58a6ff;
    }
    .metric-val {
        font-size: 2.2rem;
        font-weight: 700;
        color: #58a6ff;
    }
    .metric-lbl {
        color: #8b949e;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.1rem;
        margin-top: 0.5rem;
    }
    
    /* Custom status indicators */
    .severity-high {
        color: #ff7b72;
        font-weight: bold;
        background-color: rgba(248, 81, 73, 0.15);
        padding: 2px 6px;
        border-radius: 4px;
        border: 1px solid rgba(248, 81, 73, 0.4);
    }
    .severity-medium {
        color: #d29922;
        font-weight: bold;
        background-color: rgba(210, 153, 34, 0.15);
        padding: 2px 6px;
        border-radius: 4px;
        border: 1px solid rgba(210, 153, 34, 0.4);
    }
    .severity-low {
        color: #58a6ff;
        font-weight: bold;
        background-color: rgba(88, 166, 255, 0.15);
        padding: 2px 6px;
        border-radius: 4px;
        border: 1px solid rgba(88, 166, 255, 0.4);
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session State
if "scanned" not in st.session_state:
    st.session_state.scanned = False
if "scan_results" not in st.session_state:
    st.session_state.scan_results = {}
if "summary" not in st.session_state:
    st.session_state.summary = ""

# Sidebar settings
with st.sidebar:
    st.image("https://img.icons8.com/nolan/96/shield.png", width=70)
    st.markdown("### Agent Configuration")
    
    # LLM Provider selection
    llm_provider = st.selectbox(
        "LLM Provider",
        ["Google Gemini", "OpenAI"],
        index=1  # Default to OpenAI since the user requested it!
    )
    
    # Dynamic Key Configurations
    if llm_provider == "Google Gemini":
        api_key_input = st.text_input(
            "Gemini API Key",
            value=os.getenv("GEMINI_API_KEY", ""),
            type="password",
            help="Input your Google Gemini API Key. Will override .env key if provided."
        )
        if api_key_input:
            os.environ["GEMINI_API_KEY"] = api_key_input
            
        model_options = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-1.5-pro", "gemini-1.5-flash"]
    else:
        api_key_input = st.text_input(
            "OpenAI API Key",
            value=os.getenv("OPENAI_API_KEY", ""),
            type="password",
            help="Input your OpenAI API Key. Will override .env key if provided."
        )
        if api_key_input:
            os.environ["OPENAI_API_KEY"] = api_key_input
            
        model_options = ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "o1-mini", "o3-mini"]
        
    model_choice = st.selectbox(
        "AI Model",
        model_options,
        index=0
    )
    
    st.divider()
    
    # Repository Mode Selection
    scan_source = st.radio(
        "Scan Target Source",
        ["Remote GitHub URL", "Local Workspace Folder"],
        index=1
    )
    
    repo_url = ""
    local_path = ""
    
    if scan_source == "Remote GitHub URL":
        repo_url = st.text_input(
            "GitHub Repository URL",
            value="https://github.com/pallets/flask",
            placeholder="https://github.com/username/repo"
        )
    else:
        local_path = st.text_input(
            "Local Folder Path",
            value=os.getcwd(),
            help="Select the exact directory to scan."
        )
        
    st.divider()
    
    scan_mode = st.selectbox(
        "Review Specialization Focus",
        ["Comprehensive Review", "Security Audit", "Performance Optimization", "Style & Cleanliness"],
        index=0
    )
    
    # AST and Chunk Tuning
    chunk_size = st.slider("Max Chunker Line Size", 50, 400, 200, step=50)
    max_files = st.slider("Max Files to Scan (safety limit)", 1, 100, 20, step=5)
    
    st.divider()
    
    # Start scanning trigger
    start_scan = st.button("🚀 Analyze Codebase", use_container_width=True)

# Main container header
st.markdown('<div class="main-title">AI Code Review Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Expert automated static analysis, security auditing, and architectural reviews utilizing OpenAI and Gemini.</div>', unsafe_allow_html=True)

# Scan Execution Logic
if start_scan:
    # Validate keys
    key_valid = True
    if llm_provider == "Google Gemini":
        if not os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY") == "your_gemini_api_key_here":
            st.error("🔑 Error: Gemini API Key is missing. Please add it to the sidebar or configure your `.env` file.")
            key_valid = False
    else:
        if not os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_API_KEY") == "your_openai_api_key_here":
            st.error("🔑 Error: OpenAI API Key is missing. Please add it to the sidebar or configure your `.env` file.")
            key_valid = False

    if key_valid:
        with st.spinner("⏳ Preparing scan targets and setting up environment..."):
            # Target path resolution
            target_dir = ""
            if scan_source == "Remote GitHub URL":
                if not repo_url:
                    st.error("Please enter a valid remote GitHub URL.")
                else:
                    try:
                        st.info(f"Cloning {repo_url}...")
                        target_dir = clone_repository(repo_url)
                    except Exception as e:
                        st.error(f"Failed to clone repository: {e}")
            else:
                if not os.path.exists(local_path):
                    st.error(f"Local path does not exist: {local_path}")
                else:
                    target_dir = local_path
            
            if target_dir:
                st.info(f"Scanning target path: `{target_dir}`...")
                python_files = get_python_files(target_dir)
                
                if not python_files:
                    st.warning("⚠️ No Python files (.py) found in the selected target.")
                else:
                    scanned_files = python_files[:max_files]
                    total_scanned = len(scanned_files)
                    
                    st.info(f"Analyzing {total_scanned} python files (ignoring excluded dirs) using {llm_provider}...")
                    
                    progress_bar = st.progress(0)
                    all_issues = []
                    parsed_structures = {}
                    
                    mode_map = {
                        "Comprehensive Review": "comprehensive",
                        "Security Audit": "security",
                        "Performance Optimization": "performance",
                        "Style & Cleanliness": "style"
                    }
                    internal_mode = mode_map[scan_mode]
                    system_prompt = get_prompt_for_mode(internal_mode)
                    
                    # File-by-file AST parsing + chunking + review loop
                    for index, file_path in enumerate(scanned_files):
                        rel_path = os.path.relpath(file_path, target_dir)
                        st.write(f"🔍 Analyzing: `{rel_path}`")
                        
                        # Phase 3: Parse
                        parsed_data = parse_python_file(file_path)
                        if parsed_data:
                            parsed_structures[rel_path] = parsed_data
                            
                            # Phase 4: Chunk
                            chunks = chunk_code(parsed_data["code"], parsed_data, chunk_size=chunk_size)
                            
                            # Phase 5 & 6: LLM Review
                            review_result = review_entire_file(
                                file_path=rel_path,
                                parsed_data=parsed_data,
                                chunks=chunks,
                                system_prompt=system_prompt,
                                provider=llm_provider,
                                model_name=model_choice
                            )
                            
                            if "comments" in review_result:
                                for comment in review_result["comments"]:
                                    comment["rel_file"] = rel_path
                                    all_issues.append(comment)
                            elif "error" in review_result:
                                st.warning(f"Skipped review for {rel_path} due to error: {review_result['error']}")
                        else:
                            st.warning(f"Failed to parse AST for {rel_path} (Possible syntax errors).")
                            
                        progress_bar.progress((index + 1) / total_scanned)
                        
                    # Executive overarching summary
                    st.write("📊 Generating executive overview summary...")
                    summary = generate_project_summary(all_issues, provider=llm_provider, model_name=model_choice)
                    
                    # Save results to session state
                    st.session_state.scanned = True
                    st.session_state.scan_results = {
                        "issues": all_issues,
                        "parsed_structures": parsed_structures,
                        "total_files_found": len(python_files),
                        "total_files_scanned": total_scanned,
                        "source": target_dir,
                        "provider": llm_provider,
                        "model": model_choice
                    }
                    st.session_state.summary = summary
                    
                    st.success("✅ Codebase scan successfully completed!")
                    st.rerun()

# Render Results Dashboard
if st.session_state.scanned:
    results = st.session_state.scan_results
    issues = results["issues"]
    parsed_structures = results["parsed_structures"]
    scan_provider = results.get("provider", "Google Gemini")
    scan_model = results.get("model", "Default Model")
    
    # Calculate health & quality metrics
    total_issues = len(issues)
    high_severity_count = sum(1 for i in issues if i.get("severity", "low").lower() == "high")
    medium_severity_count = sum(1 for i in issues if i.get("severity", "low").lower() == "medium")
    low_severity_count = sum(1 for i in issues if i.get("severity", "low").lower() == "low")
    
    quality_score = 100 - (high_severity_count * 12 + medium_severity_count * 4 + low_severity_count * 1)
    quality_score = max(0, min(100, quality_score))
    
    if quality_score >= 85:
        score_color = "#2ea44f"
        score_desc = "Excellent"
    elif quality_score >= 65:
        score_color = "#d29922"
        score_desc = "Fair"
    else:
        score_color = "#f85149"
        score_desc = "Critical Action Required"

    # Layout Tabs
    tab_overview, tab_issues, tab_inspector, tab_export = st.tabs([
        "📊 Codebase Overview", 
        "🛡️ Identified Issues", 
        "🔍 Code Inspector", 
        "📥 Export Report"
    ])
    
    # Tab 1: Overview Dashboard
    with tab_overview:
        st.markdown(f"#### Target: `{results['source']}` | Provider: **{scan_provider}** (`{scan_model}`)")
        
        # Row 1: Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-val" style="color: {score_color}">{quality_score}%</div>
                <div class="metric-lbl">Code Health Rating ({score_desc})</div>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-val">{results["total_files_scanned"]} / {results["total_files_found"]}</div>
                <div class="metric-lbl">Scanned Files</div>
            </div>
            """, unsafe_allow_html=True)
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-val" style="color: #ff7b72;">{high_severity_count}</div>
                <div class="metric-lbl">High Severity Risks</div>
            </div>
            """, unsafe_allow_html=True)
        with col4:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-val">{total_issues}</div>
                <div class="metric-lbl">Total Recommendations</div>
            </div>
            """, unsafe_allow_html=True)
            
        st.divider()
        
        # Row 2: Charts and Layouts
        col_summary, col_charts = st.columns([3, 2])
        
        with col_summary:
            st.markdown("### 📄 Executive Summary")
            st.markdown(st.session_state.summary)
            
        with col_charts:
            st.markdown("### 📈 Codebase Analytics")
            if issues:
                df = pd.DataFrame(issues)
                
                # Severity pie chart
                fig_severity = px.pie(
                    df, 
                    names="severity", 
                    title="Issues by Severity",
                    color="severity",
                    color_discrete_map={"high": "#ff7b72", "medium": "#d29922", "low": "#58a6ff"},
                    hole=0.4
                )
                fig_severity.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#c9d1d9",
                    legend_title_font_color="#c9d1d9"
                )
                st.plotly_chart(fig_severity, use_container_width=True)
                
                # Category bar chart
                fig_cat = px.bar(
                    df,
                    x="category",
                    color="severity",
                    title="Recommendations by Category",
                    color_discrete_map={"high": "#ff7b72", "medium": "#d29922", "low": "#58a6ff"},
                    barmode="stack"
                )
                fig_cat.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#c9d1d9",
                    xaxis=dict(title="Category"),
                    yaxis=dict(title="Count")
                )
                st.plotly_chart(fig_cat, use_container_width=True)
            else:
                st.info("No charts available because no code recommendations were generated.")

    # Tab 2: Issues List
    with tab_issues:
        st.markdown("### Detailed Finding Reports")
        
        if not issues:
            st.success("🎉 Outstanding work! The codebase scan did not discover any notable bugs, style errors, or security risks.")
        else:
            # Filters
            col_f1, col_f2, col_f3 = st.columns(3)
            with col_f1:
                severity_filter = st.multiselect(
                    "Filter by Severity",
                    options=["high", "medium", "low"],
                    default=["high", "medium", "low"]
                )
            with col_f2:
                categories = list(set(i.get("category", "other") for i in issues))
                category_filter = st.multiselect(
                    "Filter by Category",
                    options=categories,
                    default=categories
                )
            with col_f3:
                search_query = st.text_input("🔍 Search issues", "")
                
            # Filter issues
            filtered_issues = [
                i for i in issues 
                if i.get("severity", "low").lower() in severity_filter
                and i.get("category", "other").lower() in category_filter
                and (search_query.lower() in i.get("issue", "").lower() or search_query.lower() in i.get("file", "").lower())
            ]
            
            st.markdown(f"Showing **{len(filtered_issues)}** of **{len(issues)}** issues:")
            
            for idx, issue in enumerate(filtered_issues):
                sev = issue.get("severity", "low").lower()
                badge_class = f"severity-{sev}"
                
                expander_title = f"{issue.get('rel_file')} (Line {issue.get('line')}) | {issue.get('category').upper()}"
                
                with st.expander(expander_title):
                    st.markdown(f"""
                    **File**: `{issue.get('rel_file')}`  
                    **Line**: `{issue.get('line')}`  
                    **Severity**: <span class="{badge_class}">{sev.upper()}</span> | **Confidence**: `{issue.get('confidence')}/10`  
                    **Category**: `{issue.get('category')}`  
                    """, unsafe_allow_html=True)
                    
                    st.markdown("#### 🚨 Finding")
                    st.write(issue.get("issue"))
                    
                    st.markdown("#### 💡 Suggested Fix")
                    suggestion = issue.get("suggestion", "")
                    if "```" in suggestion:
                        st.markdown(suggestion)
                    else:
                        st.code(suggestion, language="python")

    # Tab 3: Code Inspector
    with tab_inspector:
        st.markdown("### Interactive File Code Reviewer")
        
        if not parsed_structures:
            st.info("No successfully parsed files to inspect.")
        else:
            file_options = list(parsed_structures.keys())
            selected_file = st.selectbox("Select File to Inspect", file_options)
            
            if selected_file:
                file_data = parsed_structures[selected_file]
                raw_code = file_data["code"]
                code_lines = raw_code.splitlines()
                
                file_issues = [i for i in issues if i.get("rel_file") == selected_file]
                
                issues_by_line = {}
                for issue in file_issues:
                    line_no = int(issue.get("line", 1))
                    if line_no not in issues_by_line:
                        issues_by_line[line_no] = []
                    issues_by_line[line_no].append(issue)
                
                col_code, col_annotations = st.columns([5, 3])
                
                with col_code:
                    st.markdown(f"#### 📄 Source: `{selected_file}`")
                    st.code(raw_code, language="python", line_numbers=True)
                    
                with col_annotations:
                    st.markdown("#### 📝 Code Annotations")
                    if not file_issues:
                        st.success("✨ Zero issues identified in this file.")
                        
                        st.markdown("##### AST Structural Data")
                        st.markdown(f"**Functions Defined ({len(file_data['functions'])}):**")
                        for fn in file_data["functions"]:
                            st.markdown(f"- `{fn['name']}` (Line {fn['line']})")
                        st.markdown(f"**Classes Defined ({len(file_data['classes'])}):**")
                        for cls in file_data["classes"]:
                            st.markdown(f"- `{cls['name']}` (Line {cls['line']})")
                    else:
                        st.markdown(f"**{len(file_issues)} issues found in this file:**")
                        
                        sorted_lines_with_issues = sorted(list(issues_by_line.keys()))
                        for line_num in sorted_lines_with_issues:
                            line_title = f"Line {line_num}: `{code_lines[line_num-1].strip()[:35]}...`" if line_num <= len(code_lines) else f"Line {line_num}"
                            
                            with st.container(border=True):
                                st.markdown(f"**Line {line_num}**")
                                if line_num <= len(code_lines):
                                    st.code(code_lines[line_num-1], language="python")
                                    
                                for iss in issues_by_line[line_num]:
                                    sev = iss.get('severity', 'low').lower()
                                    badge_html = f'<span class="severity-{sev}">{sev.upper()}</span>'
                                    st.markdown(f"**Finding ({badge_html}):** {iss.get('issue')}", unsafe_allow_html=True)
                                    st.markdown(f"**Fix:**")
                                    st.code(iss.get('suggestion'), language="python")

    # Tab 4: Export Reports
    with tab_export:
        st.markdown("### Export Code Review Report")
        
        md_report = f"""# Code Review Quality Report - AI Code Review Agent
**LLM Provider**: {scan_provider} ({scan_model})
**Overall Health Score**: {quality_score}% ({score_desc})
**Files Scanned**: {results["total_files_scanned"]}
**Total Issues Found**: {total_issues} (High: {high_severity_count}, Medium: {medium_severity_count}, Low: {low_severity_count})

---

## Executive Summary
{st.session_state.summary}

---

## Detailed Findings
"""
        
        for idx, i in enumerate(issues):
            md_report += f"""
### {idx+1}. [{i.get('severity', 'low').upper()}] {i.get('rel_file')} (Line {i.get('line')})
- **Category**: {i.get('category')}
- **Confidence**: {i.get('confidence')}/10
- **Finding**: {i.get('issue')}
- **Suggested Fix**:
```python
{i.get('suggestion')}
```

---
"""
        
        st.markdown("#### Report Preview")
        st.text_area("Markdown Report Preview", md_report, height=300)
        
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            st.download_button(
                label="📥 Download Markdown Report",
                data=md_report,
                file_name="code_review_report.md",
                mime="text/markdown"
            )
        with col_d2:
            html_report = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: sans-serif; background-color: #0d1117; color: #c9d1d9; padding: 20px; }}
                    h1 {{ color: #58a6ff; border-bottom: 1px solid #30363d; padding-bottom: 10px; }}
                    h2 {{ color: #bc8cff; }}
                    h3 {{ color: #ff7b72; }}
                    pre {{ background-color: #161b22; padding: 15px; border-radius: 6px; border: 1px solid #30363d; color: #e6edf3; overflow-x: auto; }}
                    .card {{ background-color: #161b22; border: 1px solid #30363d; padding: 15px; border-radius: 8px; margin-bottom: 20px; }}
                </style>
            </head>
            <body>
                <h1>AI Code Review Quality Report</h1>
                <p><strong>LLM Engine</strong>: {scan_provider} ({scan_model})</p>
                <p><strong>Codebase Quality Score</strong>: {quality_score}%</p>
                <p><strong>Total Issues Found</strong>: {total_issues}</p>
                <div class="card">
                    <h2>Executive Summary</h2>
                    {st.session_state.summary.replace('\n', '<br>')}
                </div>
                <h2>Detailed Recommendations</h2>
            """
            
            for idx, i in enumerate(issues):
                html_report += f"""
                <div class="card">
                    <h3>{idx+1}. [{i.get('severity', 'low').upper()}] {i.get('rel_file')} (Line {i.get('line')})</h3>
                    <p><strong>Category</strong>: {i.get('category')} | <strong>Confidence</strong>: {i.get('confidence')}/10</p>
                    <p><strong>Description</strong>: {i.get('issue')}</p>
                    <p><strong>Fix Recommendation</strong>:</p>
                    <pre><code>{i.get('suggestion')}</code></pre>
                </div>
                """
            html_report += "</body></html>"
            
            st.download_button(
                label="📥 Download HTML Report",
                data=html_report,
                file_name="code_review_report.html",
                mime="text/html"
            )
else:
    st.markdown("### Welcome to the Agent!")
    st.info("👈 Use the left sidebar to configure your repository target (cloned Git repo or local folder) and LLM parameters, then click **Analyze Codebase** to begin!")
    
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        with st.container(border=True):
            st.markdown("#### 🧬 Semantic AST Parsing")
            st.write("Rather than parsing files like plain text, our agent walks the Python AST to understand logic boundaries, functions, and classes to build an intelligent representation.")
    with col_f2:
        with st.container(border=True):
            st.markdown("#### 🧩 Intelligent Chunking")
            st.write("Our context-preserving chunker ensures code classes or massive helper functions are analyzed intact. We avoid cutting methods in half, ensuring maximum LLM reasoning accuracy.")
    with col_f3:
        with st.container(border=True):
            st.markdown("#### 🛡️ Gemini & OpenAI Specialists")
            st.write("Perform targeted reviews using either Google Gemini or OpenAI based on security patterns, performance profiling, clean style conventions, or comprehensive software architecture engineering principles.")
