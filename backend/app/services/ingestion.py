
import hashlib
from pathlib import Path

from flask import current_app
from sqlalchemy import text

from app.database import db
from app.services.extraction import extract_text
from app.services.chunking import chunk_text
from app.services.embeddings import generate_embeddings


def ingest_document(file):

    filename = Path(file.filename).name
    extension = Path(filename).suffix.lower()

    if extension not in {".pdf", ".txt", ".csv"}:
        raise ValueError("Unsupported file format")

    file_bytes = file.read()

    if not file_bytes:
        raise ValueError("Uploaded file is empty")

    file_hash = hashlib.sha256(file_bytes).hexdigest()

    existing = db.session.execute(
        text("""
            SELECT id FROM documents
            WHERE file_hash = :file_hash
        """),
        {"file_hash": file_hash}
    ).scalar_one_or_none()

    if existing:
        raise ValueError("This document has already been uploaded")

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{file_hash}{extension}"
    file_path = upload_dir / stored_filename

    try:
        file_path.write_bytes(file_bytes)

        extracted_pages = extract_text(file_path)

        chunks = chunk_text(extracted_pages)

        if not chunks:
            raise ValueError("No text chunks were generated")

        texts = [chunk["content"] for chunk in chunks]

        embeddings = generate_embeddings(texts)

        document_id = db.session.execute(
            text("""
                INSERT INTO documents (
                    filename,
                    file_hash,
                    storage_path,
                    file_type,
                    status
                )
                VALUES (
                    :filename,
                    :file_hash,
                    :storage_path,
                    :file_type,
                    'processing'
                )
                RETURNING id
            """),
            {
                "filename": filename,
                "file_hash": file_hash,
                "storage_path": str(file_path),
                "file_type": extension[1:]
            }
        ).scalar_one()

        for chunk, embedding in zip(chunks, embeddings):

            vector_string = "[" + ",".join(
                str(value) for value in embedding
            ) + "]"

            db.session.execute(
                text("""
                    INSERT INTO document_chunks (
                        document_id,
                        chunk_index,
                        page_number,
                        content,
                        embedding
                    )
                    VALUES (
                        :document_id,
                        :chunk_index,
                        :page_number,
                        :content,
                        CAST(:embedding AS vector)
                    )
                """),
                {
                    "document_id": document_id,
                    "chunk_index": chunk["chunk_index"],
                    "page_number": chunk["page_number"],
                    "content": chunk["content"],
                    "embedding": vector_string
                }
            )

        db.session.execute(
            text("""
                UPDATE documents
                SET status = 'processed'
                WHERE id = :document_id
            """),
            {"document_id": document_id}
        )

        db.session.commit()

        return {
            "document_id": document_id,
            "filename": filename,
            "total_chunks": len(chunks),
            "status": "processed"
        }

    except Exception:
        db.session.rollback()

        if file_path.exists():
            file_path.unlink()

        raise
