"""LLM-only labelling of FOMC statement sentences under ``CODEBOOK.md``.

No human labels are used anywhere (user decision, December 8, 2026).

Design
------
- **Unit.** Each call labels every sentence of one *unique paragraph*. The model
  sees the paragraph but not the statement date (see the codebook's unit section).
  Labels are then mapped back to every occurrence of that paragraph.
- **Prompt.** Instructions plus codebook sections A–E, read from
  ``CODEBOOK.md`` at run time. The prompt hash is stored with every output.
- **Output.** JSON constrained by a strict schema. Positive values in B–E must
  quote verbatim evidence. A quote that is not in the sentence turns that
  dimension into ``span_failure``. It is never repaired.
- **Cache.** Raw responses go to one append-only JSONL file per model, keyed
  by a hash of the full request. Re-running reuses the cache and costs nothing.
- **Budget.** Every run has a dollar cap, computed from reported usage.

API keys come from ``OPENAI_API_KEY`` and ``OPENROUTER_API_KEY`` (or the file
named by ``OPENROUTER_API_KEY_FILE``). They are never logged or written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import threading
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from .sample import load_records, sentence_frame, split_sentences

ROOT = Path(__file__).resolve().parents[2]
CODEBOOK = ROOT / "docs/communication/CODEBOOK.md"
CORPUS = ROOT / "data/communication/fomc_statements/statements.jsonl"
SAMPLE = ROOT / "data/communication/annotations/sample_v0.1_design.csv"
CACHE_DIR = ROOT / "data/communication/llm_labels/cache"
OUT_DIR = ROOT / "results/communication/text"

PROMPT_VERSION = "1.0"

TOPICS = ["current_action", "future_policy", "economic_assessment", "outlook",
          "risks_uncertainty", "balance_sheet", "framework_goals", "other"]
B_TYPES = ["none", "qualitative_direction", "qualitative_duration", "calendar",
           "threshold", "unclear"]
YNU = ["yes", "no", "unclear"]
YNU_NA = ["yes", "no", "unclear", "not_applicable"]
B_DIRS = ["easier", "tighter", "unchanged", "two_sided", "unclear", "not_applicable"]
C_DIRS = ["makeup_of_shortfall", "makeup_of_overshoot", "symmetric", "unclear",
          "not_applicable"]
C_EXPL = ["explicit", "implicit", "not_applicable"]

# Label columns written to the output tables, and which evidence field backs each.
CATEGORICAL = ["b_type", "b_conditional", "b_direction", "c_memory", "c_direction",
               "c_explicitness", "d_mechanism", "e_uncertainty"]
FLAGS = ["future_rate_policy", "b_generic_data_dependence", "c_overshoot_without_history",
         "d_expectations_channel"]
EVIDENCE = {"b_type": "b_evidence", "c_memory": "c_evidence",
            "d_mechanism": "d_evidence", "e_uncertainty": "e_evidence"}
NEGATIVE = {"b_type": {"none", "unclear"}, "c_memory": {"no", "unclear"},
            "d_mechanism": {"no", "unclear"}, "e_uncertainty": {"no", "unclear"}}


def _enum(values: list[str]) -> dict:
    return {"type": "string", "enum": values}


SENTENCE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "index": {"type": "integer"},
        "topics": {"type": "array", "items": _enum(TOPICS)},
        "future_rate_policy": {"type": "boolean"},
        "b_type": _enum(B_TYPES),
        "b_conditional": _enum(YNU_NA),
        "b_generic_data_dependence": {"type": "boolean"},
        "b_direction": _enum(B_DIRS),
        "b_evidence": {"type": "string"},
        "c_memory": _enum(YNU),
        "c_direction": _enum(C_DIRS),
        "c_explicitness": _enum(C_EXPL),
        "c_overshoot_without_history": {"type": "boolean"},
        "c_evidence": {"type": "string"},
        "d_mechanism": _enum(YNU),
        "d_expectations_channel": {"type": "boolean"},
        "d_evidence": {"type": "string"},
        "e_uncertainty": _enum(YNU),
        "e_evidence": {"type": "string"},
        "rule_ids": {"type": "array", "items": {"type": "string"}},
    },
}
SENTENCE_SCHEMA["required"] = list(SENTENCE_SCHEMA["properties"])
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"sentences": {"type": "array", "items": SENTENCE_SCHEMA}},
    "required": ["sentences"],
}

INSTRUCTIONS = """\
You label sentences from U.S. Federal Open Market Committee (FOMC) post-meeting \
statements. Apply the codebook below exactly. Label what the text says, not what \
you know about the period, the Committee's later actions, or market reactions. \
You are not told the statement date; do not try to infer it.

