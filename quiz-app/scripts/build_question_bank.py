#!/usr/bin/env python3
"""Convert the saved lesson question text files into the quiz app's JSON bank."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MATERIALS = ROOT / "professional computing slides and materials"
OUTPUT = Path(__file__).resolve().parents[1] / "src" / "data" / "questions.json"

LESSONS = {
    1: ("The Foundations of Computer Ethics", "Ethics, values, integrity and responsible decisions"),
    2: ("Ethical Duties of IT Workers and Users", "Professional responsibility, access and safe practice"),
    3: ("Computer and Internet Crime", "Cybercrime, attacks and incident response"),
    4: ("Data Privacy and Responsible Information Handling", "Personal data, privacy and safeguards"),
    5: ("Freedom of Expression in the Digital Age", "Expression, moderation and responsible sharing"),
    6: ("Intellectual Property Rights in Computing", "Copyright, Creative Commons and licensing"),
    7: ("Ethical Practices in Software Development", "Fair, secure and accessible software"),
    8: ("The Social and Economic Impact of IT", "Digital access and technology's social impact"),
    9: ("Digital Footprints and Social Networking", "Online identity, privacy and reputation"),
}

# Correct options are based on the lesson notes and the answer choices saved with each quiz.
ANSWER_KEYS: dict[int, dict[int, str | bool]] = {
    1: {
        1: "B", 2: "D", 3: "B", 4: "C", 5: "D", 6: True, 7: "B", 8: "A",
        10: "D", 12: "B", 13: "D", 14: "D", 15: "C", 16: True, 17: "D",
        18: "B", 19: "A", 20: "B", 21: False, 22: False, 23: "C", 24: "B",
        25: True, 26: "D", 27: "D", 28: False, 29: False, 30: "B", 31: "A",
        32: True, 33: True, 34: False, 35: "D", 36: "C", 37: False, 38: "B",
        39: False, 41: "C", 42: True, 44: "D", 45: True,
    },
    2: {
        1: False, 2: "D", 3: "B", 4: "D", 5: "C", 6: False, 7: "D", 9: True,
        10: True, 11: "D", 12: "D", 13: False, 14: "D", 15: False, 16: "A",
        17: False, 18: True, 19: "C", 20: "C", 21: "D", 22: False, 23: "A",
        24: True, 27: "D",
    },
    3: {1: "A", 2: "B", 3: "D", 4: "B"},
    4: {
        1: "D", 2: "D", 3: "B", 4: "A", 5: "C", 6: "C", 7: "A", 8: "A",
        9: "C", 10: "A", 11: "D", 12: "C", 13: "B", 14: "C", 15: "A",
        16: "A", 17: "C", 18: "B", 19: "C", 20: "D", 21: "C",
    },
    5: {
        1: "C", 2: "D", 3: "B", 4: "A", 5: "A", 6: "B", 7: "C", 8: "C",
        9: "A", 10: "C", 11: "A", 12: "A", 13: "C", 14: "D", 15: "B",
        16: "A", 17: "B", 18: "D", 19: "B", 20: "B", 21: "B", 22: "B",
        23: "A", 24: "C", 25: "C", 26: "D", 27: "B", 28: "B",
    },
    6: {
        1: "A", 2: "D", 3: "D", 4: "C", 5: "B", 6: "D", 7: "A", 8: "A",
        9: "A", 10: "D", 11: "A", 12: "B", 13: "C", 14: "B", 15: "B",
        16: "D", 17: "C", 18: "D", 19: "B", 20: "D", 21: "B", 22: "C",
        23: "B", 24: "A", 25: "C", 26: "C", 27: "D", 28: "B", 29: "D",
        30: "C", 31: "B",
    },
    7: {1: "A", 2: "C", 3: "C", 4: "B", 5: "A", 6: "D", 7: "D", 8: "B"},
    8: {1: "C", 2: "C"},
    9: {1: "D", 2: "B", 3: "D", 4: "B"},
}

FILL_INS: dict[tuple[int, int], list[str]] = {
    (1, 9): ["Audit trail", "Transparency", "Proportionality", "Stakeholder"],
    (1, 11): ["Morals", "Competing duties", "Ethics", "Values"],
    (1, 40): ["Accountability", "Proportionality", "Audit trail", "Ethics"],
    (1, 43): ["Descriptive ethics", "Normative ethics", "Meta-ethics", "Virtue ethics"],
    (2, 8): ["Professional conduct", "Conflict of interest", "Least privilege", "Credential"],
    (2, 25): ["Code of ethics", "Acceptable-use policy", "Professional body", "Certification"],
    (2, 26): ["Credential", "Authentication", "Authorisation", "Privilege"],
    (2, 28): ["Continuing professional development", "Certification", "Access review", "Duty of care"],
    (2, 29): ["Whistleblowing", "Retaliation", "Incident response", "Audit trail"],
}

FILES = {
    1: "firsttextquestions.txt",
    2: "notes2questions.txt",
    3: "notes3questions.txt",
    4: "notes4questions.txt",
    5: "notes5questions.txt",
    6: "notes6questions.txt",
    7: "notes7questions.txt",
    8: "notes8questions.txt",
    9: "notes9questions.txt",
}
QUESTION_RE = re.compile(r"^(\d+)\.\s+(.*)$")
OPTION_RE = re.compile(r"^([A-D])\.\s+(.*)$")


def normalize(value: str) -> str:
    return " ".join(re.findall(r"[\w]+", value.casefold()))


def parse_lesson(lesson: int) -> list[dict]:
    path = MATERIALS / FILES[lesson]
    lines = path.read_text(encoding="utf-8").splitlines()
    parsed: list[dict] = []
    current: dict | None = None

    def save_current() -> None:
        nonlocal current
        if current is not None:
            parsed.append(current)
            current = None

    for raw_line in lines:
        line = raw_line.strip()
        match = QUESTION_RE.match(line)
        if match:
            save_current()
            current = {"number": int(match.group(1)), "prompt": match.group(2), "options": []}
            continue
        if current is None or not line:
            continue
        option = OPTION_RE.match(line)
        if option:
            current["options"].append({"key": option.group(1), "text": option.group(2)})
        elif line.startswith("[ ]"):
            current["options"] = [{"key": "T", "text": "True"}, {"key": "F", "text": "False"}]
        # Ignore follow-up discussion, such as the clarification about privileged access.
    save_current()

    questions: list[dict] = []
    answer_map = ANSWER_KEYS[lesson]
    for item in parsed:
        number = item["number"]
        options = item["options"]
        answer = answer_map.get(number)
        if options:
            if answer is None:
                raise ValueError(f"Missing answer key for lesson {lesson}, question {number}")
            if [option["key"] for option in options] == ["T", "F"]:
                correct_index = 0 if answer is True else 1
            else:
                correct_index = ord(answer) - ord("A") if isinstance(answer, str) else -1
            if not 0 <= correct_index < len(options):
                raise ValueError(f"Invalid answer for lesson {lesson}, question {number}: {answer}")
            choices = [option["text"] for option in options]
        else:
            choices = FILL_INS.get((lesson, number), [])
            if not choices:
                raise ValueError(f"Missing options for fill-in question in lesson {lesson}, question {number}")
            # Fill-in answers are pre-arranged below; resolve them by lesson/question.
            fill_correct = {
                (1, 9): "Transparency",
                (1, 11): "Competing duties",
                (1, 40): "Proportionality",
                (1, 43): "Descriptive ethics",
                (2, 8): "Professional conduct",
                (2, 25): "Code of ethics",
                (2, 26): "Credential",
                (2, 28): "Continuing professional development",
                (2, 29): "Whistleblowing",
            }[(lesson, number)]
            correct_index = choices.index(fill_correct)

        lesson_title, _ = LESSONS[lesson]
        correct_text = choices[correct_index]
        questions.append({
            "id": f"lesson-{lesson}-question-{number}",
            "lesson": lesson,
            "lessonTitle": lesson_title,
            "number": number,
            "prompt": item["prompt"],
            "options": choices,
            "answerIndex": correct_index,
            "explanation": f"The correct answer is {correct_text}. Review this concept in Notes {lesson}: {lesson_title}.",
        })

    return questions


def main() -> None:
    result: list[dict] = []
    seen: set[tuple] = set()
    source_counts: dict[str, int] = {}
    for lesson in FILES:
        lesson_questions = parse_lesson(lesson)
        unique_count = 0
        for question in lesson_questions:
            key = (
                lesson,
                normalize(question["prompt"]),
                tuple(normalize(option) for option in question["options"]),
            )
            if key in seen:
                continue
            seen.add(key)
            result.append(question)
            unique_count += 1
        source_counts[str(lesson)] = unique_count

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(result)} unique questions to {OUTPUT}")
    print("Unique question count by lesson:", source_counts)


if __name__ == "__main__":
    main()
