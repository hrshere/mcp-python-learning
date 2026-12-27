"""Deterministic fictional teaching case. Not a clinical decision system."""

from typing import Literal
import re

from pydantic import BaseModel, ConfigDict, Field


class CaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AnswerOption(CaseModel):
    id: str
    label: str


class CaseQuestion(CaseModel):
    id: str
    text: str
    priority: Literal["critical", "routine"]
    options: list[AnswerOption]


class CaseTurn(CaseModel):
    question_id: str
    question: str
    answer_id: str
    answer: str


class ClinicalSummary(CaseModel):
    symptom: str | None = None
    duration: str | None = None
    severity: int | None = Field(default=None, ge=1, le=10)
    trigger: str | None = None
    aggravating_factor: str | None = None
    relieving_factor: str | None = None
    functional_limitation: bool | None = None
    reported_red_flags: list[str] = Field(default_factory=list)


class CaseAssessment(CaseModel):
    disposition: Literal["emergency", "urgent_review", "clinician_review"]
    summary: str
    considerations: list[str] = Field(default_factory=list)
    reported_findings: list[str] = Field(default_factory=list)
    doctor_confirmation_required: Literal[True] = True
    clinical_summary: ClinicalSummary = Field(default_factory=ClinicalSummary)
    possible_diagnoses: list[str] = Field(default_factory=list)
    provisional_assessment: str | None = None
    urgency: Literal["low", "urgent", "emergency", "undetermined"] = "undetermined"
    recommendation: str = "A clinician should review the reported findings."


class CaseState(CaseModel):
    case_id: Literal["left-hand-pain"] = "left-hand-pain"
    title: str
    patient_input: str
    status: Literal["in_progress", "concluded"]
    questions: list[CaseQuestion]
    history: list[CaseTurn]
    assessment: CaseAssessment | None = None
    language: Literal["en"] = "en"


class CaseAnswerRequest(CaseModel):
    question_id: str
    answer_id: str
    custom_answer: str | None = Field(default=None, min_length=1, max_length=2000)


def question(id: str, text: str, options: list[tuple[str, str]], critical: bool = False) -> CaseQuestion:
    return CaseQuestion(id=id, text=text, priority="critical" if critical else "routine",
                        options=[AnswerOption(id=key, label=label) for key, label in
                                 [*options, ("custom", "Another answer")]])


