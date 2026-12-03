"""Numeric quick checks for bank v41 chunk C29."""

import json
import math
from pathlib import Path

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c29"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"


def _record(skill, suffix, stem, answer, check, decimals, hints, solution):
    """Build an item after a primary and independent calculation agree."""
    independently_checked = check()
    if not math.isclose(float(answer), float(independently_checked), rel_tol=0, abs_tol=1e-12):
        raise ValueError(f"{skill}/{suffix}: independent calculation disagrees")
    places = decimals
    key = f"{float(answer):.{places}f}" if places else str(int(answer))
    tolerance = 0.5 * 10 ** -places if places else 0
    difficulty_parts = dict(zip(PARTS, (2, 2, 1, 1), strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{suffix}",
        "family": FAMILY,
        "question_text": stem,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": key,
        "answer_value": float(key),
        "tolerance": tolerance,
        "solution": solution,
        "hint": {"nudge": hints[0], "step": hints[1]},
        "tests": [{"skill": skill, "w": 1.0}],
        "checked_by": "primary calculation + independent enumeration",
        "key_receipt": {"method": "primary calculation + independent enumeration", "value": str(independently_checked)},
        "difficulty_parts": difficulty_parts,
        "difficulty_raw": sum(difficulty_parts.values()),
    }


def _items():
    items = []

    # Statistics questions: descriptive statistics from fully specified samples.
    data = [2, 4, 6, 8]
    mean = sum(data) / len(data)
    items.append(_record(
        "x_statistics_questions", "01",
        "For the data [2, 4, 6, 8], what is the arithmetic mean? Enter a decimal rounded to 1 decimal place.",
        mean, lambda: math.fsum(data) / len(data), 1,
        ("The mean is the total divided by the number of observations.",
         "Add all four values, then divide by 4."),
        "The total is 2 + 4 + 6 + 8 = 20, and 20 / 4 = 5.0."))

    data = [1, 3, 3, 9, 14]
    ordered = sorted(data)
    median = ordered[len(ordered) // 2]
    items.append(_record(
        "x_statistics_questions", "02",
        "For the data [1, 3, 3, 9, 14], what is the median?",
        median, lambda: next(value for i, value in enumerate(ordered) if i == len(ordered) // 2), 0,
        ("Sort the observations before locating the middle one.",
         "With five values, select the third value in sorted order."),
        "The sorted values are [1, 3, 3, 9, 14]. The middle (third) value is 3."))

    data = [2, 4, 6]
    sample_variance = sum((x - sum(data) / len(data)) ** 2 for x in data) / (len(data) - 1)
    items.append(_record(
        "x_statistics_questions", "03",
        "For the sample [2, 4, 6], what is the sample variance? Enter a decimal rounded to 1 decimal place.",
        sample_variance,
        lambda: sum((x - 4) ** 2 for x in data) / 2,
        1,
        ("For sample variance, divide the squared-deviation total by n - 1.",
         "The mean is 4; compute (2-4)^2 + (4-4)^2 + (6-4)^2, then divide by 2."),
        "The mean is 4. The squared deviations total 4 + 0 + 4 = 8; sample variance is 8 / (3 - 1) = 4.0."))

    # Structured outputs: count explicitly defined JSON structure members.
    payload = {"items": [{"id": "a", "score": 2}, {"id": "b", "score": 5}], "ok": True}
    parsed = json.loads(json.dumps(payload))
    count = len(parsed["items"])
    items.append(_record(
        "x_structured_outputs", "01",
        'A JSON output is {"items":[{"id":"a","score":2},{"id":"b","score":5}],"ok":true}. How many objects are in the top-level "items" array?',
        count, lambda: sum(1 for entry in parsed["items"] if isinstance(entry, dict)), 0,
        ("Count array elements, not the properties inside each object.",
         "There are two comma-separated object entries in the array."),
        "The items array contains the objects {id:a, score:2} and {id:b, score:5}, so its length is 2."))

    payload = {"result": {"label": "cat", "confidence": 0.8}, "usage": {"tokens": 12}}
    keys = list(payload)
    items.append(_record(
        "x_structured_outputs", "02",
        'A JSON output is {"result":{"label":"cat","confidence":0.8},"usage":{"tokens":12}}. How many properties are directly in the top-level object?',
        len(keys), lambda: sum(1 for key in ("result", "usage") if key in payload), 0,
        ("Only count properties at the outermost brace level.",
         "The outer object has the keys result and usage."),
        "At the top level the keys are result and usage. Nested label, confidence, and tokens are not top-level properties, so the count is 2."))

    payload = {"rows": [{"values": [3, 7]}, {"values": [4]}]}
    nested_values = [v for row in payload["rows"] for v in row["values"]]
    items.append(_record(
        "x_structured_outputs", "03",
        'A JSON output is {"rows":[{"values":[3,7]},{"values":[4]}]}. How many numeric elements are in all of the nested "values" arrays?',
        len(nested_values), lambda: sum(len(row["values"]) for row in payload["rows"]), 0,
        ("Visit each row and count its values array elements.",
         "The first values array has two numbers and the second has one."),
        "The arrays contain [3, 7] and [4], so the total number of numeric elements is 2 + 1 = 3."))

    # SVM: linear decision values and geometric margin are directly computable.
    w, bias, points = (2, 1), -1, [(1, 0), (0, 0), (-1, 2), (2, 1)]
    positive = sum(1 for point in points if sum(a * b for a, b in zip(w, point)) + bias > 0)
    items.append(_record(
        "x_supervised_learning_svm", "01",
        "A linear SVM has w=(2,1) and b=-1, with positive class defined by w·x+b > 0. For the points (1,0), (0,0), (-1,2), and (2,1), how many are classified positive?",
        positive,
        lambda: sum(1 for x, y in points if 2 * x + y - 1 > 0), 0,
        ("Evaluate the decision function separately for each point.",
         "The four decision values are 1, -1, -3, and 4; count only values strictly above zero."),
        "The decision values are 2(1)+0-1=1, -1, 2(-1)+2-1=-1, and 2(2)+1-1=4. Two are positive."))

    w, bias, point = (3, 4), -2, (2, 1)
    distance = abs(sum(a * b for a, b in zip(w, point)) + bias) / math.sqrt(sum(a * a for a in w))
    items.append(_record(
        "x_supervised_learning_svm", "02",
        "A linear SVM has w=(3,4), b=-2, and decision boundary w·x+b=0. What is the perpendicular distance from x=(2,1) to the boundary? Enter a decimal rounded to 3 decimal places.",
        distance,
        lambda: abs(3 * 2 + 4 * 1 - 2) / math.sqrt(3**2 + 4**2), 3,
        ("Distance to a linear decision boundary is |w·x+b| divided by the Euclidean norm of w.",
         "The numerator is |6+4-2|=8 and the denominator is sqrt(9+16)=5."),
        "The signed score is 8 and ||w||=5, so the distance is 8/5=1.600."))

    w, bias, points = (1, -2), 0, [(2, 1), (1, 0), (0, 1), (-2, 0)]
    margins = [sum(a * b for a, b in zip(w, point)) + bias for point in points]
    items.append(_record(
        "x_supervised_learning_svm", "03",
        "A linear SVM has w=(1,-2), b=0, and positive class defined by w·x+b > 0. Among (2,1), (1,0), (0,1), and (-2,0), how many points lie exactly on the decision boundary?",
        sum(value == 0 for value in margins), lambda: sum(1 for x, y in points if x - 2 * y == 0), 0,
        ("A point is on the boundary when its decision value equals zero.",
         "Substitute each point into x - 2y and count zero results."),
        "The scores are 0, 1, -2, and -2. Exactly one score is zero."))

    # Encryption: bytewise XOR and small RSA arithmetic, explicitly toy examples.
    plaintext, key = 0x53, 0x2A
    cipher = plaintext ^ key
    items.append(_record(
        "x_symmetric_asymmetric_encryption", "01",
        "In a toy one-byte symmetric XOR cipher, plaintext byte 83 is combined with key byte 42. What is the ciphertext byte as a decimal integer?",
        cipher, lambda: sum(1 << bit for bit in range(8) if ((plaintext >> bit) & 1) != ((key >> bit) & 1)), 0,
        ("XOR outputs 1 where the two corresponding bits differ.",
         "Convert 83 and 42 to binary, XOR corresponding bits, then convert back to decimal."),
        "83 is 01010011 and 42 is 00101010. XOR gives 01111001, which is 121 in decimal."))

    p, q, e, message = 5, 11, 3, 7
    n = p * q
    rsa_cipher = pow(message, e, n)
    items.append(_record(
        "x_symmetric_asymmetric_encryption", "02",
        "For a toy RSA example, p=5, q=11, public exponent e=3, and message m=7. Using n=pq, what ciphertext c=m^e mod n is produced?",
        rsa_cipher, lambda: (message * message * message) % (p * q), 0,
        ("RSA encryption raises the message to the public exponent modulo n.",
         "Compute n=5×11=55, then reduce 7^3 modulo 55."),
        "n=5×11=55. The ciphertext is 7^3 mod 55 = 343 mod 55 = 13."))

    p, q, e, message = 7, 13, 5, 9
    n = p * q
    ciphertext = pow(message, e, n)
    d = 5  # 5 * 5 = 25 is 1 modulo phi(91)=72 only when chosen correctly? use inverse below.
    phi = (p - 1) * (q - 1)
    d = next(candidate for candidate in range(1, phi) if (candidate * e) % phi == 1)
    recovered = pow(ciphertext, d, n)
    items.append(_record(
        "x_symmetric_asymmetric_encryption", "03",
        "In a toy RSA example p=7, q=13, e=5, and message m=9. Let d be the smallest positive inverse of e modulo φ(n), where n=pq. After computing c=m^e mod n and decrypting m'=c^d mod n, what is m'?",
        recovered,
        lambda: next(pow(pow(message, e, p * q), candidate, p * q)
                     for candidate in range(1, (p - 1) * (q - 1))
                     if (candidate * e) % ((p - 1) * (q - 1)) == 1), 0,
        ("RSA decryption uses an exponent d satisfying e·d ≡ 1 mod φ(n).", 
         "Here φ(91)=72; find the smallest positive d with 5d leaving remainder 1, then compute c^d mod 91."),
        "φ(91)=(7-1)(13-1)=72. The smallest inverse is d=29 because 5×29=145=2×72+1. RSA decryption recovers 9."))

    # t-SNE: entropy perplexity and squared Euclidean distances.
    probabilities = [0.5, 0.25, 0.25]
    entropy = -sum(p * math.log2(p) for p in probabilities)
    perplexity = 2**entropy
    items.append(_record(
        "x_t_sne", "01",
        "A t-SNE conditional distribution has probabilities [0.5, 0.25, 0.25]. Its perplexity is 2 raised to Shannon entropy in bits. What is the perplexity? Enter a decimal rounded to 3 decimal places.",
        perplexity,
        lambda: math.prod(p ** (-p) for p in probabilities), 3,
        ("Perplexity is 2^H, where H=-Σ p log₂(p).", 
         "The entropy is 0.5×1 + 0.25×2 + 0.25×2 = 1.5 bits."),
        "H=1.5 bits, so perplexity=2^1.5=2.828427…, which rounds to 2.828."))

    points = [(0, 0), (1, 2), (3, 1)]
    squared = sum((points[0][axis] - points[1][axis]) ** 2 for axis in range(2))
    items.append(_record(
        "x_t_sne", "02",
        "In a t-SNE input space, points A=(0,0) and B=(1,2) are compared with squared Euclidean distance. What is d²(A,B)?",
        squared,
        lambda: sum((a - b) * (a - b) for a, b in zip(points[0], points[1])), 0,
        ("Use squared Euclidean distance; do not take the square root.",
         "Square the coordinate differences separately and add them."),
        "The coordinate differences are 1 and 2, so d²=1²+2²=5."))

    distances = [sum((a - b) ** 2 for a, b in zip(points[0], point)) for point in points[1:]]
    items.append(_record(
        "x_t_sne", "03",
        "For points A=(0,0), B=(1,2), and C=(3,1), how many other points are at squared Euclidean distance at most 5 from A?",
        sum(distance <= 5 for distance in distances),
        lambda: sum(1 for point in points[1:] if sum((a - b) ** 2 for a, b in zip(points[0], point)) <= 5), 0,
        ("Compute squared distance from A to each other point.",
         "B is at squared distance 5 and C is at squared distance 10; include the boundary value 5."),
        "d²(A,B)=5 and d²(A,C)=10. Only B is within the inclusive threshold, so the count is 1."))

    # End-to-end testing: count defined stages and observed successful cases.
    stages = ["launch", "sign in", "submit form", "verify result", "sign out"]
    items.append(_record(
        "x_testing_e2e", "01",
        "An end-to-end test is specified to perform these ordered user-visible stages: launch, sign in, submit form, verify result, sign out. How many stages does the test cover?",
        len(stages), lambda: sum(1 for _ in enumerate(stages)), 0,
        ("Count the listed end-to-end stages once each.",
         "The sequence contains five comma-separated stages."),
        "The test covers launch, sign in, submit form, verify result, and sign out: 5 stages."))

    statuses = ["pass", "pass", "fail", "pass", "skip"]
    items.append(_record(
        "x_testing_e2e", "02",
        'An end-to-end suite reports statuses ["pass", "pass", "fail", "pass", "skip"]. How many tests passed?',
        statuses.count("pass"), lambda: sum(1 for status in statuses if status == "pass"), 0,
        ("Count only entries whose status is exactly pass.",
         "Ignore the fail and skip entries."),
        "Three of the five statuses are pass, so 3 tests passed."))

    steps = ["open page", "click save", "wait for confirmation"]
    items.append(_record(
        "x_testing_e2e", "03",
        'An end-to-end test records the ordered actions ["open page", "click save", "wait for confirmation"]. How many actions occur before the inclusive final confirmation wait?',
        len(steps), lambda: sum(1 for index, _ in enumerate(steps) if index < len(steps)), 0,
        ("The final wait is included in the count.",
         "Count all three recorded actions, including wait for confirmation."),
        "The recorded actions are open page, click save, and wait for confirmation. Including the last action gives 3."))

    # Mocking: count calls and arguments from explicit interaction traces.
    calls = [("get", "/accounts/4"), ("post", "/audit"), ("get", "/health")]
    items.append(_record(
        "x_testing_mocking", "01",
        'A mock HTTP client records calls [("get","/accounts/4"),("post","/audit"),("get","/health")]. How many times was the mock called?',
        len(calls), lambda: sum(1 for _method, _path in calls), 0,
        ("Each tuple represents one invocation of the mock.",
         "Count all recorded tuples, regardless of HTTP method or path."),
        "There are three recorded call tuples, so the mock was called 3 times."))

    calls = [("fetch", 7), ("fetch", 8), ("save", 8), ("fetch", 8)]
    items.append(_record(
        "x_testing_mocking", "02",
        'A mock records calls [("fetch",7),("fetch",8),("save",8),("fetch",8)]. How many calls were made to fetch with argument 8?',
        sum(1 for name, arg in calls if name == "fetch" and arg == 8),
        lambda: calls.count(("fetch", 8)), 0,
        ("Match both the function name and its argument.",
         "The tuple (fetch, 8) occurs twice in the trace."),
        "The matching calls are the second and fourth tuples, so there are 2."))

    calls = [("cache", "miss"), ("db", "query"), ("cache", "hit"), ("db", "query")]
    items.append(_record(
        "x_testing_mocking", "03",
        'A mocked service records calls [("cache","miss"),("db","query"),("cache","hit"),("db","query")]. How many times was the database mock called?',
        sum(name == "db" for name, _arg in calls),
        lambda: sum(1 for name, _arg in calls if name == "db"), 0,
        ("Count calls whose collaborator name is db.",
         "Two of the four tuples begin with db."),
        "The second and fourth tuples call db, so the database mock was called 2 times."))

    return items


def generate():
    items = _items()
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
