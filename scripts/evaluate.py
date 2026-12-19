"""Measure grouping accuracy against labelled-sample.txt."""

from collections import defaultdict
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from categoriser.grouping import Fingerprint, extract_fingerprint, is_fuzzy_match
from categoriser.parser import InvalidReport, iter_reports


def _read_labels(path: Path) -> dict[str, str]:
    labels: dict[str, str] = {}
    cur_id = None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line.startswith("=== report ") and line.endswith(" ==="):
                cur_id = line[len("=== report ") : -len(" ===")].strip()
            elif cur_id and line.startswith("issue_id:"):
                labels[cur_id] = line.split(":", 1)[1].strip()
    return labels


def evaluate(path: Path) -> None:
    labels = _read_labels(path)
    sig_to_pred: dict[str, str] = {}
    pred_meta: dict[str, tuple[str, str, tuple[str, ...], tuple[str, ...]]] = {}
    by_exc: dict[str, list[str]] = defaultdict(list)

    pairs: list[tuple[str, str, str]] = []
    next_id = 1

    for item in iter_reports(path):
        if isinstance(item, InvalidReport):
            continue
        true_id = labels.get(item.report_id)
        if not true_id:
            continue

        fp: Fingerprint = extract_fingerprint(item.trace)
        pred_id = sig_to_pred.get(fp.exact_key)
        if pred_id is None:
            for cand_id in by_exc[fp.root_exc]:
                exc, msg, frames, fallback = pred_meta[cand_id]
                if is_fuzzy_match(fp, exc, msg, frames, fallback):
                    pred_id = cand_id
                    sig_to_pred[fp.exact_key] = cand_id
                    break
        if pred_id is None:
            pred_id = f"P-{next_id:03d}"
            next_id += 1
            sig_to_pred[fp.exact_key] = pred_id
            pred_meta[pred_id] = (fp.root_exc, fp.norm_message, fp.app_frames, fp.fallback_frames)
            by_exc[fp.root_exc].append(pred_id)

        pairs.append((item.report_id, true_id, pred_id))

    # Pairwise precision / recall / F1
    by_true: dict[str, list[str]] = defaultdict(list)
    by_pred: dict[str, list[str]] = defaultdict(list)
    joint: dict[tuple[str, str], int] = defaultdict(int)
    for _, t, p in pairs:
        by_true[t].append(p)
        by_pred[p].append(t)
        joint[(t, p)] += 1

    tp = sum(comb(c, 2) for c in joint.values() if c >= 2)
    true_pairs = sum(comb(len(v), 2) for v in by_true.values() if len(v) >= 2)
    pred_pairs = sum(comb(len(v), 2) for v in by_pred.values() if len(v) >= 2)

    precision = tp / pred_pairs if pred_pairs else 1.0
    recall = tp / true_pairs if true_pairs else 1.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    print(f"Reports evaluated : {len(pairs)}")
    print(f"True issues       : {len(by_true)}")
    print(f"Predicted issues  : {len(by_pred)}")
    print(f"Pairwise precision: {precision:.4f}")
    print(f"Pairwise recall   : {recall:.4f}")
    print(f"Pairwise F1       : {f1:.4f}")

    splits = {t: sorted(set(ps)) for t, ps in by_true.items() if len(set(ps)) > 1}
    merges = {p: sorted(set(ts)) for p, ts in by_pred.items() if len(set(ts)) > 1}

    print(f"\nSplits ({len(splits)}):")
    for t, ps in sorted(splits.items()):
        print(f"  {t} -> {ps}")

    print(f"\nMerges ({len(merges)}):")
    for p, ts in sorted(merges.items()):
        print(f"  {p} <- {ts}  (meta={pred_meta[p][0]} | {pred_meta[p][2][:2]})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scripts/evaluate.py <path-to-labelled-sample.txt>")
        sys.exit(1)
    evaluate(Path(sys.argv[1]))
