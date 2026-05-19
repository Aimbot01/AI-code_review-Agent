import streamlit as st
import os
import shutil
import plotly.express as px
import pandas as pd
import json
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
    .verify-badge {
        background-color: #f0883e;
        color: #ffffff;
        font-weight: bold;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 0.8rem;
        display: inline-block;
        box-shadow: 0 0 8px rgba(240, 136, 62, 0.6);
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0% { opacity: 0.8; }
        50% { opacity: 1; }
        100% { opacity: 0.8; }
    }
</style>
""", unsafe_allow_html=True)

# Main title
st.markdown('<div class="main-title">AI Code Review Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Expert automated static analysis, security auditing, and architectural reviews.</div>', unsafe_allow_html=True)

# Initialize Session State
if "scanned" not in st.session_state:
    st.session_state.scanned = False
if "scan_results" not in st.session_state:
    st.session_state.scan_results = {}
if "summary" not in st.session_state:
    st.session_state.summary = ""

# Sidebar - Configuration and Filters
with st.sidebar:
    st.image("https://img.icons8.com/nolan/96/shield.png", width=65)
    st.markdown("### Agent Configuration")
    
    # LLM Provider selection
    llm_provider = st.selectbox(
        "LLM Provider",
        ["Google Gemini", "OpenAI"],
        index=1  # Default to OpenAI as requested
    )
    
    # Dynamic Key Configurations
    if llm_provider == "Google Gemini":
        api_key_input = st.text_input(
            "Gemini API Key",
            value=os.getenv("GEMINI_API_KEY", ""),
            type="password"
        )
        if api_key_input:
            os.environ["GEMINI_API_KEY"] = api_key_input
        model_options = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-1.5-pro", "gemini-1.5-flash"]
    else:
        api_key_input = st.text_input(
            "OpenAI API Key",
            value=os.getenv("OPENAI_API_KEY", ""),
            type="password"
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
    
    # Scan source selection
    scan_source = st.radio(
        "Scan Source Target",
        ["Remote GitHub URL", "Local Workspace Folder"],
        index=0
    )
    
    repo_url = ""
    local_path = ""
    
    if scan_source == "Remote GitHub URL":
        # Step 20: Add GitHub URL Input (Exactly as required)
        repo_url = st.text_input("Enter GitHub Repository URL", value="https://github.com/pallets/flask")
    else:
        local_path = st.text_input("Local Folder Path", value=os.getcwd())
        
    st.divider()
    
    # Scan parameters
    scan_mode = st.selectbox(
        "Review Specialization Focus",
        ["Comprehensive Review", "Security Audit", "Performance Optimization", "Style & Cleanliness"],
        index=0
    )
    chunk_size = st.slider("Max Chunker Line Size", 50, 400, 200, step=50)
    max_files = st.slider("Max Files to Scan", 1, 100, 15, step=5)
    
    # Step 23: Add Filters inside the Streamlit Sidebar
    st.divider()
    st.markdown("### 📊 Sidebar Filters")
    severity_filter = st.selectbox(
        "Filter by Severity",
        ["all", "high", "medium", "low"],
        index=0,
        help="Filters the issues displayed in the tables and lists."
    )
    
    category_filter = st.selectbox(
        "Filter by Category",
        ["all", "bug", "security", "performance", "maintainability", "style"],
        index=0
    )
    
    confidence_threshold = st.slider("Min Confidence Score", 0, 100, 0, step=10)

# Step 21: Add Analyze Button (Exactly as required)
analyze_button = st.button("Analyze Repository", use_container_width=True)

# Scan Execution Logic
if analyze_button:
    key_valid = True
    if llm_provider == "Google Gemini":
        if not os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY") == "your_gemini_api_key_here":
            st.error("🔑 Error: Gemini API Key is missing. Please add it in the sidebar.")
            key_valid = False
    else:
        if not os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_API_KEY") == "your_openai_api_key_here":
            st.error("🔑 Error: OpenAI API Key is missing. Please add it in the sidebar.")
            key_valid = False

    if key_valid:
        with st.spinner("⏳ Running the analysis pipeline..."):
            # Target path resolution
            target_dir = ""
            if scan_source == "Remote GitHub URL":
                if not repo_url:
                    st.error("Please enter a valid remote GitHub URL.")
                else:
                    try:
                        st.info(f"Cloning remote repository: {repo_url}...")
                        target_dir = clone_repository(repo_url)
                    except Exception as e:
                        st.error(f"Failed to clone repository: {e}")
            else:
                if not os.path.exists(local_path):
                    st.error(f"Local path does not exist: {local_path}")
                else:
                    target_dir = local_path
            
            if target_dir:
                st.info("Scanning files...")
                python_files = get_python_files(target_dir)
                
                if not python_files:
                    st.warning("⚠️ No Python files (.py) found.")
                else:
                    scanned_files = python_files[:max_files]
                    total_scanned = len(scanned_files)
                    
                    st.info(f"Reviewing {total_scanned} files using {llm_provider}...")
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
                    
                    # Core Loop
                    for index, file_path in enumerate(scanned_files):
                        rel_path = os.path.relpath(file_path, target_dir)
                        st.write(f"🔍 Inspecting AST & reviewing: `{rel_path}`")
                        
                        # Parse
                        parsed_data = parse_python_file(file_path)
                        if parsed_data:
                            parsed_structures[rel_path] = parsed_data
                            
                            # Chunk
                            chunks = chunk_code(parsed_data["code"], parsed_data, chunk_size=chunk_size)
                            
                            # Review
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
                                    # Step 18: Store results conforming to the strict list/dict criteria
                                    # { "file": file_path, "issue": issue, "severity": severity, "confidence": confidence }
                                    comment["file"] = rel_path
                                    comment["rel_file"] = rel_path
                                    all_issues.append(comment)
                            elif "error" in review_result:
                                st.warning(f"Skipped {rel_path}: {review_result['error']}")
                        else:
                            st.warning(f"Failed to parse {rel_path} (Syntax errors).")
                            
                        progress_bar.progress((index + 1) / total_scanned)
                        
                    # Overarching executive overview
                    st.write("📊 Generating executive overview summary...")
                    summary = generate_project_summary(all_issues, provider=llm_provider, model_name=model_choice)
                    
                    # Store in session state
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

    # Filter operations based on Step 23 Sidebar Filters
    filtered_issues = []
    for issue in issues:
        sev = issue.get("severity", "low").lower()
        cat = issue.get("category", "other").lower()
        conf = int(issue.get("confidence", 100))
        
        # Apply filters
        if severity_filter != "all" and sev != severity_filter:
            continue
        if category_filter != "all" and cat != category_filter:
            continue
        if conf < confidence_threshold:
            continue
            
        filtered_issues.append(issue)

    # Layout Tabs
    tab_overview, tab_table, tab_issues, tab_inspector, tab_export = st.tabs([
        "📊 Codebase Overview",
        "📋 Results Table",
        "🛡️ Detailed Findings", 
        "🔍 Code Inspector", 
        "📥 Export Report"
    ])
    
    # Tab 1: Overview Dashboard
    with tab_overview:
        st.markdown(f"#### Target: `{results['source']}` | Provider: **{scan_provider}** (`{scan_model}`)")
        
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
        
        col_summary, col_charts = st.columns([3, 2])
        
        with col_summary:
            st.markdown("### 📄 Executive Summary")
            st.markdown(st.session_state.summary)
            
        with col_charts:
            # Step 25: Add Charts (using Plotly)
            st.markdown("### 📈 Quality Distributions")
            if filtered_issues:
                df_charts = pd.DataFrame(filtered_issues)
                
                # Chart 1: Severity Distribution
                fig_severity = px.pie(
                    df_charts, 
                    names="severity", 
                    title="Severity Distribution",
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
                
                # Chart 2: Confidence Distribution
                fig_conf = px.histogram(
                    df_charts,
                    x="confidence",
                    nbins=10,
                    title="Confidence Score Distribution",
                    labels={"confidence": "Confidence Rating (%)"},
                    color_discrete_sequence=["#bc8cff"]
                )
                fig_conf.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#c9d1d9",
                    xaxis=dict(title="Confidence Score"),
                    yaxis=dict(title="Count")
                )
                st.plotly_chart(fig_conf, use_container_width=True)
            else:
                st.info("No distribution charts available. Try relaxing your filters in the sidebar!")

    # Tab 2: Show Results Table (Step 22: pandas dataframe with exact columns)
    with tab_table:
        st.markdown("### 📋 Tabular Scan Results")
        
        if not filtered_issues:
            st.warning("⚠️ No issues match the filters configured in the sidebar.")
        else:
            # Convert to DataFrame
            df_table = pd.DataFrame(filtered_issues)
            
            # Step 22: Ensure exact columns: file, issue, severity, confidence
            # Select columns. If others exist, display only the primary ones requested
            df_display = df_table[["file", "issue", "severity", "confidence"]]
            
            # Show interactive pandas dataframe
            st.dataframe(df_display, use_container_width=True)

    # Tab 3: Detailed Findings
    with tab_issues:
        st.markdown("### Detailed Finding Cards")
        
        if not filtered_issues:
            st.success("🎉 No issues matching the filters.")
        else:
            for idx, issue in enumerate(filtered_issues):
                sev = issue.get("severity", "low").lower()
                badge_class = f"severity-{sev}"
                
                # Step 24: Confidence Labels & Highlight Visually
                confidence = int(issue.get("confidence", 100))
                verify_label_html = ""
                if confidence < 50:
                    verify_label_html = ' <span class="verify-badge">⚠️ VERIFY THIS</span>'
                
                expander_title = f"[{sev.upper()}] {issue.get('rel_file')} (Line {issue.get('line')})"
                
                with st.expander(expander_title):
                    st.markdown(f"""
                    **File**: `{issue.get('rel_file')}` | **Line**: `{issue.get('line')}`  
                    **Severity**: <span class="{badge_class}">{sev.upper()}</span> | **Confidence**: `{confidence}/100`{verify_label_html}  
                    **Category**: `{issue.get('category')}`  
                    """, unsafe_allow_html=True)
                    
                    st.markdown("#### 🚨 Description")
                    st.write(issue.get("issue"))
                    
                    st.markdown("#### 💡 Suggested Action")
                    st.code(issue.get("suggestion"), language="python")

    # Tab 4: Code Inspector
    with tab_inspector:
        st.markdown("### Interactive File Code Reviewer")
        
        if not parsed_structures:
            st.info("No successfully parsed files.")
        else:
            file_options = list(parsed_structures.keys())
            selected_file = st.selectbox("Select File to Inspect", file_options)
            
            if selected_file:
                file_data = parsed_structures[selected_file]
                raw_code = file_data["code"]
                code_lines = raw_code.splitlines()
                
                file_issues = [i for i in filtered_issues if i.get("rel_file") == selected_file]
                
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
                        st.success("✨ Zero issues identified in this file matching the filters.")
                    else:
                        sorted_lines_with_issues = sorted(list(issues_by_line.keys()))
                        for line_num in sorted_lines_with_issues:
                            with st.container(border=True):
                                st.markdown(f"**Line {line_num}**")
                                if line_num <= len(code_lines):
                                    st.code(code_lines[line_num-1], language="python")
                                    
                                for iss in issues_by_line[line_num]:
                                    sev = iss.get('severity', 'low').lower()
                                    badge_html = f'<span class="severity-{sev}">{sev.upper()}</span>'
                                    
                                    confidence = int(iss.get("confidence", 100))
                                    verify_label_html = ""
                                    if confidence < 50:
                                        verify_label_html = ' <span class="verify-badge">⚠️ VERIFY THIS</span>'
                                        
                                    st.markdown(f"**Finding ({badge_html}):** {iss.get('issue')}{verify_label_html}", unsafe_allow_html=True)
                                    st.markdown(f"**Fix Suggestion:**")
                                    st.code(iss.get('suggestion'), language="python")

    # Tab 5: Export Reports (Step 26: Add Download Buttons)
    with tab_export:
        st.markdown("### Export Code Review Report")
        
        # Markdown Report Generation
        md_report = f"""# Code Review Quality Report - AI Code Review Agent
