"""The scoring itself is tested, so a good score means something."""
from consulta_segura.interpreter import EXAMPLES
from consulta_segura.samples import SAMPLES
from evaluation.cases import CASES
from evaluation.run_evaluation import evaluate

ANSWERS = dict(CASES)
REFUSAL = {"soportada": False, "motivo": "no"}


def test_reference_interpretations_score_full_marks():
    assert (evaluate(lambda q: ANSWERS[q] or REFUSAL).outcome == "correct").all()


def test_a_model_that_refuses_everything_scores_only_the_refusals():
    results = evaluate(lambda _q: REFUSAL)
    assert (results.outcome == "correct").sum() == sum(a is None for a in ANSWERS.values())


def test_questions_were_not_seen_by_the_prompt():
    assert not set(ANSWERS) & ({q for q, _ in EXAMPLES} | {s[0] for s in SAMPLES})
