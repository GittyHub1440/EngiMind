import json
import os
from datetime import datetime, timezone
from pathlib import Path

# Import EngiMind modules
from app import create_app
from app.services.retrieval import semantic_search
from app.services.rag import generate_answer, MIN_SIMILARITY


# ==========================================
# 1. EVALUATION DATASET
# ==========================================

TEST_CASES = [
    {
        "id": "Q1",
        "question": "Why is Machine X overheating?",
        "relevant_sources": ["machine_x_manual.txt"],
        "expected_insufficient": False,
        "expected_facts": [
            "Inspect the cooling system.",
            "Check ventilation openings for dust.",
            "Inspect the cooling fan."
        ]
    },
    {
        "id": "Q2",
        "question": "How frequently should Machine X be maintained?",
        "relevant_sources": ["machine_x_manual.txt"],
        "expected_insufficient": False,
        "expected_facts": [
            "The cooling system should be inspected every 30 days."
        ]
    },
    {
        "id": "Q3",
        "question": "How should the machine software be maintained?",
        "relevant_sources": ["software_manual.txt"],
        "expected_insufficient": False,
        "expected_facts": [
            "The operating system requires monthly updates.",
            "Back up configuration files before updating."
        ]
    },
    {
        "id": "Q4",
        "question": "How should electrical cables be maintained?",
        "relevant_sources": ["electrical_manual.txt"],
        "expected_insufficient": False,
        "expected_facts": [
            "Inspect electrical cables for physical damage.",
            "Check power supply voltage regularly."
        ]
    },
    {
        "id": "Q5",
        "question": "How do I repair a Boeing aircraft engine?",
        "relevant_sources": [],
        "expected_insufficient": True,
        "expected_facts": []
    }
]


TOP_K = 5


# ==========================================
# 2. HELPER FUNCTIONS
# ==========================================

def safe_divide(numerator, denominator):
    if denominator == 0:
        return 0.0

    return numerator / denominator


def calculate_retrieval_metrics(results, relevant_sources):

    # Use unique source names to avoid counting
    # multiple chunks from the same document twice.
    retrieved_sources = list(dict.fromkeys(
        item["source_name"] for item in results
    ))

    relevant_retrieved = [
        source for source in retrieved_sources
        if source in relevant_sources
    ]

    precision = safe_divide(
        len(relevant_retrieved),
        min(TOP_K, len(retrieved_sources))
    )

    recall = safe_divide(
        len(relevant_retrieved),
        len(relevant_sources)
    )

    return {
        "retrieved_sources": retrieved_sources,
        "relevant_retrieved": relevant_retrieved,
        "precision_at_k": round(precision, 4),
        "recall_at_k": (
            round(recall, 4)
            if relevant_sources else None
        )
    }


# ==========================================
# 3. EVALUATION ENGINE
# ==========================================

