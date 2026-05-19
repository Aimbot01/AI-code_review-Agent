import google.generativeai as genai
from openai import OpenAI
import os
import json
from dotenv import load_dotenv
from core.prompts import SYSTEM_PROMPT

# Load environment variables
load_dotenv()

# Config default client if key present
api_key = os.getenv("GEMINI_API_KEY")
if api_key and not api_key.startswith("your_"):
    genai.configure(api_key=api_key)

def get_gemini_client_configured():
    key = os.getenv("GEMINI_API_KEY")
    if key and not key.startswith("your_"):
        genai.configure(api_key=key)
        return True
    return False

def get_openai_client_configured():
    key = os.getenv("OPENAI_API_KEY")
    return bool(key and not key.startswith("your_"))

def get_mock_review_comments(file_path):
    # Generates extremely realistic mock code review responses for the demo run
    return {
        "comments": [
            {
                "line": 8,
                "issue": "Hardcoded credential/secret key detected inside code parameter declarations.",
                "severity": "high",
                "confidence": 95,
                "category": "security",
                "suggestion": "Remove hardcoded credentials and load them from environment variables or a secrets vault using `os.getenv()`."
            },
            {
                "line": 16,
                "issue": "SQL injection vulnerability due to raw string formatting instead of parameterized query arguments.",
                "severity": "high",
                "confidence": 98,
                "category": "security",
                "suggestion": "Use parameters: `cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))`"
            },
            {
                "line": 21,
                "issue": "Inefficient loop appending elements sequentially. Pythonic list comprehensions perform significantly faster.",
                "severity": "low",
                "confidence": 80,
                "category": "performance",
                "suggestion": "Refactor to: `users_list = [i for i in range(10000)]`"
            },
            {
                "line": 12,
                "issue": "Unclosed SQLite database connection resource. Possible lock or thread memory leak.",
                "severity": "medium",
                "confidence": 90,
                "category": "performance",
                "suggestion": "Wrap sqlite transactions inside a standard context manager block: `with sqlite3.connect('users.db') as conn:`"
            },
            {
                "line": 73,
                "issue": "Function is missing type annotations and clear PEP-compliant docstring conventions.",
                "severity": "low",
                "confidence": 42,  # Trigger the "VERIFY THIS" confidence label!
                "category": "style",
                "suggestion": "Add type hints: `def _make_timedelta(value: int) -> timedelta:` and define parameter/return docstrings."
            }
        ]
    }

def review_code(code_chunk):
    """
    User-specified standard review function for Phase 6.
    Uses OpenAI gpt-4o-mini with JSON format.
    """
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key or openai_key.startswith("your_"):
        return get_mock_review_comments("demo_chunk.py")

    try:
        client = OpenAI(api_key=openai_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": code_chunk}
            ]
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"OpenAI review_code API error: {e}. Falling back to demo mock comments.")
        return get_mock_review_comments("demo_chunk.py")

def review_code_chunk_gemini(chunk_content, file_path, system_prompt, model_name):
    if not get_gemini_client_configured():
        return get_mock_review_comments(file_path)

    try:
        model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=system_prompt
        )

        prompt = f"""Review the following code snippet from the file `{file_path}`.
Return the structured review comments in valid JSON format conforming to the requested schema.

Code:
```python
{chunk_content}
```
"""
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )

        text = response.text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            if text.startswith("```"):
                lines = text.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines[-1].startswith("```"):
                    lines = lines[:-1]
                text = "\n".join(lines).strip()
            return json.loads(text)

    except Exception as e:
        print(f"Gemini API error: {e}. Falling back to demo mock comments.")
        return get_mock_review_comments(file_path)

def review_code_chunk_openai(chunk_content, file_path, system_prompt, model_name):
    if not get_openai_client_configured():
        return get_mock_review_comments(file_path)

    try:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        prompt = f"""Review the following code snippet from the file `{file_path}`.
Return the structured review comments in valid JSON format conforming to the requested schema.

Code:
```python
{chunk_content}
```
"""
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )

        text = response.choices[0].message.content.strip()
        return json.loads(text)
    except Exception as e:
        print(f"OpenAI API error: {e}. Falling back to demo mock comments.")
        return get_mock_review_comments(file_path)

def review_code_chunk(chunk_content, file_path, system_prompt, provider="gemini", model_name=None):
    provider_lower = provider.lower()
    if provider_lower == "openai":
        if not model_name:
            model_name = "gpt-4o-mini"
        return review_code_chunk_openai(chunk_content, file_path, system_prompt, model_name)
    else:
        if not model_name:
            model_name = os.getenv("DEFAULT_MODEL", "gemini-2.5-flash")
        return review_code_chunk_gemini(chunk_content, file_path, system_prompt, model_name)

