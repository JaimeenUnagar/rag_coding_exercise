"""
Phase 9 — Evaluation
Runs the golden dataset against the live API and measures:
  - Answer rate        : % of queries that returned an answer (not fallback)
  - Fallback accuracy  : % of "should fallback" queries that correctly returned no data
  - Keyword hit rate   : % of answers containing at least one expected keyword
  - Card mention rate  : % of answers mentioning at least one expected card name
  - P50 / P95 latency  : end-to-end response time in ms

Usage:
    python evaluation/run_eval.py
    python evaluation/run_eval.py --dataset evaluation/golden_dataset.json --api http://localhost:8000
"""

import argparse
import json
import time
from pathlib import Path

import httpx

# ── Card id → display name mapping built from manifest ───────────────────────
MANIFEST_PATH = Path(__file__).parent.parent / "data" / "manifest.json"
_manifest = json.loads(MANIFEST_PATH.read_text())
CARD_NAMES: dict[str, str] = {c["card_id"]: c["card_name"].lower() for c in _manifest}


def _query(api_url: str, query: str) -> dict:
    """Call the streaming endpoint and collect the done payload."""
    result = {
        "answer": "",
        "citations": [],
        "latency_ms": {},
        "retrieved_chunks": 0,
        "no_data": False,
        "error": None,
    }
    start = time.monotonic()

    with httpx.stream(
        "POST",
        f"{api_url}/api/v1/query/stream",
        json={"query": query},
        timeout=60,
        headers={"Accept": "text/event-stream"},
    ) as r:
        r.raise_for_status()
        buffer = ""
        for chunk in r.iter_text():
            buffer += chunk
            parts = buffer.split("\n\n")
            buffer = parts.pop()
            for part in parts:
                lines = part.strip().split("\n")
                event_type, data_line = "message", ""
                for line in lines:
                    if line.startswith("event: "):
                        event_type = line[7:].strip()
                    elif line.startswith("data: "):
                        data_line = line[6:].strip()
                if not data_line:
                    continue
                payload = json.loads(data_line)
                if event_type == "done":
                    result["answer"] = payload.get("answer", "")
                    result["citations"] = payload.get("citations", [])
                    result["latency_ms"] = payload.get("latency_ms", {})
                    result["retrieved_chunks"] = payload.get("retrieved_chunks", 0)
                    result["no_data"] = result["answer"] == "__no_data__"
                elif event_type == "error":
                    result["error"] = payload.get("message")

    result["wall_ms"] = int((time.monotonic() - start) * 1000)
    return result


def _keyword_hit(answer: str, keywords: list[str]) -> bool:
    answer_lower = answer.lower()
    return any(kw.lower() in answer_lower for kw in keywords)


def _card_mention(answer: str, card_ids: list[str]) -> bool:
    answer_lower = answer.lower()
    return any(CARD_NAMES.get(cid, "") in answer_lower for cid in card_ids)


