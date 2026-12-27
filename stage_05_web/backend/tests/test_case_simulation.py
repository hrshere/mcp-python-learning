import json
import random
import unittest
from pathlib import Path

from stage_05_web.backend.app.case_simulation import (
    QUESTIONS, CaseAnswerRequest, advance_case, default_answer, match_question,
    matches_case, start_case, undo_case,
)


EXAMPLE = json.loads(Path(__file__).with_name("hand_pain_example.json").read_text())
SAMPLE_PATH = ("q1", "q6", "q11", "q16", "q21", "q27")


def choose(state, question_id, answer_id, custom=None):
    return advance_case(state, CaseAnswerRequest(
        question_id=question_id, answer_id=answer_id,
        custom_answer=custom if answer_id == "custom" else None,
    ))


class CaseSimulationTests(unittest.TestCase):
    def test_exact_question_bank_matches_supplied_example(self):
        expected = {q["id"]: q["question"] for step in EXAMPLE
                    for q in step.get("follow_up_questions", [])}
        self.assertEqual(len(expected), 30)
        self.assertEqual({key: q.text for key, q in QUESTIONS.items()}, expected)
        for step in EXAMPLE:
            for q in step.get("follow_up_questions", []):
                if q.get("priority") == "critical":
                    self.assertEqual(QUESTIONS[q["id"]].priority, "critical")

    def test_sample_path_reaches_conclusion(self):
        state = start_case()
        self.assertEqual(state.patient_input, EXAMPLE[0]["patient_input"])
        for index, key in enumerate(SAMPLE_PATH):
            self.assertIn(key, [q.id for q in state.questions])
            state = choose(state, key, default_answer(key))
            self.assertEqual(state.history[-1].question_id, key)
            self.assertEqual(state.history[-1].answer, EXAMPLE[index]["assumed_patient_response"])
        self.assertEqual(state.status, "concluded")
        self.assertIsNotNone(state.assessment)
        self.assertTrue(state.assessment.doctor_confirmation_required)
        for field in ("clinical_summary", "possible_diagnoses", "provisional_assessment", "urgency", "recommendation"):
            self.assertIsNotNone(getattr(state.assessment, field))
        self.assertEqual(state.questions, [])

    def test_natural_openings_and_server_question_matching(self):
        for text in ("My left hand hurts", "The patient has pain in the left wrist. What should I ask?",
                     EXAMPLE[0]["patient_input"]):
            self.assertTrue(matches_case(text))
        self.assertFalse(matches_case("My right hand hurts"))
        state = start_case()
        for question in state.questions:
            self.assertEqual(match_question(state, question.text.upper()).id, question.id)
        self.assertIsNone(match_question(state, "Unrelated question"))

    def test_defaults_and_all_options_are_valid(self):
        for key, question in QUESTIONS.items():
            with self.subTest(question=key):
                self.assertIn(default_answer(key), [option.id for option in question.options])
                self.assertIn("custom", [option.id for option in question.options])

    def test_all_sample_stage_options_and_safety_branches(self):
        state = start_case()
        for step, selected in zip(EXAMPLE[:-1], SAMPLE_PATH):
            self.assertEqual([q.id for q in state.questions], [q["id"] for q in step["follow_up_questions"]])
            for question in state.questions:
                for option in question.options:
                    with self.subTest(question=question.id, answer=option.id):
                        branch = choose(state, question.id, option.id, "Uncertain fictional answer")
                        self.assertEqual(branch.history[-1].answer_id, option.id)
                        self.assertEqual(undo_case(branch), state)
            state = choose(state, selected, default_answer(selected))
        self.assertEqual(state.status, "concluded")
        for question_id, answer_id, expected in (
            ("q4", "yes", "emergency"), ("q5", "yes", "urgent_review"),
            ("q14", "yes", "urgent_review"), ("q16", "injury", "urgent_review"),
        ):
            state = start_case()
            for previous in SAMPLE_PATH:
                if question_id in [q.id for q in state.questions]:
                    break
                state = choose(state, previous, default_answer(previous))
            branch = choose(state, question_id, answer_id)
            self.assertEqual(branch.assessment.disposition, expected)

    def test_safety_and_custom_revisions(self):
        initial = start_case()
        for answer, disposition in (("yes", "emergency"), ("unsure", "urgent_review")):
            state = choose(initial, "q1", answer)
            self.assertEqual(state.assessment.disposition, disposition)
            self.assertEqual(undo_case(state), initial)
        with self.assertRaises(ValueError):
            choose(initial, "q1", "custom")
        state = choose(initial, "q1", "custom", "Uncertain fictional response")
        self.assertEqual(state.assessment.disposition, "urgent_review")
        self.assertEqual(state.history[-1].answer, "Uncertain fictional response")
        with self.assertRaises(ValueError):
            choose(initial, "q999", "yes")

    def test_varied_branches_terminate(self):
        rng = random.Random(42)
        for _ in range(500):
            state = start_case()
            while state.status == "in_progress":
                question = rng.choice(state.questions)
                option = rng.choice(question.options)
                state = choose(state, question.id, option.id, "Fictional detail")
                ids = [turn.question_id for turn in state.history]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertLessEqual(len(ids), len(QUESTIONS))
            self.assertIsNotNone(state.assessment)


if __name__ == "__main__":
    unittest.main()
