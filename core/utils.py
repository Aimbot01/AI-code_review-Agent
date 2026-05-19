import os

IGNORE_DIRS = {
    "venv",
    "__pycache__",
    ".git",
    "node_modules"
}

def get_python_files(repo_path):
    python_files = []

    for root, dirs, files in os.walk(repo_path):
        # Modify dirs in-place to avoid traversing ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

        for file in files:
            if file.endswith(".py"):
                python_files.append(os.path.join(root, file))

    return python_files