Output one object per listed sentence, in order, with "index" equal to the \
sentence number. Use the whole paragraph as context, but label each sentence on \
its own content.

Field rules:
- topics: dimension A (multi-select).
- future_rate_policy: true only if the sentence is about future settings of the \
policy (federal funds) rate. Balance-sheet-only guidance is false.
- If future_rate_policy is false: b_type = "none", b_conditional = \
"not_applicable", b_direction = "not_applicable", b_generic_data_dependence = false.
- If future_rate_policy is true: b_type is one of the B-types (use "none" only if \
the sentence concerns the future rate but gives no guidance about its path); \
b_conditional is "yes"/"no"/"unclear" per rule B1; b_direction per dimension B.
- c_memory per dimension C. If c_memory is not "yes": c_direction = \
"not_applicable" and c_explicitness = "not_applicable". \
c_overshoot_without_history is rule C2's flag.
- d_mechanism per dimension D; d_expectations_channel is rule D2's flag.
- e_uncertainty per dimension E.
- Evidence: for b_type other than "none"/"unclear", for c_memory = "yes", for \
d_mechanism = "yes" and for e_uncertainty = "yes", copy the shortest span of the \
SENTENCE (not the rest of the paragraph) that justifies the label, character for \
character. Otherwise use "".
- rule_ids: codebook rule IDs you applied (for example "A1", "B1", "C2", "D2"); \
may be empty.
- Use "unclear" instead of guessing.

