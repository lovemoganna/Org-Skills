from guard import accept

cases = [
    ("0", True), ("007", True), ("1234567890", True),
    ("", False), ("１２", False), ("٣", False), ("²", False),
    ("+2", False), ("-3", False), ("1.2", False), ("2a", False),
    (" 1", False), ("1\n", False), (None, False), (42, False),
    (True, False), (b"123", False), ([], False), ({}, False)
]
failed = 0
for x, expected in cases:
    try:
        result = accept(x)
    except Exception as exc:
        result = type(exc).__name__
    print(ascii(x), "expected", expected, "got", result)
    failed += result is not expected
print(len(cases), "cases,", failed, "failures")
raise SystemExit(int(bool(failed)))
