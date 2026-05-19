# 🛡️ AI Code Review Agent

An advanced, interactive, and visually stunning AI-powered static analysis tool and code reviewer. Leveraging official OpenAI and Google Gemini API models, the agent performs line-by-line codebase audits, security vulnerability identification, performance profiling, and readability reviews.

---

## 📊 Pipeline Architecture Diagram

```mermaid
graph TD
    A[GitHub Repo] --> B[Clone Repo]
    B --> C[AST Parser]
    C --> D[Chunker]
    D --> E[GPT Reviewer / Gemini]
    E --> F[Confidence Scorer]
    F --> G[Streamlit Dashboard]
```

---

## 📝 Project Overview

The AI Code Review Agent automates code quality assessments, identifying logic bugs, SecOps style security issues, performance bottlenecks, and cleanliness concerns. By integrating standard Abstract Syntax Tree (AST) scanning with smart chunking boundaries, the agent guarantees extremely coherent static analysis reviews without losing context boundaries.

---

## ✨ Features

- **🧬 Semantic AST Parsing**: Uses Python's native `ast` module to catalog all top-level functions and classes with precise line ranges.
- **🧩 Smart semantic Chunker**: Groups lines of code by function and class declarations to keep contexts complete and prevent mid-function slicing during reviews.
- **🛡️ Multi-Provider Support**: Switch seamlessly between **OpenAI (GPT-4o, GPT-4o-mini)** and **Google Gemini (Gemini 2.5, Gemini 1.5)**.
- **🔍 Confidence Labels & Verification Flags**: Identifies issues with low confidence scores and automatically highlights them with a flashing `⚠️ VERIFY THIS` warning badge.
- **📈 Plotly Analytics Dashboard**: Fully interactive charts mapping out quality ratings, severity proportions, and confidence distributions.
- **📥 Dual-Format Export**: One-click downloads for structured JSON exports and comprehensive Markdown (`.md`) reports.

---

## 🛠️ Tech Stack

- **Core**: Python 3.9+
- **Frontend Dashboard**: Streamlit Web Framework
- **Abstract Syntax Parsing**: Python standard `ast` module
- **Git Integration**: GitPython library
- **AI Reasoning**: `openai` and `google-generativeai` official packages
- **Data & Visualizations**: Pandas and Plotly

---

## 🚀 Setup Guide

### 1. Prerequisites
- Python 3.9 or higher
- Git installed on your system PATH

### 2. Installation
Initialize your virtual environment and install requirements:

```powershell
# Create venv
python -m venv venv

# Activate venv (PowerShell Windows)
# (If scripts are blocked, run "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process" first)
.\venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

### 3. Setup Key Configurations
Rename or update your `.env` file at the root:

```env
# Gemini configuration
GEMINI_API_KEY=your_gemini_api_key_here
DEFAULT_MODEL=gemini-2.5-flash

# OpenAI configuration
OPENAI_API_KEY=your_openai_api_key_here
```

### 4. Running the Dashboard
```powershell
streamlit run app.py
```
Open `http://localhost:8501` to view your new interactive interface!

---

## 📸 Screenshots & Running Demo

Below is the fully functional recorded walkthrough of your interactive application running static reviews, displaying Plotly quality distributions, analyzing custom file annotations, and downloading markdown exports:

![Antigravity AI Code Review Agent Running Dashboard Walkthrough](screenshots/demo_recording.webp)

---

## ⚠️ Limitations
- **File Limit Protection**: Enforces a safety cutoff on files scanned to prevent unintended token usage on exceptionally large repositories.
- **Language Scope**: Currently focused on deep static analysis of Python codebase structures.
- **Internet Access**: Requires connection to the internet to query OpenAI or Gemini servers.

---

## 🔮 Future Improvements
- **Multi-Language Parsing**: Expand AST traversal frameworks to catalog JavaScript, TypeScript, and Go files.
- **Automated Refactoring**: Integrate a "Fix File" button that generates a git branch/commit applying the recommended code changes directly back to GitHub.
- **CI/CD Actions Hook**: Integrate as a GitHub Action that reviews Pull Requests dynamically and writes review feedback comments on the commit thread.