def evaluate_case(test_case):

    question = test_case["question"]
    relevant_sources = test_case["relevant_sources"]

    print("\n" + "=" * 65)
    print(f"Running {test_case['id']}: {question}")
    print("=" * 65)

    # A. Test retrieval independently
    raw_results = semantic_search(
        query=question,
        top_k=TOP_K
    )

    retrieval_metrics = calculate_retrieval_metrics(
        raw_results,
        relevant_sources
    )

    # B. Check retrieval threshold
    accepted_results = [
        item for item in raw_results
        if item["similarity"] >= MIN_SIMILARITY
    ]

    retrieval_abstained = len(accepted_results) == 0

    # C. Run the complete RAG pipeline
    answer_result = generate_answer(
        question=question,
        top_k=TOP_K
    )

    citations = answer_result.get("citations", [])
    claims = answer_result.get("claims", [])

    cited_sources = list(dict.fromkeys(
        citation["source_name"]
        for citation in citations
    ))

    # D. Citation precision
    relevant_citations = [
        source for source in cited_sources
        if source in relevant_sources
    ]

    citation_precision = safe_divide(
        len(relevant_citations),
        len(cited_sources)
    )

    # E. Citation coverage
    citation_coverage = safe_divide(
        len(set(relevant_citations)),
        len(set(relevant_sources))
    )

    # F. Check citation integrity
    valid_citation_ids = {
        citation["citation_id"]
        for citation in citations
    }

    citation_integrity = all(
        isinstance(claim.get("text"), str)
        and bool(claim["text"].strip())
        and bool(claim.get("citation_ids"))
        and set(claim["citation_ids"]).issubset(
            valid_citation_ids
        )
        for claim in claims
    )

    # G. Check insufficient-evidence detection
    actual_insufficient = answer_result.get(
        "insufficient_evidence"
    )

    expected_insufficient = test_case[
        "expected_insufficient"
    ]

    abstention_correct = (
        actual_insufficient == expected_insufficient
    )

    # H. Collect evaluation results
    report = {
        "test_id": test_case["id"],
        "question": question,
        "retrieval": retrieval_metrics,
        "retrieval_abstained": retrieval_abstained,
        "answer": answer_result.get("answer"),
        "claims": claims,
        "cited_sources": cited_sources,
        "citation_precision": round(citation_precision, 4),
        "citation_coverage": (
            round(citation_coverage, 4)
            if relevant_sources else None
        ),
        "citation_integrity": citation_integrity,
        "expected_insufficient": expected_insufficient,
        "actual_insufficient": actual_insufficient,
        "abstention_correct": abstention_correct,
        "expected_facts_for_manual_review": (
            test_case["expected_facts"]
        )
    }

    # I. Display results
    print("\nRetrieval:")
    print(json.dumps(retrieval_metrics, indent=2))

    print("\nGenerated answer:")
    print(answer_result.get("answer"))

    print("\nCitations:", cited_sources)
    print("Citation precision:", report["citation_precision"])
    print("Citation coverage:", report["citation_coverage"])
    print("Citation integrity:", citation_integrity)
    print("Abstention correct:", abstention_correct)

    return report


# ==========================================
# 4. RUN ALL TESTS
# ==========================================

def main():

    app = create_app()

    reports = []

    with app.app_context():

        for test_case in TEST_CASES:

            try:
                report = evaluate_case(test_case)
                reports.append(report)

            except Exception as error:
                print(
                    f"\nERROR in {test_case['id']}: {error}"
                )

                reports.append({
                    "test_id": test_case["id"],
                    "question": test_case["question"],
                    "error": str(error)
                })

    # ======================================
    # 5. CALCULATE OVERALL METRICS
    # ======================================

    successful = [
        report for report in reports
        if "error" not in report
    ]

    def average_metric(key):
        values = [
            report["retrieval"][key]
            for report in successful
            if report["retrieval"][key] is not None
        ]

        if not values:
            return 0.0

        return round(sum(values) / len(values), 4)

    def average_top_level(key):
        values = [
            report[key]
            for report in successful
            if report[key] is not None
        ]

        if not values:
            return 0.0

        return round(sum(values) / len(values), 4)

    summary = {
        "total_tests": len(TEST_CASES),
        "successful_tests": len(successful),
        "failed_tests": len(reports) - len(successful),
        "precision_at_k": average_metric("precision_at_k"),
        "recall_at_k": average_metric("recall_at_k"),
        "citation_precision": average_top_level(
            "citation_precision"
        ),
        "citation_coverage": average_top_level(
            "citation_coverage"
        ),
        "citation_integrity_rate": average_top_level(
            "citation_integrity"
        ),
        "abstention_accuracy": average_top_level(
            "abstention_correct"
        )
    }

    final_report = {
        "evaluation_date": datetime.now(
            timezone.utc
        ).isoformat(),
        "model": os.getenv(
            "OLLAMA_MODEL",
            "qwen3:0.6b"
        ),
        "similarity_threshold": MIN_SIMILARITY,
        "top_k": TOP_K,
        "summary": summary,
        "test_results": reports
    }

    # ======================================
    # 6. SAVE JSON REPORT
    # ======================================

    output_directory = Path(__file__).resolve().parent

    output_path = (
        output_directory / "evaluation_results.json"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            final_report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # ======================================
    # 7. DISPLAY FINAL SUMMARY
    # ======================================

    print("\n" + "=" * 65)
    print("ENGIMIND RAG EVALUATION SUMMARY")
    print("=" * 65)

    for metric, value in summary.items():
        print(f"{metric}: {value}")

    print("\nFull report saved to:")
    print(output_path)


if __name__ == "__main__":
    main()
