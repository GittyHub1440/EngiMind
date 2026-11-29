
def chunk_text(extracted_pages, chunk_size=1000, overlap=150):

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap")

    chunks = []

    for page in extracted_pages:

        content = page["content"]
        page_number = page["page_number"]

        start = 0

        while start < len(content):

            end = min(start + chunk_size, len(content))

            chunk = content[start:end].strip()

            if chunk:
                chunks.append({
                    "content": chunk,
                    "page_number": page_number,
                    "chunk_index": len(chunks)
                })

            if end == len(content):
                break

            start = end - overlap

    return chunks
