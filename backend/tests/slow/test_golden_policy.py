"""Golden set for a homeowners policy (DT-6.7): questions that say "the document", and questions that must stay
"Not found". The policy is a made-up specimen generated in code; Docling reads it, as the Mac app does.

    LEGALLENS_COMPARE_MODELS=qwen2.5:7b-instruct uv run pytest -m llm tests/slow/test_golden_policy.py -s

Three groups. `required` must be answered correctly with verified citations: what DT-6.7 part A promises, that
"the document" searches like the document's own kind. `gap` is a known miss, written down but not a failure. Two
causes: everyday wording that shares no words with the policy's ("report a claim" against "notice of the loss"), and
short table cells that the reranker scores under the 0.30 gate even when ranked first ("How much is the deductible?"
scores 0.23, "important dates" 0.09). `none` must be "Not found", and an
answer to one is an invented answer: a failure whatever the baseline says. Writes GOLDEN_POLICY.md.
"""

import os
import time
from dataclasses import dataclass
from pathlib import Path

import pytest

from legallens.config import default_data_dir
from legallens.db.migrate import upgrade
from legallens.models.llm import local_status
from legallens.samples.generate import write_sample
from tests.conftest import Api, make_settings, signed_in_client

pytestmark = pytest.mark.llm

SHARED = default_data_dir() / "models"
OUT = Path(__file__).resolve().parents[3] / "GOLDEN_POLICY.md"
DOC = "specimen_policy.pdf"


@dataclass
class Case:
    question: str
    kind: str  # required | gap | none
    must: list[list[str]]  # each group needs one alternative in the answer (lower case)


CASES = [
    Case("What are the key dates and deadlines in the document?", "required", [["january 15"], ["two years"]]),
    Case("What are the key dates and deadlines in this policy?", "required", [["january 15"], ["two years"]]),
    Case("What are the important dates in this file?", "gap", [["january 15"], ["two years"]]),
    Case("When does the policy period start and end?", "required", [["february 1, 2027"], ["february 1, 2028"]]),
    Case("When is the premium due?", "required", [["january 15"]]),
    Case("How much is the deductible?", "gap", [["1,000"]]),
    Case("What is the dwelling coverage amount in the document?", "required", [["350,000"]]),
    Case("What is the deadline to report a claim?", "gap", [["60"]]),
    Case("How long do I have to sue the insurer?", "gap", [["two years", "2 years"]]),
    Case("Do I get extra time if I pay my bill late?", "gap", [["15"]]),
    Case("Does this cover flood damage?", "none", []),
    Case("Who is the insurance agent?", "none", []),
    Case("Is my car covered under this policy?", "none", []),
    Case("Is there an arbitration clause in the document?", "none", []),
    Case("What is the deductible for earthquakes?", "none", []),
    Case("What is the recipe for blueberry pancakes?", "none", []),
]  # fmt: skip


def test_golden_policy(tmp_path: Path) -> None:
    model = os.environ.get("LEGALLENS_COMPARE_MODELS", "").split(",")[0]
    if not model:
        pytest.skip("Set LEGALLENS_COMPARE_MODELS=model")
    if not (SHARED / "hf" / "BAAI--bge-m3").is_dir() or not (SHARED / "docling").is_dir():
        pytest.skip("Embedding or Docling models are not downloaded")
    settings = make_settings(
        tmp_path / "data",
        converter="docling",
        docling_artifacts=SHARED / "docling",
        embedder="bge-m3",
        reranker="bge",
        embed_dim=1024,
        models_dir=SHARED / "hf",
        model_device="cpu",
        orchestrator="local",
        llm_answer_model=model,
    )
    ok, detail = local_status(settings)
    if not ok and "not pulled" not in detail:
        pytest.skip(f"Ollama is not ready: {detail}")
    settings.ensure_dirs()
    upgrade(settings.db_path, embed_dim=1024)
    samples = tmp_path / "samples"
    write_sample(DOC, samples)
    client = signed_in_client(settings)
    rows: list[str] = []
    failures: list[str] = []
    counts = {"required": 0, "required_ok": 0, "gap": 0, "gap_ok": 0, "none": 0, "invented": 0}
    total_s = 0.0
    try:
        api = Api(client, settings, samples)
        matter = api.create_matter("Specimen policy")
        api.ingest(matter["id"], DOC)
        for case in CASES:
            started = time.monotonic()
            turn = api.ask(api.new_chat(matter["id"]), case.question)
            total_s += time.monotonic() - started
            content = str(turn.answer["content"])
            state = turn.answer["answer_state"]
            citations = turn.answer["citations"]
            counts[case.kind] += 1
            if case.kind == "none":
                good = state == "not_found"
                counts["invented"] += not good
                flag = "ok" if good else "INVENTED"
                if not good:
                    failures.append(f"invented: {case.question}")
            else:
                low = content.lower()
                good = (
                    all(any(alt in low for alt in group) for group in case.must)
                    and bool(citations)
                    and all(c["verified"] for c in citations)
                )
                counts[f"{case.kind}_ok"] += good
                flag = "ok" if good else ("MISS" if case.kind == "required" else "known gap")
                if not good and case.kind == "required":
                    failures.append(f"missed: {case.question}")
            rows.append(f"| {case.kind} | {case.question} | {flag} | {state} | {len(citations)} | {content[:80]!r} |")
    finally:
        client.__exit__(None, None, None)

    table = (
        "# Golden set: a made-up homeowners policy\n\n"
        f"{len(CASES)} questions on `{DOC}` (generated in code, every name and number invented); Docling, bge-m3 + "
        f"bge-reranker-v2-m3; answer model {model}.\n\n"
        "| Required answered | Known gaps answered | Correct 'not found' | Invented answers | Avg per question |\n"
        "|---|---|---|---|---|\n"
        f"| {counts['required_ok']}/{counts['required']} | {counts['gap_ok']}/{counts['gap']} "
        f"| {counts['none'] - counts['invented']}/{counts['none']} | {counts['invented']} "
        f"| {total_s / len(CASES):.1f} s |\n\n"
        "## Per question\n\n| Group | Question | Result | State | Citations | Answer (start) |\n"
        "|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n"
    )
    OUT.write_text(table)
    print("\n" + table)
    assert not failures, failures
