def chunk_code(code, parsed_data=None, chunk_size=200):
    lines = code.splitlines()
    if not lines:
        return []

    if not parsed_data or (not parsed_data.get("functions") and not parsed_data.get("classes")):
        # Simple line-based chunking fallback
        chunks = []
        for i in range(0, len(lines), chunk_size):
            chunk = "\n".join(lines[i:i+chunk_size])
            chunks.append({
                "start_line": i + 1,
                "end_line": min(i + chunk_size, len(lines)),
                "content": chunk
            })
        return chunks

    # Semantic chunking using AST information
    items = []
    for fn in parsed_data.get("functions", []):
        if fn.get("line") and fn.get("end_line"):
            items.append((fn["line"], fn["end_line"], f"function {fn['name']}"))
    for cls in parsed_data.get("classes", []):
        if cls.get("line") and cls.get("end_line"):
            items.append((cls["line"], cls["end_line"], f"class {cls['name']}"))
            
    items.sort(key=lambda x: x[0])
    
    # Filter out nested items (e.g. methods inside a class) to keep only top-level blocks
    filtered_items = []
    for start, end, label in items:
        is_nested = False
        for f_start, f_end, f_label in filtered_items:
            if "class" in f_label and start >= f_start and end <= f_end:
                is_nested = True
                break
        if not is_nested:
            filtered_items.append((start, end, label))
            
    chunks = []
    current_lines = []
    chunk_start = 1
    
    i = 0
    while i < len(lines):
        line_num = i + 1
        
        # Check if this line starts a top-level semantic block
        block = None
        for start, end, label in filtered_items:
            if start == line_num:
                block = (start, end, label)
                break
                
        if block:
            start, end, label = block
            block_length = end - start + 1
            
            # If current chunk has code, and adding the block exceeds chunk_size, flush it first
            if current_lines and (len(current_lines) + block_length > chunk_size):
                chunks.append({
                    "start_line": chunk_start,
                    "end_line": i,
                    "content": "\n".join(current_lines)
                })
                current_lines = []
                chunk_start = start
                
            # If the block itself is larger than chunk_size, we might need to add it directly 
            # or split it if it's monstrously huge. We will add it as its own chunk first.
            block_lines = lines[start-1:end]
            if block_length > chunk_size:
                if current_lines:
                    chunks.append({
                        "start_line": chunk_start,
                        "end_line": start - 1,
                        "content": "\n".join(current_lines)
                    })
                    current_lines = []
                
                # Add this large block as its own chunk
                chunks.append({
                    "start_line": start,
                    "end_line": end,
                    "content": "\n".join(block_lines)
                })
                chunk_start = end + 1
            else:
                current_lines.extend(block_lines)
            
            i = end  # Skip past this semantic block
        else:
            current_lines.append(lines[i])
            if len(current_lines) >= chunk_size:
                chunks.append({
                    "start_line": chunk_start,
                    "end_line": i + 1,
                    "content": "\n".join(current_lines)
                })
                current_lines = []
                chunk_start = i + 2
            i += 1
            
    # Flush remaining lines
    if current_lines:
        chunks.append({
            "start_line": chunk_start,
            "end_line": len(lines),
            "content": "\n".join(current_lines)
        })
        
    return chunks
