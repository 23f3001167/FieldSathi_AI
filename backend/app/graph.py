import re
import unicodedata
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Step(Strict):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    label: str = Field(min_length=1, max_length=130)
    kind: Literal["text", "note", "image", "document"]
    rule: Literal["serial", "id", "photo", "count", "free", "choice", "number"]
    choices: list[str] = []
    unit: str = ""
    group: str = ""
    required: bool = True
    confirm: bool = False
    ask: str


class Calc(Strict):
    field: str
    factor: float = Field(gt=0, le=100000)
    unit: str


class Spec(Strict):
    code: str = Field(pattern="^[a-z0-9_-]{1,48}$")
    version: int = Field(ge=1)
    title: str
    description: str
    sources: list[str] = Field(min_length=1)
    steps: list[Step] = Field(min_length=1, max_length=60)
    calculation: Calc | None = None
    on_conflict: Literal["retake"]
    escalate: str
    report: Literal["evidence-v1"]

    @model_validator(mode="after")
    def check(self):
        if len({x.id for x in self.steps}) != len(self.steps) or not any(
            x.required for x in self.steps
        ):
            raise ValueError("Unique fields and a required step needed")
        if self.calculation and not any(
            x.id == self.calculation.field and x.rule in ("count", "number")
            for x in self.steps
        ):
            raise ValueError("Unknown numeric field")
        for x in self.steps:
            if x.rule == "choice" and not x.choices:
                raise ValueError("Empty choices")
            if x.rule == "serial" and not x.confirm:
                raise ValueError("Serial confirmation required")
            if x.rule == "photo" and x.kind != "image":
                raise ValueError("Photo requires image")
        return self


def extract(step, text):
    t = unicodedata.normalize("NFKC", text).strip()
    if step.rule == "serial":
        q = t.upper()
        for vocab in (
            "సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది",
            "शून्य एक दो तीन चार पाँच छह सात आठ नौ",
        ):
            for index, word in enumerate(vocab.split()):
                q = q.replace(word, str(index))
        q = q.replace("ఏ ", "A ").replace("ए ", "A ")
        q = "".join(str(unicodedata.decimal(ch)) if ch.isdecimal() else ch for ch in q)
        for i, w in enumerate(
            [
                "ZERO",
                "ONE",
                "TWO",
                "THREE",
                "FOUR",
                "FIVE",
                "SIX",
                "SEVEN",
                "EIGHT",
                "NINE",
            ]
        ):
            q = re.sub(r"\b" + w + r"\b", str(i), q)
        ids = set(
            re.findall(r"(?<![A-Z0-9])([A-Z]{1,4}[- ]?\d(?:[ -]?\d){2,11})(?!\d)", q)
        )
        ids = {re.sub("[ -]", "", v) for v in ids}
        return ids.pop() if len(ids) == 1 else None
    if step.rule == "photo":
        return "Photo received"
    if step.rule == "id":
        return t if re.fullmatch("[a-zA-Z0-9_-]{2,48}", t) else None
    if step.rule == "choice":
        return t if t in step.choices else None
    if step.rule in ("number", "count"):
        unit = "panels" if step.rule == "count" else step.unit
        m = re.fullmatch(
            r"([1-9]\d{0,5}"
            + (r"(?:\.\d{1,3})?" if step.rule == "number" else "")
            + r")\s*"
            + re.escape(unit),
            t,
            re.IGNORECASE,
        )
        return m[1] + " " + unit if m else None
    return t[:1000] or None


class Flow(TypedDict, total=False):
    pack: dict
    events: list
    fields: dict
    conflicts: list
    pending: list
    open: list
    next: str
    readiness: int
    complete: bool
    calculation: str
    route: str


def link(state):
    fields = {
        x["id"]: {**x, "value": None, "reason": "Missing", "confirmed": False}
        for x in state["pack"]["steps"]
    }
    holds = []
    for e in state["events"]:
        if e["action"] == "capture":
            f = fields[e["field"]]
            f.update(
                value=e["value"],
                reason=e["reason"],
                evidence=e["evidence"],
                confirmed=False,
                confidence=e["confidence"],
            )
            if e.get("escalate"):
                holds.append(e["evidence"])
        if e["action"] == "confirm":
            f = fields[e["field"]]
            if f.get("evidence") == e["evidence"]:
                f["confirmed"] = True
        if e["action"] == "resolve":
            holds = []
    return {"fields": fields, "open": holds}


def check(s):
    groups = {}
    pending = []
    bad = []
    total = done = 0
    for f in s["fields"].values():
        if f["group"] and f["value"] and not f["reason"]:
            groups.setdefault(f["group"], set()).add(f["value"])
    for f in s["fields"].values():
        if len(groups.get(f["group"], [])) > 1 and f["value"]:
            bad.append(f["id"])
            f["reason"] = "Conflict: compare originals and replace the incorrect source"
        if not f["reason"] and f["confirm"] and not f["confirmed"]:
            f["reason"] = "Confirm after checking original"
        if f["required"]:
            total += 1
            done += int(not f["reason"])
        if f["reason"] and (f["required"] or f.get("evidence")):
            pending.append(f["id"])
    c = s["pack"].get("calculation")
    result = ""
    if c and not s["fields"][c["field"]]["reason"]:
        result = f"{float(s['fields'][c['field']]['value'].split()[0]) * c['factor']:g} {c['unit']}"
    return {
        "fields": s["fields"],
        "conflicts": bad,
        "pending": pending,
        "readiness": int(done * 100 / total),
        "calculation": result,
        "complete": not pending and not s["open"],
    }


def pause(s):
    if s["open"]:
        return {
            "route": "expert",
            "next": s["pack"]["escalate"] + ". No professional determination.",
        }
    f = s["fields"][(s["conflicts"] or s["pending"])[0]]
    return {
        "route": "clarify",
        "next": f["label"]
        + " — "
        + f["reason"]
        + ". "
        + (f["ask"] if not f["reason"].startswith("Confirm") else ""),
    }


g = StateGraph(Flow)
g.add_node("link", link)
g.add_node("validate", check)
g.add_node("pause", pause)
g.add_node(
    "dossier",
    lambda s: {"route": "review", "next": "Ready for documentation review only"},
)
g.add_edge(START, "link")
g.add_edge("link", "validate")
g.add_conditional_edges("validate", lambda s: "dossier" if s["complete"] else "pause")
for n in ("pause", "dossier"):
    g.add_edge(n, END)
workflow = g.compile()


def assess(pack, events):
    result = workflow.invoke({"pack": pack, "events": events})
    return {k: v for k, v in result.items() if k not in ("events", "pack")}
