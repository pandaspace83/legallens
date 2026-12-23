"""Questions that say "the document" are searched in the document's own word (DT-6.7)."""

import pytest

from legallens.search.doc_kind import kind_of, name_the_document, shared_kind


@pytest.mark.parametrize(
    ("filename", "opening", "kind"),
    [
        ("specimen_policy.pdf", "", "policy"),
        ("smith_msa_v3.pdf", "MASTER SERVICES AGREEMENT This Master Services Agreement", "agreement"),
        ("scan0042.pdf", "Homeowners Policy - Declarations Page", "policy"),
        ("email_from_acme_counsel.eml", "", "email"),
        ("exhibit_b_invoices.pdf", "", "invoice"),
        ("rivera_lease.txt", "", "lease"),
        ("scan0042.pdf", "Some text that says nothing about what it is", None),
        ("scan0042.pdf", "x" * 500 + " agreement", None),  # only the start counts
        ("preorder.pdf", "", None),  # "order" inside another word is not a kind
    ],
)
def test_kind_of(filename: str, opening: str, kind: str | None) -> None:
    assert kind_of(filename, opening) == kind


def test_the_file_name_comes_before_the_text() -> None:
    assert kind_of("lease_notice.pdf", "This agreement") == "lease"


def test_shared_kind_needs_one_known_kind() -> None:
    assert shared_kind(["policy", "policy"]) == "policy"
    assert shared_kind(["policy", "lease"]) is None
    assert shared_kind(["policy", None]) is None
    assert shared_kind([]) is None


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        (
            "What are the key dates and deadlines in the document?",
            "What are the key dates and deadlines in the policy?",
        ),
        ("What does this file say about the deductible?", "What does the policy say about the deductible?"),
        ("Summarise my attachment", "Summarise the policy"),
        ("Which documents mention the deposit?", "Which documents mention the deposit?"),
        ("When is the premium due?", "When is the premium due?"),
        ("What does the agreement say?", "What does the agreement say?"),
    ],
)
def test_the_document_is_said_as_its_kind(question: str, expected: str) -> None:
    assert name_the_document(question, "policy") == expected


def test_without_a_kind_the_question_is_unchanged() -> None:
    question = "What are the key dates in the document?"
    assert name_the_document(question, None) == question
