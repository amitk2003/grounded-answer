"""Run authored scenarios and print actual outcomes/mistakes for review."""

from scenarios import EDGE_CASES, SCENARIOS
from app.verification import verify


def main():
    total = 0
    mistakes = []
    for case in SCENARIOS:
        actual = [result.verdict.value for result in verify(case["reference"], case["answer"])]
        expected = case["expected"]
        total += len(expected)
        if actual != expected:
            mistakes.append((case["name"], expected, actual))
        print(f"{case['name']}: expected={expected} actual={actual} {'PASS' if actual == expected else 'MISMATCH'}")
    for case in EDGE_CASES:
        actual = [result.verdict.value for result in verify(case["reference"], case["answer"])]
        expected = [case["expected"]]
        total += 1
        if actual != expected:
            mistakes.append((case["name"], expected, actual))
        print(f"{case['name']}: expected={expected} actual={actual} {'PASS' if actual == expected else 'MISMATCH'}")
    print(f"\nExact scenario matches: {total - len(mistakes)}/{total}")
    print("Observed mistakes:")
    if not mistakes:
        print("- None on this small authored set; this is not evidence of perfect reasoning.")
    else:
        for name, expected, actual in mistakes:
            print(f"- {name}: expected {expected}, got {actual}")


if __name__ == "__main__":
    main()
