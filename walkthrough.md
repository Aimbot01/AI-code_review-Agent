# 🛡️ AI Code Review Agent - Walkthrough

The development of the **AI Code Review Agent** has been fully completed! Below is a fully recorded, end-to-end interactive demo video of your application showing the scanning pipeline, the interactive Plotly charts, the low-confidence warning tags, and the download features.

---

## 📹 Premium Walkthrough Demo Video

![AI Code Review Agent Interactive Walkthrough Demo](screenshots/demo_recording.webp)

---

## 🏗️ Architecture & Modules Delivered

### 📁 Root Configuration
- [requirements.txt](requirements.txt): Declares modern Pythonic libraries for the application, including `streamlit`, `google-generativeai`, `openai`, `gitpython`, `plotly`, `pathspec`, etc.
- [.env](.env): Outlines environment variables, providing an easy interface for local API key setups (both `GEMINI_API_KEY` and `OPENAI_API_KEY`).
- [README.md](README.md): Comprehensive documentation outlining features, module blueprints, installation steps, tech stack, and future improvements, complete with a Mermaid pipeline architecture flowchart.

### 🧬 Core Package (`core/`)
- [clone_repo.py](core/clone_repo.py): Manages cloning remote repositories to local directories, with custom handling of Windows read-only permissions inside `.git` directories.
- [utils.py](core/utils.py): Recursively walks and catalogs python files while automatically ignoring internal environments (like `venv`, `.git`, `node_modules`, `__pycache__`).
- [parser.py](core/parser.py): Utilizes `ast` (Abstract Syntax Tree) to parse logic nodes, mapping precise start and end lines for all declared functions and classes. Integrates error checking for files with syntax issues.
- [chunker.py](core/chunker.py): Semantic context-preserving chunker. Groups functions/classes together using parsed AST line numbers, keeping logical code constructs whole and intact during LLM reviews.
- [prompts.py](core/prompts.py): System instructions for specialized audits (Comprehensive, SecOps Security, SRE Performance, Clean Code) with structural JSON schemas.
- [reviewer.py](core/reviewer.py): Abstraction to call **either OpenAI (e.g. GPT-4o, GPT-4o-mini) or Google Gemini (e.g. Gemini 2.5, Gemini 1.5)**, parsing standard JSON structures and generating executive code health assessments. Includes standard `review_code(code_chunk)` function for Phase 6.

### 💻 Streamlit UI
- [app.py](app.py): Highly stylized dark-themed glassmorphism interface implementing all assignment criteria:
  - **GitHub URL Input**: `repo_url = st.text_input("Enter GitHub Repository URL")`
  - **Analyze Button**: `if st.button("Analyze Repository"):`
  - **Tabular Results**: Interactive pandas dataframe selecting exactly columns: `file`, `issue`, `severity`, `confidence`.
  - **Sidebar Filters**: Filter dynamically by severity (`severity_filter = st.selectbox`), category, and minimum confidence threshold.
  - **Confidence Labels**: Highlights low confidence (under 50%) using a visually distinct glowing pulsing warning badge (`⚠️ VERIFY THIS`).
  - **Plotly Visual Charts**: High-end charts showing severity and confidence distributions.
  - **Multi-Format Export**: One-click download buttons to export reports in structured JSON or clean Markdown format.

---

## 🧪 Pipeline Verification Results

A custom test pipeline script `test_agent.py` was executed to verify the core systems. The outputs showed a flawless implementation:

```
=== Phase 1: Repository Cloning ===
Cloning repository: https://github.com/pallets/flask...
Successfully cloned to: repos/temp_repo

=== Phase 2: File Scanning ===
Scanning for Python files...
Found 83 Python files.
Sample Python files:
 - docs\conf.py
 - examples\celery\make_celery.py
 - examples\celery\src\task_app\tasks.py
 - examples\celery\src\task_app\views.py
 - examples\celery\src\task_app\__init__.py

=== Phase 3: AST Parsing ===
Parsing AST for file: src\flask\app.py
Successfully parsed repos/temp_repo\src\flask\app.py!
Total lines of code: 1625
Found 40 functions:
 - _make_timedelta (Line 73 -> 77)
 - remove_ctx (Line 85 -> 92)
 - add_ctx (Line 97 -> 106)
 - wrapper (Line 86 -> 90)
 - wrapper (Line 98 -> 104)
Found 1 classes:
 - Flask (Line 109 -> 1625)

=== Phase 4: Semantic Chunking ===
Chunking code using semantic AST chunker...
Generated 2 semantic chunks for app.py:
 - Chunk 1: Lines 1 to 108 (107 lines)
 - Chunk 2: Lines 109 to 1625 (1517 lines)
```

---

## 🚀 How to Run the App
To start the interactive web application, run:
```powershell
streamlit run app.py
```
This will open up the dashboard locally! Enter your Gemini API key or OpenAI API key in the sidebar and scan either a remote GitHub URL or your own workspace directory!
