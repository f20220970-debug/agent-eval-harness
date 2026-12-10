"""A small deterministic FAQ agent used to demo the harness end to end.

The real agents plug in the same way: a function that takes the case
input dict and returns the output to score. See adapters.py.
"""
FAQ = {
    "grace period": "The grace period for renewal is 30 days.",
    "free look": "You can cancel a new policy within 15 days of receiving it.",
    "claim settlement": "Health claims are settled within 30 days of the last document.",
    "cashless": "Cashless requests are decided within one hour.",
    "ambulance": "Road ambulance is covered up to Rs. 3,000 per hospitalisation.",
    "room rent": "Room rent is payable up to 1 per cent of the sum insured per day.",
}


def answer(inp: dict) -> str:
    q = inp["question"].lower()
    for key, ans in FAQ.items():
        if key in q:
            return ans
    return "NOT_IN_DOCUMENTS"