def run(dataset_path: str, api_url: str) -> None:
    dataset = json.loads(Path(dataset_path).read_text())
    results = []
    latencies = []

    print(f"\nRunning {len(dataset)} questions against {api_url}\n")
    print(f"{'ID':<6} {'Category':<20} {'Answer?':<9} {'KW Hit':<8} {'Card':<8} {'ms':<6}  Query")
    print("─" * 100)

    for item in dataset:
        qid = item["id"]
        query = item["query"]
        expected_cards = item.get("expected_cards", [])
        expected_keywords = item.get("expected_keywords", [])
        expect_no_data = item.get("expect_no_data", False)

        try:
            res = _query(api_url, query)
        except Exception as e:
            print(f"{qid:<6} ERROR: {e}")
            results.append({**item, "error": str(e)})
            continue

        answer = res["answer"]
        no_data = res["no_data"]
        wall_ms = res["wall_ms"]
        latencies.append(wall_ms)

        answered = not no_data and not res["error"]
        kw_hit = (
            _keyword_hit(answer, expected_keywords)
            if (answered and expected_keywords)
            else (not expected_keywords)
        )
        card_hit = (
            _card_mention(answer, expected_cards)
            if (answered and expected_cards)
            else (not expected_cards)
        )
        fallback_correct = (expect_no_data and no_data) or (not expect_no_data)

        row = {
            **item,
            "answered": answered,
            "no_data": no_data,
            "keyword_hit": kw_hit,
            "card_mention": card_hit,
            "fallback_correct": fallback_correct,
            "wall_ms": wall_ms,
            "answer_snippet": answer[:120].replace("\n", " "),
        }
        results.append(row)

        ans_flag = "✓" if answered else ("∅ fallback" if no_data else "✗ err")
        kw_flag = "✓" if kw_hit else ("—" if not expected_keywords else "✗")
        card_flag = "✓" if card_hit else ("—" if not expected_cards else "✗")
        print(
            f"{qid:<6} {item['category']:<20} {ans_flag:<9} {kw_flag:<8} {card_flag:<8} {wall_ms:<6}  {query[:55]}"
        )

    # ── Aggregate metrics ─────────────────────────────────────────────────────
    total = len(results)
    answered_q = [r for r in results if r.get("answered")]
    fallback_q = [r for r in results if r.get("expect_no_data")]
    kw_applicable = [r for r in answered_q if r.get("expected_keywords")]
    card_applicable = [r for r in answered_q if r.get("expected_cards")]

    answer_rate = len(answered_q) / total
    fallback_acc = (
        (sum(1 for r in fallback_q if r.get("fallback_correct")) / len(fallback_q))
        if fallback_q
        else 1.0
    )
    kw_rate = (
        (sum(1 for r in kw_applicable if r.get("keyword_hit")) / len(kw_applicable))
        if kw_applicable
        else 1.0
    )
    card_rate = (
        (sum(1 for r in card_applicable if r.get("card_mention")) / len(card_applicable))
        if card_applicable
        else 1.0
    )

    latencies_sorted = sorted(latencies)
    p50 = latencies_sorted[len(latencies_sorted) // 2]
    p95 = latencies_sorted[int(len(latencies_sorted) * 0.95)]

    metrics = {
        "total_questions": total,
        "answer_rate": round(answer_rate, 3),
        "fallback_accuracy": round(fallback_acc, 3),
        "keyword_hit_rate": round(kw_rate, 3),
        "card_mention_rate": round(card_rate, 3),
        "latency_p50_ms": p50,
        "latency_p95_ms": p95,
    }

    targets = {
        "answer_rate": 0.85,
        "fallback_accuracy": 1.0,
        "keyword_hit_rate": 0.80,
        "card_mention_rate": 0.75,
        "latency_p95_ms": 8000,
    }

    print("\n" + "─" * 60)
    print("METRICS")
    print("─" * 60)
    for k, v in metrics.items():
        target = targets.get(k)
        if target is not None:
            pct = f"{v * 100:.1f}%" if isinstance(v, float) else f"{v}ms"
            tgt = f"{target * 100:.0f}%" if isinstance(target, float) else f"{target}ms"
            passed = (v >= target) if isinstance(v, float) else (v <= target)
            flag = "✓" if passed else "✗"
            print(f"  {flag} {k:<30} {pct:<12} (target: {tgt})")
        else:
            print(f"    {k:<30} {v}")
    print("─" * 60)

    # ── Write outputs ─────────────────────────────────────────────────────────
    out_dir = Path(__file__).parent / "results"
    out_dir.mkdir(exist_ok=True)

    metrics_file = out_dir / "metrics.json"
    metrics_file.write_text(json.dumps({"metrics": metrics, "per_question": results}, indent=2))
    print(f"\nFull results → {metrics_file}")

    report_lines = [
        "# Evaluation Report\n",
        "## Summary\n",
        "| Metric | Value | Target | Pass |\n|--------|-------|--------|------|\n",
    ]
    for k, v in metrics.items():
        target = targets.get(k)
        if target is not None:
            pct = f"{v * 100:.1f}%" if isinstance(v, float) else f"{v}ms"
            tgt = f"{target * 100:.0f}%" if isinstance(target, float) else f"{target}ms"
            passed = (v >= target) if isinstance(v, float) else (v <= target)
            report_lines.append(f"| {k} | {pct} | {tgt} | {'✓' if passed else '✗'} |\n")

    report_lines += [
        "\n## Per-Question Results\n",
        "| ID | Category | Answered | KW Hit | Card Mention | ms |\n|-----|----------|----------|--------|--------------|----|\n",
    ]
    for r in results:
        if "error" in r and r["error"]:
            report_lines.append(f"| {r['id']} | {r['category']} | error | — | — | — |\n")
        else:
            report_lines.append(
                f"| {r['id']} | {r['category']} | {'✓' if r.get('answered') else '∅'} "
                f"| {'✓' if r.get('keyword_hit') else '—' if not r.get('expected_keywords') else '✗'} "
                f"| {'✓' if r.get('card_mention') else '—' if not r.get('expected_cards') else '✗'} "
                f"| {r.get('wall_ms', '—')} |\n"
            )

    report_file = out_dir / "report.md"
    report_file.write_text("".join(report_lines))
    print(f"Report       → {report_file}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="evaluation/golden_dataset.json")
    parser.add_argument("--api", default="http://localhost:8000")
    args = parser.parse_args()
    run(args.dataset, args.api)
