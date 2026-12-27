import asyncio
import json
import unittest
from pathlib import Path

from asgi_client import asgi_request
from stage_05_web.backend.app.main import app


class CaseAcceptance(unittest.TestCase):
    def call(self, method, path, payload=None, token=None):
        return asyncio.run(asgi_request(app, method, "/api/v1" + path, payload, token))

    def login(self, doctor):
        status, result = self.call("POST", "/auth/demo-session", {"doctor_id": doctor})
        self.assertEqual(status, 200)
        token = result["access_token"]
        self.addCleanup(self.call, "DELETE", "/session", token=token)
        return token

    def start(self, token, text="My left hand hurts"):
        status, chat = self.call("POST", "/chats", {"first_message": text, "locale": "en"}, token)
        self.assertEqual(status, 201)
        self.assertEqual(chat["messages"][0]["text"], text)
        return chat

    def test_existing_starter_exposes_editable_complaint(self):
        status, config = self.call("GET", "/ui-config?locale=en")
        self.assertEqual(status, 200)
        starter = next(item for item in config["starting_points"] if item["id"] == "draft_followups")
        self.assertEqual(starter["action"], "prefill")
        self.assertIn("left hand", starter["prompt"].lower())
        token = self.login("doctor-mira")
        chat = self.start(token, starter["prompt"])
        self.assertEqual(len(chat["messages"][-1]["suggested_questions"]), 5)

    def test_each_initial_question_is_sent_through_normal_chat(self):
        token = self.login("doctor-mira")
        for index in range(5):
            with self.subTest(index=index):
                chat = self.start(token)
                question = chat["messages"][-1]["suggested_questions"][index]
                status, updated = self.call("POST", f"/chats/{chat['id']}/messages",
                                            {"text": question, "locale": "en"}, token)
                self.assertEqual(status, 200)
                self.assertEqual(updated["messages"][-2]["text"], question)
                reply = updated["messages"][-1]
                self.assertTrue(reply["text"])
                self.assertTrue(reply["case_reply"]["options"])
                self.assertIn(reply["case_reply"]["selected_id"], [o["id"] for o in reply["case_reply"]["options"]])
                self.assertTrue(reply["suggested_questions"])
                self.assertEqual(self.call("GET", f"/chats/{chat['id']}", token=token)[1], updated)

    def test_full_default_path_reaches_conclusion(self):
        token = self.login("doctor-mira")
        chat = self.start(token, "The patient has pain in the left wrist. What should I ask?")
        for _ in range(30):
            suggestions = chat["messages"][-1]["suggested_questions"]
            if not suggestions:
                break
            self.assertLessEqual(len(suggestions), 5)
            status, chat = self.call("POST", f"/chats/{chat['id']}/messages", {"text": suggestions[0]}, token)
            self.assertEqual(status, 200)
        else:
            self.fail("The simulated conversation did not reach a conclusion")
        self.assertEqual(chat["simulation"]["status"], "concluded")
        self.assertIsNotNone(chat["simulation"]["assessment"])
        self.assertTrue(chat["messages"][-1]["text"])

    def test_supplied_sample_conversation_and_structured_conclusion(self):
        fixture = Path(__file__).parent.parent / "backend/tests/hand_pain_example.json"
        example = json.loads(fixture.read_text())
        token = self.login("doctor-mira")
        chat = self.start(token, example[0]["patient_input"])
        for step in example[:-1]:
            expected = next(q for q in step["follow_up_questions"] if q["id"] == step["doctor_selected_question"])
            self.assertIn(expected["question"], chat["messages"][-1]["suggested_questions"])
            status, chat = self.call("POST", f"/chats/{chat['id']}/messages", {"text": expected["question"]}, token)
            self.assertEqual(status, 200)
            self.assertEqual(chat["messages"][-1]["case_reply"]["question_id"], expected["id"])
            self.assertIn(step["assumed_patient_response"], chat["messages"][-1]["text"])
        assessment = chat["simulation"]["assessment"]
        self.assertEqual(chat["simulation"]["status"], "concluded")
        self.assertTrue(assessment["doctor_confirmation_required"])
        for key in ("clinical_summary", "possible_diagnoses", "provisional_assessment", "urgency", "recommendation"):
            self.assertTrue(assessment[key], key)
        expected_summary = example[-1]["clinical_summary"]
        for key, expected in expected_summary.items():
            self.assertEqual(assessment["clinical_summary"][key], expected, key)
        self.assertEqual(assessment["possible_diagnoses"], example[-1]["possible_diagnoses"])
        self.assertEqual(assessment["provisional_assessment"], example[-1]["provisional_assessment"])
        self.assertEqual(assessment["urgency"], example[-1]["urgency"])
        self.assertEqual(chat["messages"][-1]["suggested_questions"], [])

    def test_revision_rebranches_and_is_workspace_scoped(self):
        first, second = self.login("doctor-mira"), self.login("doctor-arjun")
        chat = self.start(first)
        question = next(q for q in chat["messages"][-1]["suggested_questions"] if "chest" in q.lower())
        path = f"/chats/{chat['id']}"
        status, updated = self.call("POST", path + "/messages", {"text": question}, first)
        self.assertEqual(status, 200)
        self.assertEqual(updated["messages"][-1]["case_reply"]["selected_id"], "no")
        self.assertEqual(self.call("POST", path + "/case-reply", {"answer_id": "yes"}, second)[0], 404)
        self.assertEqual(self.call("POST", path + "/case-reply", {"answer_id": "invalid"}, first)[0], 422)
        status, emergency = self.call("POST", path + "/case-reply", {"answer_id": "yes"}, first)
        self.assertEqual(status, 200)
        self.assertEqual(emergency["simulation"]["assessment"]["disposition"], "emergency")
        self.assertEqual(emergency["messages"][-1]["suggested_questions"], [])
        status, restored = self.call("POST", path + "/case-reply", {"answer_id": "no"}, first)
        self.assertEqual(status, 200)
        self.assertEqual(restored["simulation"]["status"], "in_progress")
        self.assertEqual(len(restored["messages"]), len(updated["messages"]))
        self.assertEqual(self.call("GET", path, token=second)[0], 404)

    def test_unknown_question_does_not_fabricate_a_case_answer(self):
        token = self.login("doctor-mira")
        chat = self.start(token)
        status, updated = self.call("POST", f"/chats/{chat['id']}/messages",
                                    {"text": "What is the weather tomorrow?"}, token)
        self.assertEqual(status, 200)
        self.assertEqual(updated["simulation"]["history"], [])
        self.assertTrue(updated["messages"][-1]["suggested_questions"])
        self.assertIsNone(updated["messages"][-1].get("case_reply"))

    def test_custom_answer_requires_text_and_stops_for_review(self):
        token = self.login("doctor-mira")
        chat = self.start(token)
        path = f"/chats/{chat['id']}"
        question = chat["messages"][-1]["suggested_questions"][0]
        self.assertEqual(self.call("POST", path + "/messages", {"text": question}, token)[0], 200)
        self.assertEqual(self.call("POST", path + "/case-reply", {"answer_id": "custom"}, token)[0], 422)
        status, result = self.call("POST", path + "/case-reply", {
            "answer_id": "custom", "custom_answer": "A different fictional response",
        }, token)
        self.assertEqual(status, 200)
        self.assertEqual(result["simulation"]["status"], "concluded")
        self.assertEqual(result["simulation"]["assessment"]["disposition"], "urgent_review")
        self.assertEqual(result["messages"][-1]["case_reply"]["selected_id"], "custom")

    def test_regular_chat_remains_available(self):
        token = self.login("doctor-mira")
        chat = self.start(token, "A general fictional question")
        self.assertIsNone(chat.get("simulation"))

    def test_case_can_start_inside_an_existing_conversation(self):
        token = self.login("doctor-mira")
        chat = self.start(token, "A general fictional question")
        status, updated = self.call("POST", f"/chats/{chat['id']}/messages",
                                    {"text": "My left hand hurts"}, token)
        self.assertEqual(status, 200)
        self.assertEqual(updated["id"], chat["id"])
        self.assertEqual(updated["messages"][:2], chat["messages"])
        self.assertEqual(updated["messages"][-2]["text"], "My left hand hurts")
        self.assertEqual(len(updated["messages"][-1]["suggested_questions"]), 5)


if __name__ == "__main__":
    unittest.main()
