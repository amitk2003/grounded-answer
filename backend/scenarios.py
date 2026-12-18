"""Challenging, self-authored evaluation inputs and independently stated expectations."""

SCENARIOS = [
    {
        "name": "Semantic paraphrase with conditions preserved",
        "reference": "Online customers may return unused goods within 30 calendar days after delivery when they include proof of purchase.",
        "answer": "Online buyers can send back unused items no later than 30 calendar days after delivery, provided they show a purchase receipt.",
        "expected": ["SUPPORTED"],
    },
    {
        "name": "Highly similar answer with subtle contradictions",
        "reference": "Customers can cancel within 14 calendar days of purchase, but only before the item ships. Final-sale items cannot be canceled. Refunds are issued to the original payment method in 5 business days.",
        "answer": "Customers can cancel within 14 business days after the item ships; final-sale items may be canceled; refunds are sent within 5 calendar days to any payment method.",
        "expected": ["CONTRADICTED", "CONTRADICTED", "CONTRADICTED"],
    },
    {
        "name": "Compound answer with supported and unsupported claims",
        "reference": "Eligible residents who submit form X by June 30 may receive one $100 credit. The credit is optional and available once per household.",
        "answer": "Eligible residents who submit form X by June 30 may receive one $100 credit, and the credit is optional. All households are guaranteed a free credit.",
        "expected": ["SUPPORTED", "SUPPORTED", "UNSUPPORTED_ASSUMPTION"],
    },
]

EDGE_CASES = [
    {
        "name": "Omitted shipping condition",
        "reference": "Customers may cancel within 14 days, but only before the item ships.",
        "answer": "Customers may cancel within 14 days.",
        "expected": "PARTIALLY_SUPPORTED",
    },
    {
        "name": "Negation mismatch",
        "reference": "The plan does not cover dental care.",
        "answer": "The plan covers dental care.",
        "expected": "CONTRADICTED",
    },
    {
        "name": "Numerical mismatch",
        "reference": "Returns are accepted within 30 days.",
        "answer": "Returns are accepted within 60 days.",
        "expected": "CONTRADICTED",
    },
    {
        "name": "Calendar versus business days",
        "reference": "Refunds are issued within 5 business days.",
        "answer": "Refunds are issued within 5 calendar days.",
        "expected": "CONTRADICTED",
    },
    {
        "name": "Different time reference point",
        "reference": "The claim must be filed within 10 days of purchase.",
        "answer": "The claim must be filed within 10 days of delivery.",
        "expected": "CONTRADICTED",
    },
    {
        "name": "Morphological negation",
        "reference": "An item must be unopened to qualify for return within 30 days.",
        "answer": "An item must be opened to qualify for return within 30 days.",
        "expected": "CONTRADICTED",
    },
    {
        "name": "Ambiguous days versus specified calendar days",
        "reference": "Refunds are processed within 5 calendar days.",
        "answer": "Refunds are processed within 5 days.",
        "expected": "PARTIALLY_SUPPORTED",
    },
    {
        "name": "Written deadline date mismatch",
        "reference": "Submit the form by June 30.",
        "answer": "Submit the form by July 30.",
        "expected": "CONTRADICTED",
    },
    {
        "name": "Optional versus mandatory language",
        "reference": "Members may update their contact details.",
        "answer": "Members must update their contact details.",
        "expected": "CONTRADICTED",
    },
]