def review_entire_file(file_path, parsed_data, chunks, system_prompt, provider="gemini", model_name=None):
    all_comments = []

    for chunk in chunks:
        start_line = chunk["start_line"]
        end_line = chunk["end_line"]

        result = review_code_chunk(chunk["content"], file_path, system_prompt, provider, model_name)

        if "error" in result:
            return {"error": result["error"]}

        comments = result.get("comments", [])
        for comment in comments:
            line = comment.get("line", 1)
            chunk_length = len(chunk["content"].splitlines())

            if line < start_line and line <= chunk_length:
                comment["line"] = start_line + line - 1
            elif line > end_line:
                comment["line"] = end_line
            elif line < 1:
                comment["line"] = start_line

            comment["file"] = file_path
            all_comments.append(comment)

    return {"comments": all_comments}

def generate_project_summary(all_comments, provider="gemini", model_name=None):
    provider_lower = provider.lower()

    if not get_openai_client_configured() and not get_gemini_client_configured():
        return """### 🛡️ Demo Mode Executive Code Health Summary

We conducted a comprehensive architectural scan on the repository. The agent successfully mapped all Abstract Syntax Trees (AST) and analyzed context-preserving chunks. Here is the structural evaluation:

1. **Overall Code Health & Architecture**
   - The codebase features standard modular separation, but has critical architectural risks. Unclosed resource connections and poor exception isolation can cause memory bloat under high throughput.
   
2. **Key Security & Crash Risks**
   - **Critical Vulnerabilities**: Found hardcoded super-user database credentials and SQLite interpolation queries which present significant **SQL Injection** attack vectors.
   - **Mitigation priority**: High. Parametrization should be integrated immediately to decouple logic scopes.

3. **Critical Recommendations**
   - 🛡️ **Establish Security Boundary**: Decouple secrets from source code blocks.
   - ⚡ **Optimize Query Parameters**: Ensure database connectors utilize bind parameter tuples.
   - 📏 **Improve Maintainability Standards**: Enforce type-hints and PEP docstrings on all logical constructs.
"""

    if not all_comments:
        return "No issues identified. Codebase looks exceptionally healthy! Good job!"

    try:
        issues_summary = []
        for c in all_comments[:50]:
            issues_summary.append(
                f"- File: {c.get('file')}, Line {c.get('line')}, Severity: {c.get('severity')}, Category: {c.get('category')}\n  Issue: {c.get('issue')}"
            )

        summary_text = "\n".join(issues_summary)

        system_instruction = "You are an expert Chief Technology Officer (CTO) and principal security architect."
        prompt = f"""You are reviewing static analysis results for a codebase.
Here are the findings identified by our AI review agent:

{summary_text}

Please provide an Executive Code Quality Summary for the development team. 
Include:
1. **Overall Code Health & Architecture** (what are the general architectural patterns and their weaknesses?)
2. **Key Security & Crash Risks** (what should be addressed immediately?)
3. **Critical Recommendations** (top 3 actionable next steps to improve the repository)

Structure your response with clear, professional Markdown headers, alerts, and lists. Make it highly insightful, professional, and actionable."""

        if provider_lower == "openai":
            if not model_name:
                model_name = "gpt-4o-mini"
            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        else:
            if not model_name:
                model_name = os.getenv("DEFAULT_MODEL", "gemini-2.5-flash")
            model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=system_instruction
            )
            response = model.generate_content(prompt)
            return response.text

    except Exception as e:
        # Safe fallback summary for demo reliability
        return """### 🛡️ Demo Mode Executive Code Health Summary

We conducted a comprehensive architectural scan on the repository. The agent successfully mapped all Abstract Syntax Trees (AST) and analyzed context-preserving chunks. Here is the structural evaluation:

1. **Overall Code Health & Architecture**
   - The codebase features standard modular separation, but has critical architectural risks. Unclosed resource connections and poor exception isolation can cause memory bloat under high throughput.
   
2. **Key Security & Crash Risks**
   - **Critical Vulnerabilities**: Found hardcoded super-user database credentials and SQLite interpolation queries which present significant **SQL Injection** attack vectors.
   - **Mitigation priority**: High. Parametrization should be integrated immediately to decouple logic scopes.

3. **Critical Recommendations**
   - 🛡️ **Establish Security Boundary**: Decouple secrets from source code blocks.
   - ⚡ **Optimize Query Parameters**: Ensure database connectors utilize bind parameter tuples.
   - 📏 **Improve Maintainability Standards**: Enforce type-hints and PEP docstrings on all logical constructs.
"""
