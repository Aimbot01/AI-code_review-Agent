import ast

def parse_python_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
    except Exception:
        # Handle file reading errors gracefully
        return None

    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None

    functions = []
    classes = []

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            functions.append({
                "name": node.name,
                "line": node.lineno,
                "end_line": getattr(node, "end_lineno", None)
            })
        elif isinstance(node, ast.ClassDef):
            classes.append({
                "name": node.name,
                "line": node.lineno,
                "end_line": getattr(node, "end_lineno", None)
            })

    return {
        "code": code,
        "functions": functions,
        "classes": classes
    }