CODEBOOK
"""


def codebook_excerpt(path: Path = CODEBOOK) -> str:
    """Codebook text from 'Unit of analysis' up to (not including) section F."""
    text = path.read_text()
    start = text.index("## Unit of analysis")
    end = text.index("### F.")
    return text[start:end].strip()


def system_prompt() -> str:
    return INSTRUCTIONS + "\n" + codebook_excerpt()


def user_prompt(paragraph: str, sentences: list[str]) -> str:
    listed = "\n".join(f"[{i}] {s}" for i, s in enumerate(sentences))
    return f"PARAGRAPH:\n{paragraph}\n\nSENTENCES TO LABEL:\n{listed}"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


# --------------------------------------------------------------------------- models


@dataclass(frozen=True)
class ModelSpec:
    name: str
    provider: str  # "openai" | "openrouter"
    model_id: str
    params: dict = field(default_factory=dict)
    price_in: float = 0.0  # dollars per million input tokens
    price_out: float = 0.0  # dollars per million output tokens
    price_cached: float | None = None


MODELS: dict[str, ModelSpec] = {
    # Primary labeller.
    "gpt54": ModelSpec("gpt54", "openai", "gpt-5.4-2026-03-05",
                       {"reasoning_effort": "low", "seed": 20261208}, 1.25, 7.5, 0.125),
    # Comparators from three other providers, via OpenRouter.
    "sonnet55": ModelSpec("sonnet55", "openrouter", "anthropic/claude-sonnet-5.5",
                          {}, 2.0, 10.0),
    "gemini38f": ModelSpec("gemini38f", "openrouter", "google/gemini-3.8-flash",
                           {"temperature": 0, "seed": 20261208}, 0.38, 1.88),
    "dsv41f": ModelSpec("dsv41f", "openrouter", "deepseek/deepseek-v4.1-flash",
                        {"temperature": 0}, 0.05, 0.2),
}
PRIMARY = "gpt54"
COMPARATORS = ["sonnet55", "gemini38f", "dsv41f"]


def _api_key(provider: str) -> str:
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY", "")
    else:
        key = os.environ.get("OPENROUTER_API_KEY", "")
        if not key:
            f = os.environ.get("OPENROUTER_API_KEY_FILE",
                               str(Path.home() / ".config/cs2680/openrouter-api-key"))
            if Path(f).exists():
                key = Path(f).read_text().strip()
    if not key:
        raise RuntimeError(f"no API key for provider {provider!r}")
    return key


BASE_URL = {"openai": "https://api.openai.com/v1",
            "openrouter": "https://openrouter.ai/api/v1"}


def request_body(spec: ModelSpec, system: str, user: str, schema: dict = SCHEMA,
                 schema_name: str = "fomc_sentence_labels") -> dict:
    body: dict[str, Any] = {
        "model": spec.model_id,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": schema_name, "strict": True,
                                            "schema": schema}},
        **spec.params,
    }
    if spec.provider == "openrouter":
        body["provider"] = {"require_parameters": True}
        body["usage"] = {"include": True}
    return body


def cost_of(spec: ModelSpec, usage: dict) -> float:
    if "cost" in usage and usage["cost"] is not None:
        return float(usage["cost"])
    pin = int(usage.get("prompt_tokens", 0))
    cached = int((usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0)
    pout = int(usage.get("completion_tokens", 0))
    pc = spec.price_cached if spec.price_cached is not None else spec.price_in
    return ((pin - cached) * spec.price_in + cached * pc + pout * spec.price_out) / 1e6


class BudgetExceeded(RuntimeError):
    pass


class Client:
    """Cached, budgeted chat-completions client for one model."""

    def __init__(self, spec: ModelSpec, budget: float = 15.0, cache_dir: Path = CACHE_DIR,
                 offline: bool = False):
        self.spec = spec
        self.budget = budget
        self.offline = offline
        self.spent = 0.0
        self.calls = 0
        self.lock = threading.Lock()
        cache_dir.mkdir(parents=True, exist_ok=True)
        self.path = cache_dir / f"{spec.name}.jsonl"
        self.cache: dict[str, dict] = {}
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                if line.strip():
                    rec = json.loads(line)
                    self.cache[rec["key"]] = rec

    def key(self, body: dict, variant: str) -> str:
        return sha(json.dumps({"body": body, "variant": variant}, sort_keys=True))

    def complete(self, body: dict, variant: str = "", meta: dict | None = None) -> dict:
        k = self.key(body, variant)
        if k in self.cache:
            return self.cache[k]
        if self.offline:
            raise KeyError("not cached and offline")
        with self.lock:
            if self.spent >= self.budget:
                raise BudgetExceeded(f"{self.spec.name}: spent ${self.spent:.2f}")
        url = BASE_URL[self.spec.provider] + "/chat/completions"
        headers = {"Authorization": f"Bearer {_api_key(self.spec.provider)}",
                   "Content-Type": "application/json"}
        last = None
        for attempt in range(6):
            try:
                r = requests.post(url, headers=headers, json=body, timeout=300)
                if r.status_code == 200:
                    data = r.json()
                    if data.get("choices"):
                        break
                    last = f"no choices: {str(data)[:300]}"
                else:
                    last = f"HTTP {r.status_code}: {r.text[:300]}"
                    if r.status_code in (400, 401, 403, 404):
                        raise RuntimeError(last)
            except requests.RequestException as exc:  # network
                last = repr(exc)
            time.sleep(min(60, 2 ** attempt * 2))
        else:
            raise RuntimeError(f"{self.spec.name} failed: {last}")
        usage = data.get("usage") or {}
        c = cost_of(self.spec, usage)
        rec = {
            "key": k, "model": self.spec.name, "model_id": self.spec.model_id,
            "served_model": data.get("model"), "provider": data.get("provider"),
            "variant": variant, "params": self.spec.params, "meta": meta or {},
            "system_sha": sha(body["messages"][0]["content"]),
            "user_sha": sha(body["messages"][1]["content"]),
            "content": data["choices"][0]["message"].get("content"),
            "finish_reason": data["choices"][0].get("finish_reason"),
            "usage": usage, "cost": c, "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        with self.lock:
            self.spent += c
            self.calls += 1
            with self.path.open("a") as fh:
                fh.write(json.dumps(rec) + "\n")
            self.cache[k] = rec
        return rec


# --------------------------------------------------------------------------- parsing


def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"')
    s = s.replace("”", '"').replace("—", "--").replace("–", "-")
    return re.sub(r"\s+", " ", s).strip()


def span_offsets(sentence: str, quote: str) -> tuple[int, int] | None:
    """Offsets of ``quote`` in ``sentence`` after whitespace/quote normalisation."""
    if not quote.strip():
        return None
    ns, nq = _norm(sentence), _norm(quote)
    i = ns.find(nq)
    if i < 0:
        i = ns.lower().find(nq.lower())
        if i < 0:
            return None
    return i, i + len(nq)


def parse_response(content: str | None, sentences: list[str]) -> list[dict]:
    """Validate one response. Returns one row per sentence (``status`` column)."""
    rows = []
    try:
        items = json.loads(content or "")["sentences"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return [{"index": i, "status": "parse_failure"} for i in range(len(sentences))]
    by_index = {}
    for it in items:
        if isinstance(it, dict) and isinstance(it.get("index"), int):
            by_index.setdefault(it["index"], it)
    for i, sent in enumerate(sentences):
        it = by_index.get(i)
        if it is None:
            rows.append({"index": i, "status": "missing"})
            continue
        row: dict[str, Any] = {"index": i, "status": "ok"}
        row["topics"] = "|".join(sorted(set(it["topics"])))
        for c in CATEGORICAL + FLAGS:
            row[c] = it[c]
        for dim, ev in EVIDENCE.items():
            quote = it[ev]
            row[ev] = quote
            if it[dim] in NEGATIVE[dim]:
                continue
            off = span_offsets(sent, quote)
            if off is None:
                row[dim] = "span_failure"
            else:
                row[ev + "_start"], row[ev + "_end"] = off
        row["rule_ids"] = "|".join(it["rule_ids"])
        rows.append(row)
    return rows


# --------------------------------------------------------------------------- running


def paragraph_units(frame: pd.DataFrame) -> list[tuple[str, list[str]]]:
    """Unique paragraphs (in corpus order) with their sentence lists."""
    seen: dict[str, list[str]] = {}
    for para in frame.sort_values(["date", "paragraph_index"])["paragraph"]:
        if para not in seen:
            seen[para] = split_sentences(para)
    return list(seen.items())


def label_paragraphs(units: Iterable[tuple[str, list[str]]], client: Client,
                     variant: str = "", workers: int = 8,
                     system: str | None = None) -> pd.DataFrame:
    """Label paragraphs; return one row per (paragraph, sentence index)."""
    system = system if system is not None else system_prompt()
    units = list(units)
    out: list[dict] = []

    def one(para: str, sents: list[str]) -> list[dict]:
        body = request_body(client.spec, system, user_prompt(para, sents))
        rec = client.complete(body, variant, meta={"paragraph_sha": sha(para)})
        rows = parse_response(rec["content"], sents)
        for r in rows:
            r.update(paragraph=para, sentence=sents[r["index"]], model=client.spec.name,
                     variant=variant, cost=rec["cost"] / max(1, len(sents)))
        return rows

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(one, p, s): p for p, s in units}
        for f in as_completed(futs):
            try:
                out.extend(f.result())
            except BudgetExceeded:
                raise
            except Exception as exc:  # record and continue
                para = futs[f]
                sents = split_sentences(para)
                out.extend({"index": i, "status": f"error: {exc!s:.200}", "paragraph": para,
                            "sentence": s, "model": client.spec.name, "variant": variant}
                           for i, s in enumerate(sents))
    return pd.DataFrame(out)


def corpus_frame() -> pd.DataFrame:
    return sentence_frame(load_records(CORPUS))


def to_instances(frame: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Map paragraph-level labels back to every sentence occurrence."""
    lab = labels.rename(columns={"index": "sentence_index"}).drop(columns=["sentence"])
    keep = ["sentence_id", "statement_id", "date", "era", "paragraph_index",
            "sentence_index", "paragraph", "sentence", "group_id"]
    return frame[keep].merge(lab, on=["paragraph", "sentence_index"], how="left")


