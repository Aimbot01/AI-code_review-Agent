import os
import sys
from core.clone_repo import clone_repository
from core.utils import get_python_files
from core.parser import parse_python_file
from core.chunker import chunk_code
from core.prompts import get_prompt_for_mode

def main():
    print("=== Phase 1: Repository Cloning ===")
    repo_url = "https://github.com/pallets/flask"
    print(f"Cloning repository: {repo_url}...")
    try:
        repo_path = clone_repository(repo_url)
        print(f"Successfully cloned to: {repo_path}")
    except Exception as e:
        print(f"Error cloning repository: {e}")
        sys.exit(1)

    print("\n=== Phase 2: File Scanning ===")
    print("Scanning for Python files...")
    python_files = get_python_files(repo_path)
    print(f"Found {len(python_files)} Python files.")
    
    # Print the first 5 python files
    print("Sample Python files:")
    for f in python_files[:5]:
        print(f" - {os.path.relpath(f, repo_path)}")

    print("\n=== Phase 3: AST Parsing ===")
    target_file = None
    if python_files:
        for f in python_files:
            if "app.py" in f or "cli.py" in f:
                target_file = f
                break
        if not target_file:
            target_file = python_files[0]

        print(f"Parsing AST for file: {os.path.relpath(target_file, repo_path)}")
        parsed_data = parse_python_file(target_file)
        
        if parsed_data:
            print(f"Successfully parsed {target_file}!")
            print(f"Total lines of code: {len(parsed_data['code'].splitlines())}")
            print(f"Found {len(parsed_data['functions'])} functions:")
            for fn in parsed_data['functions'][:5]:
                print(f" - {fn['name']} (Line {fn['line']} -> {fn.get('end_line')})")
            
            print(f"Found {len(parsed_data['classes'])} classes:")
            for cls in parsed_data['classes']:
                print(f" - {cls['name']} (Line {cls['line']} -> {cls.get('end_line')})")

            print("\n=== Phase 4: Semantic Chunking ===")
            print("Chunking code using semantic AST chunker...")
            chunks = chunk_code(parsed_data["code"], parsed_data, chunk_size=150)
            print(f"Generated {len(chunks)} semantic chunks for {os.path.basename(target_file)}:")
            for idx, chunk in enumerate(chunks[:5]):
                lines_in_chunk = len(chunk["content"].splitlines())
                print(f" - Chunk {idx + 1}: Lines {chunk['start_line']} to {chunk['end_line']} ({lines_in_chunk} lines)")
            if len(chunks) > 5:
                print(" ... and more chunks")

        else:
            print(f"Failed to parse {target_file} or it has syntax errors.")
    else:
        print("No Python files found to parse!")

    print("\n=== Phase 5: Prompt Engineering ===")
    prompt = get_prompt_for_mode("security")
    print("Security Mode Prompt preview (first 250 characters):")
    print(prompt[:250] + "...")

if __name__ == "__main__":
    main()