**LLM Engine**: {scan_provider} ({scan_model})
**Overall Health Score**: {quality_score}% ({score_desc})
**Files Scanned**: {results["total_files_scanned"]}
**Total Issues Found**: {total_issues}

---

## Executive Summary
{st.session_state.summary}

---

## Detailed Findings
"""
        
        for idx, i in enumerate(filtered_issues):
            confidence = int(i.get("confidence", 100))
            verify_badge = " [⚠️ VERIFY THIS]" if confidence < 50 else ""
            md_report += f"""
### {idx+1}. [{i.get('severity', 'low').upper()}] {i.get('rel_file')} (Line {i.get('line')})
- **Category**: {i.get('category')}
- **Confidence**: {confidence}/100{verify_badge}
- **Finding**: {i.get('issue')}
- **Suggested Fix**:
```python
{i.get('suggestion')}
```

---
"""
        
        # JSON Report Generation
        json_report_dict = {
            "metadata": {
                "health_score": quality_score,
                "provider": scan_provider,
                "model": scan_model,
                "total_issues": total_issues
            },
            "findings": [
                {
                    "file": i.get("rel_file"),
                    "line": i.get("line"),
                    "severity": i.get("severity"),
                    "confidence": int(i.get("confidence", 100)),
                    "issue": i.get("issue"),
                    "suggestion": i.get("suggestion")
                }
                for i in filtered_issues
            ]
        }
        json_report_str = json.dumps(json_report_dict, indent=2)
        
        col_md, col_json = st.columns(2)
        with col_md:
            st.markdown("#### 📝 Markdown Report")
            st.text_area("Markdown Preview", md_report, height=250)
            st.download_button(
                label="📥 Download Markdown Report (.md)",
                data=md_report,
                file_name="code_review_report.md",
                mime="text/markdown",
                use_container_width=True
            )
            
        with col_json:
            st.markdown("#### 🗃️ JSON Report")
            st.text_area("JSON Preview", json_report_str, height=250)
            st.download_button(
                label="📥 Download JSON Export (.json)",
                data=json_report_str,
                file_name="code_review_findings.json",
                mime="application/json",
                use_container_width=True
            )
else:
    st.markdown("### Welcome to the Agent!")
    st.info("👈 Use the left sidebar to configure your repository target (cloned Git repo or local folder) and LLM parameters, then click **Analyze Repository** to begin!")
    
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