YES_NO = [("yes", "Yes."), ("no", "No."), ("unsure", "I am not sure.")]
NO_SYMPTOMS = "No, I am not experiencing any of those symptoms."
NO_NEURO = "No, none of those symptoms."
QUESTIONS = {
    "q1": question("q1", "Are you experiencing chest discomfort, breathlessness, sweating or dizziness?", [("no", NO_SYMPTOMS), ("yes", "Yes, I have one or more of those symptoms."), ("unsure", "I am not sure.")], True),
    "q2": question("q2", "Where exactly in your left hand are you experiencing pain?", [("wrist", "The pain is mainly around my left wrist."), ("hand", "In my palm or fingers."), ("arm", "It extends into my forearm or upper arm."), ("unsure", "I cannot pin down the location.")]),
    "q3": question("q3", "When did the pain start?", [("day", "Yesterday."), ("gradual", "Gradually over several days."), ("sudden", "Suddenly, just now."), ("longer", "More than a week ago."), ("unsure", "I am not sure.")]),
    "q4": question("q4", "Are you experiencing sudden numbness or weakness, or has your hand become cold or discoloured?", YES_NO, True),
    "q5": question("q5", "Have you recently injured your hand?", YES_NO, True),
    "q6": question("q6", "Have you developed sudden weakness, numbness, difficulty speaking or unusual coldness or discoloration of your hand?", [("no", NO_NEURO), ("yes", "Yes, I have one or more of those symptoms."), ("unsure", "I am not sure.")], True),
    "q7": question("q7", "Is the pain limited to your hand or does it extend towards your shoulder?", [("hand", "It is limited to my hand."), ("arm", "It extends towards my shoulder."), ("unsure", "I am not sure.")]),
    "q8": question("q8", "Is the pain continuous or intermittent?", [("continuous", "It is continuous."), ("intermittent", "It comes and goes."), ("unsure", "I am not sure.")]),
    "q9": question("q9", "Does physical exertion bring on the pain?", YES_NO, True),
    "q10": question("q10", "Have you experienced similar pain previously?", YES_NO),
    "q11": question("q11", "Is the pain in your fingers, palm, wrist, forearm or upper arm?", [("wrist", "The pain is mainly around my left wrist."), ("fingers", "In my fingers."), ("palm", "In my palm."), ("arm", "In my forearm or upper arm."), ("unsure", "I cannot pin down the location.")]),
    "q12": question("q12", "How would you describe the pain: sharp, dull, burning or aching?", [("sharp", "Sharp."), ("dull", "Dull."), ("burning", "Burning."), ("aching", "A dull ache."), ("unsure", "I am not sure.")]),
    "q13": question("q13", "Does moving your hand make the pain worse?", YES_NO),
    "q14": question("q14", "Have you noticed any swelling or redness?", YES_NO, True),
    "q15": question("q15", "How severe is the pain on a scale of 1 to 10?", [("mild", "The pain is 3 out of 10."), ("moderate", "The pain is 5 out of 10."), ("severe", "The pain is 8 out of 10."), ("unsure", "I cannot rate it.")]),
    "q16": question("q16", "When did the wrist pain start, and what were you doing at the time?", [("lifting", "It started yesterday after lifting heavy boxes. I did not fall or directly injure my wrist."), ("repetition", "It started gradually during repetitive work."), ("injury", "It started after a fall onto my wrist."), ("sudden", "It started suddenly without a clear trigger."), ("unsure", "I cannot remember.")], True),
    "q17": question("q17", "Does bending your wrist increase the pain?", YES_NO),
    "q18": question("q18", "Does the pain increase when gripping objects?", YES_NO),
    "q19": question("q19", "Do you perform repetitive activities involving your wrist?", YES_NO),
    "q20": question("q20", "Have you recently fallen or directly injured your wrist?", YES_NO, True),
    "q21": question("q21", "How severe is the pain, and does wrist movement make it worse?", [("mild", "The pain is 3 out of 10 and increases when I bend my wrist. It improves with rest."), ("moderate", "The pain is 5 out of 10 and movement makes it worse."), ("severe", "The pain is 8 out of 10 and movement is very painful."), ("unsure", "I cannot rate it reliably.")], True),
    "q22": question("q22", "Does the pain improve when you rest your wrist?", YES_NO),
    "q23": question("q23", "Can you hold objects normally?", YES_NO, True),
    "q24": question("q24", "Have you noticed bruising around your wrist?", YES_NO),
    "q25": question("q25", "Does your wrist feel stiff?", YES_NO),
    "q26": question("q26", "Do you have swelling, redness, warmth or fever?", YES_NO, True),
    "q27": question("q27", "Are you able to move your wrist and grip objects normally?", [("normal", "Yes, I can move my wrist and hold objects. There is no swelling, redness or fever, and the pain is not worsening."), ("limited", "No, movement or grip is limited."), ("unsure", "I am not sure.")], True),
    "q28": question("q28", "Has the pain become worse since yesterday?", YES_NO, True),
    "q29": question("q29", "Have you had any previous wrist injuries?", YES_NO),
    "q30": question("q30", "Do you have any existing joint or bone conditions?", YES_NO),
}

