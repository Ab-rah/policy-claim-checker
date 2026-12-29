"""Fictional bike rental policy and expected verdicts."""
POLICY = ("Helmets are free. Delivery costs $8. "
          "Bookings can be cancelled within 24 hours with a receipt.")

CASES = [
    ("Supported", "Helmets are free.", ["supported"]),
    ("Missing condition", "Bookings can be cancelled within 24 hours.", ["unsupported"]),
    ("Mixed", "Helmets are free and locks are included.", ["supported", "unsupported"]),
    ("Contradiction", "Delivery costs $12.", ["contradicted"]),
    ("Off topic", "The museum opens at noon.", ["unsupported"]),
]