def run(model: str, scope: str, budget: float, limit: int | None = None,
        variant: str = "", workers: int = 8) -> pd.DataFrame:
    frame = corpus_frame()
    if scope == "sample":
        paras = set(pd.read_csv(SAMPLE)["paragraph"])
        frame = frame[frame["paragraph"].isin(paras)]
    units = paragraph_units(frame)
    if limit:
        units = units[:limit]
    client = Client(MODELS[model], budget=budget)
    labels = label_paragraphs(units, client, variant=variant, workers=workers)
    inst = to_instances(frame[frame["paragraph"].isin({p for p, _ in units})], labels)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tag = f"{model}_{scope}" + (f"_{variant}" if variant else "") + (f"_n{limit}" if limit else "")
    inst.drop(columns=["paragraph"]).to_csv(OUT_DIR / f"labels_{tag}.csv", index=False)
    print(f"{model} {scope}{' ' + variant if variant else ''}: {len(units)} paragraphs, "
          f"{client.calls} new calls, ${client.spent:.3f} new spend, "
          f"status {inst['status'].value_counts().to_dict()}")
    return inst


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", nargs="+", choices=list(MODELS))
    ap.add_argument("--scope", choices=["sample", "corpus"], default="sample")
    ap.add_argument("--budget", type=float, default=15.0, help="dollar cap per model")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--variant", default="")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    print(f"prompt v{PROMPT_VERSION} system sha {sha(system_prompt())[:12]}")
    for m in a.models:
        run(m, a.scope, a.budget, a.limit, a.variant, a.workers)


if __name__ == "__main__":
    main()
