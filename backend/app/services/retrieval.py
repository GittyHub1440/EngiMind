
from sqlalchemy import text

from app.database import db
from app.services.embeddings import generate_embeddings


def semantic_search(query, top_k=5):

    # 1. Generate the query embedding
    query_embedding = generate_embeddings([query])[0]

    # 2. Convert the embedding to pgvector format
    vector_string = "[" + ",".join(
        str(value) for value in query_embedding
    ) + "]"

    # 3. Search document and incident embeddings
    sql = text("""
        WITH search_results AS (

            SELECT
                'document' AS source_type,
                dc.id AS source_id,
                d.filename AS source_name,
                dc.content,
                dc.page_number,
                1 - (
                    dc.embedding <=> CAST(:embedding AS vector)
                ) AS similarity

            FROM document_chunks dc

            JOIN documents d
                ON dc.document_id = d.id

            WHERE dc.embedding IS NOT NULL
                AND d.status = 'processed'

            UNION ALL

            SELECT
                'incident' AS source_type,
                ie.id AS source_id,
                i.incident_code AS source_name,
                ie.content,
                NULL AS page_number,
                1 - (
                    ie.embedding <=> CAST(:embedding AS vector)
                ) AS similarity

            FROM incident_embeddings ie

            JOIN incidents i
                ON ie.incident_id = i.id

            WHERE ie.embedding IS NOT NULL
        )

        SELECT *
        FROM search_results
        ORDER BY similarity DESC
        LIMIT :top_k
    """)

    # 4. Execute the SQL query
    results = db.session.execute(
        sql,
        {
            "embedding": vector_string,
            "top_k": top_k
        }
    ).mappings().all()

    # 5. Format the results
    return [
        {
            "source_type": row["source_type"],
            "source_id": row["source_id"],
            "source_name": row["source_name"],
            "content": row["content"],
            "page_number": row["page_number"],
            "similarity": round(float(row["similarity"]), 4)
        }
        for row in results
    ]