STAGES = [tuple(f"q{n}" for n in range(start, start + 5)) for start in (1, 6, 11, 16, 21, 26)]
DEFAULT_ANSWERS = {
    "q1": "no", "q2": "wrist", "q3": "day", "q4": "no", "q5": "no",
    "q6": "no", "q7": "hand", "q8": "intermittent", "q9": "no", "q10": "no",
    "q11": "wrist", "q12": "aching", "q13": "yes", "q14": "no", "q15": "mild",
    "q16": "lifting", "q17": "yes", "q18": "yes", "q19": "no", "q20": "no",
    "q21": "mild", "q22": "yes", "q23": "yes", "q24": "no", "q25": "no",
    "q26": "no", "q27": "normal", "q28": "no", "q29": "no", "q30": "no",
}


def normalize(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def matches_case(text: str) -> bool:
    words = set(normalize(text).split())
    return ("left" in words and bool(words & {"hand", "wrist"})
            and bool(words & {"pain", "hurts", "aching", "ache", "sore"}))


def match_question(state: CaseState, text: str) -> CaseQuestion | None:
    normalized = normalize(text)
    return next((item for item in state.questions if normalize(item.text) == normalized), None)


def default_answer(question_id: str) -> str:
    return DEFAULT_ANSWERS[question_id]


def offered(stage: int) -> list[CaseQuestion]:
    return [QUESTIONS[key] for key in STAGES[stage]] if stage < len(STAGES) else []


def clinical_summary(answers: dict[str, str]) -> ClinicalSummary:
    location = next((answers[k] for k in ("q11", "q2") if k in answers), None)
    symptom = {"wrist": "Left wrist pain", "hand": "Left hand pain", "fingers": "Left finger pain",
               "palm": "Left palm pain", "arm": "Left arm pain"}.get(location)
    duration = {"day": "1 day", "gradual": "Several days", "sudden": "Sudden onset",
                "longer": "More than a week"}.get(answers.get("q3"))
    trigger = {"lifting": "Lifting heavy boxes", "repetition": "Repetitive activity",
               "injury": "Fall onto wrist"}.get(answers.get("q16"))
    if answers.get("q16") == "lifting":
        duration = "1 day"
    severity = {"mild": 3, "moderate": 5, "severe": 8}.get(answers.get("q21") or answers.get("q15"))
    moving = (answers.get("q21") in ("mild", "moderate", "severe") or
              any(answers.get(k) == "yes" for k in ("q13", "q17", "q18")))
    resting = answers.get("q21") == "mild" or answers.get("q22") == "yes"
    function = answers.get("q27") or answers.get("q23")
    limited = True if function == "limited" or (answers.get("q23") == "no" and not answers.get("q27")) else (
        False if function in ("normal", "yes") else None)
    flags = [QUESTIONS[k].text for k in ("q1", "q4", "q5", "q6", "q9", "q14", "q20", "q26", "q28")
             if answers.get(k) == "yes"]
    return ClinicalSummary(symptom=symptom, duration=duration, severity=severity, trigger=trigger,
                           aggravating_factor="Wrist movement" if moving else None,
                           relieving_factor="Rest" if resting else None,
                           functional_limitation=limited, reported_red_flags=flags)


def assessment_for(answers: dict[str, str], final: bool = False) -> CaseAssessment | None:
    summary = clinical_summary(answers)
    def review(disposition, text, urgency):
        return CaseAssessment(disposition=disposition, summary=text, urgency=urgency, clinical_summary=summary,
                              provisional_assessment="Clinical review required",
                              recommendation="Seek appropriate clinical assessment. Use emergency services if an emergency is suspected.")
    if any(answers.get(k) == "yes" for k in ("q1", "q4", "q6")):
        return review("emergency", "The fictional answers include a possible emergency warning sign.", "emergency")
    if any(answers.get(k) == "unsure" for k in ("q1", "q4", "q6")):
        return review("urgent_review", "A critical warning sign is uncertain and needs urgent assessment.", "urgent")
    if (any(answers.get(k) == "yes" for k in ("q5", "q9", "q14", "q20", "q26", "q28"))
            or any(answers.get(k) == "unsure" for k in ("q5", "q9", "q14", "q20", "q26", "q27", "q28"))
            or answers.get("q7") == "arm" or answers.get("q16") in ("injury", "sudden")
            or any(answers.get(k) == "arm" for k in ("q2", "q11"))
            or answers.get("q3") == "sudden" or answers.get("q21") == "severe"
            or answers.get("q15") == "severe" or answers.get("q27") == "limited" or answers.get("q23") == "no"):
        return review("urgent_review", "The fictional answers need prompt clinical assessment.", "urgent")
    if answers.get("q2") == "hand" or answers.get("q11") in ("fingers", "palm"):
        return review("clinician_review", "The reported location is outside this wrist scenario. A clinician should review the history.", "undetermined")
    if not final:
        return None
    supported = (answers.get("q1") == "no" and answers.get("q6") == "no"
                 and summary.symptom == "Left wrist pain" and summary.trigger in ("Lifting heavy boxes", "Repetitive activity")
                 and summary.severity == 3 and summary.aggravating_factor == "Wrist movement"
                 and summary.relieving_factor == "Rest" and summary.functional_limitation is False
                 and not summary.reported_red_flags
                 and not any(v in ("unsure", "custom", "other") for v in answers.values()))
    if supported:
        return CaseAssessment(
            disposition="clinician_review", summary="The fictional pattern could fit a musculoskeletal wrist strain. A clinician must confirm it.",
            clinical_summary=summary, urgency="low", provisional_assessment="Suspected musculoskeletal wrist strain",
            possible_diagnoses=["Wrist muscle or tendon strain", "Mild soft tissue injury", "Tendon irritation"],
            considerations=["Wrist muscle or tendon irritation is one possibility."],
            recommendation="Avoid aggravating activities and seek medical evaluation if symptoms persist or worsen.",
        )
    return review("clinician_review", "The available fictional answers do not establish a cause. A clinician should review the history.", "undetermined")


def start_case() -> CaseState:
    return CaseState(title="Fictional case · Left hand pain",
                     patient_input="I am experiencing pain in my left hand.",
                     status="in_progress", questions=offered(0), history=[])


def advance_case(state: CaseState, request: CaseAnswerRequest) -> CaseState:
    if state.status != "in_progress":
        raise ValueError("This case has already concluded.")
    current = next((item for item in state.questions if item.id == request.question_id), None)
    option = next((item for item in current.options if item.id == request.answer_id), None) if current else None
    if not current or not option:
        raise ValueError("Select an offered question and answer.")
    if option.id == "custom" and not (request.custom_answer or "").strip():
        raise ValueError("Enter the fictional patient's answer.")
    if option.id != "custom" and request.custom_answer is not None:
        raise ValueError("Custom text is only accepted for another answer.")
    history = [*state.history, CaseTurn(question_id=current.id, question=current.text,
                                       answer_id=option.id, answer=(
                                           request.custom_answer.strip() if option.id == "custom" else option.label))]
    answers = {turn.question_id: turn.answer_id for turn in history}
    if option.id == "custom":
        assessment = CaseAssessment(
            disposition="urgent_review",
            summary="This answer is outside the simulated options. A clinician must review it; "
                    "the simulator cannot safely infer urgency or a conclusion from free text.",
            urgency="undetermined", clinical_summary=clinical_summary(answers),
            provisional_assessment="Clinical review required",
        )
    else:
        assessment = assessment_for(answers, final=len(history) >= len(STAGES))
    if assessment:
        assessment.reported_findings = [f"{turn.question} — {turn.answer}" for turn in history]
    return state.model_copy(update={
        "history": history, "assessment": assessment,
        "status": "concluded" if assessment else "in_progress",
        "questions": [] if assessment else offered(len(history)),
    })


def undo_case(state: CaseState) -> CaseState:
    if not state.history:
        raise ValueError("There is no answer to undo.")
    previous = start_case()
    for turn in state.history[:-1]:
        previous = advance_case(previous, CaseAnswerRequest(
            question_id=turn.question_id, answer_id=turn.answer_id,
            custom_answer=turn.answer if turn.answer_id == "custom" else None,
        ))
    return previous
