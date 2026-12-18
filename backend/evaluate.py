"""Local synthetic benchmark. Never treat generator voices as people."""

import json
import time
from pathlib import Path

from backend.app.graph import Spec, assess, extract
from backend.app.media import hear

p = Path("data/synthetic_samples")
pack = Spec.model_validate_json(
    Path("taskpacks/demo/solar.json").read_text(encoding="utf8")
)
rows = []
for f, l in [
    ("english", "en"),
    ("telugu", "te"),
    ("hindi", "hi"),
    ("te_mix", "te"),
    ("hi_mix", "hi"),
    ("noise", "en"),
]:
    start = time.perf_counter()
    text, language = hear((p / (f + ".wav")).read_bytes(), l)
    rows.append(
        {
            "fixture": f,
            "language": language,
            "text": text,
            "seconds": round(time.perf_counter() - start, 3),
            "correct": extract(pack.steps[1], text) == "A102",
        }
    )
stats = {
    "manual completeness proxy": [0, 0, 0],
    "last value proxy": [0, 0, 0],
    "FieldSathi": [0, 0, 0],
}
for a, b, c in [
    ("A102", "A102", "A102"),
    ("A102", "A120", "A102"),
    ("A102", "A102", "A120"),
    ("A102", "A120", "A120"),
    ("A102", "A102", None),
]:
    items = [
        {
            "field": x.id,
            "value": y,
            "evidence": x.id,
            "action": "capture",
            "reason": "",
            "confidence": "unscored",
        }
        for x, y in zip(pack.steps[1:4], [a, b, c])
        if y
    ]
    truth = len({a, b, c} - {None}) > 1
    for k, alarm in zip(
        stats, [False, False, bool(assess(pack.model_dump(), items)["conflicts"])]
    ):
        if alarm or truth:
            stats[k][0 if alarm and truth else (1 if alarm else 2)] += 1
result = {"syntheticSpeech": rows, "counts_TP_FP_FN": stats}
Path("docs").mkdir(exist_ok=True)
Path("docs/results.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
)
print(result)
