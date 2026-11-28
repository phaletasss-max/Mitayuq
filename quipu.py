"""Rank archaeological quipus against the local Huánuco reconstruction."""
import argparse
import csv
from contextlib import closing
from dataclasses import dataclass
from itertools import pairwise
import json
import hashlib
import math
from pathlib import Path
import random
import sqlite3
from statistics import mean

ROOT = Path(__file__).resolve().parent
WEIGHTS = {"posición": 0.45, "valor": 0.35, "color": 0.20}
MATCH_THRESHOLD = 0.8
GROUP_THRESHOLD = 0.5
GROUPS = ((1, 2), (3, 6), (7, 12), (13, 21), (22, 24), (25, 25), (26, 26))


@dataclass(frozen=True)
class Cord:
    order: int | None
    value: int | None
    color: str | None


def read_cords(path):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as source:
            return organize(csv.DictReader(source))
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return organize(db.execute("SELECT * FROM cord"))


def organize(rows):
    records = {}
    for source in rows:
        row = dict(source)
        if int(row.get("okr_level", 1)) != 1:
            continue
        record = (row["quipu_id"], row.get("record_index") or row.get("okr_id"))
        ordered, unordered = records.setdefault(record, ({}, []))
        order = row["recorded_order"]
        value = row["total_value"]
        color = (row["color_pattern"] or "").strip()
        value = int(value) if row.get("value_status", "available") == "available" and value not in (None, "") else None
        color = color if row.get("color_status", "complete") == "complete" and color else None
        if order in (None, ""):
            unordered.append(Cord(None, value, color))
            continue
        order = int(order)
        ordered.setdefault(order, []).append(Cord(order, value, color))
    return {
        (key[0], int(key[1]) if str(key[1]).isdigit() else key[1]): (
            [bucket[0] for _, bucket in sorted(ordered.items()) if len(bucket) == 1],
            unordered + [Cord(None, cord.value, cord.color)
                         for bucket in ordered.values() if len(bucket) > 1 for cord in bucket],
        )
        for key, (ordered, unordered) in records.items()
    }


def normalized_values(cords):
    known = [cord.value for cord in cords if cord.value is not None]
    scale = mean(abs(value) for value in known) if known else 0
    return [None if cord.value is None else cord.value / scale if scale else 0 for cord in cords]


def compare(model, candidate, evidence=False, total_cords=None, *,
            weights=WEIGHTS, match_threshold=MATCH_THRESHOLD):
    # Compare normalized positions using unique, evenly spaced indices.
    count = min(len(model), len(candidate))
    if count < 2:
        return None
    coverage = count / max(len(model), total_cords or len(candidate))
    pairs = [
        (round(i * (len(model) - 1) / (count - 1)),
         round(i * (len(candidate) - 1) / (count - 1)))
        for i in range(count)
    ]
    reference_values = normalized_values(model)
    values = normalized_values(candidate)
    numeric = []
    matches = []
    for i, j in pairs:
        a, b = reference_values[i], values[j]
        if a is None or b is None:
            continue
        denominator = abs(a) + abs(b)
        similarity = 1 - abs(a - b) / denominator if denominator else 1
        numeric.append(similarity)
        if evidence and similarity >= match_threshold:
            matches.append([model[i].order, candidate[j].order])

    # Compare the placement of color repetitions and transitions without
    # assuming that the same codes denote the same hues across sources.
    def transitions(cords):
        return [
            None if a.color is None or b.color is None else a.color == b.color
            for a, b in pairwise(cords)
        ]

    reference_colors = transitions(model)
    candidate_colors = transitions(candidate)
    chromatic = []
    for index in range(count - 1):
        fraction = (index + 0.5) / (count - 1)
        a = reference_colors[int(fraction * len(reference_colors))]
        b = candidate_colors[int(fraction * len(candidate_colors))]
        if a is not None and b is not None:
            chromatic.append(a == b)

    components = {
        "posición": coverage,
        "valor": coverage * sum(numeric) / count,
        "color": coverage * sum(chromatic) / (count - 1),
    }
    score = sum(components[key] * weight for key, weight in weights.items())
    return {
        "score": score, "components": components, "pairs": count,
        "numeric_pairs": len(numeric), "color_pairs": len(chromatic), "matches": matches,
    }




def rank(model, records, permutations, seed, *, weights=WEIGHTS,
         match_threshold=MATCH_THRESHOLD, statistics=None):
    rng = random.Random(seed)
    results = []
    for key, (cords, unordered) in sorted(records.items(), key=lambda item: (item[0][0], str(item[0][1]))):
        total = len(cords) + len(unordered)
        observed = compare(model, cords, evidence=True, total_cords=total,
                           weights=weights, match_threshold=match_threshold)
        if observed is None or not (observed["numeric_pairs"] or observed["color_pairs"]):
            continue
        null = []
        if permutations:
            shuffled = cords.copy()
            for _ in range(permutations):
                rng.shuffle(shuffled)
                null.append(compare(model, shuffled, total_cords=total, weights=weights)["score"])
        observed.update(
            quipu=key[0], record=key[1], null=null,
            effect=observed["score"] - mean(null) if null else None,
            p=(1 + sum(score >= observed["score"] for score in null)) / (len(null) + 1) if null else None,
            cords=[vars(cord) for cord in cords + unordered],
        )
        results.append(observed)

    # Adjust over all tested records, before selecting one record per quipu.
    previous = 1
    by_p = sorted((result for result in results if result["p"] is not None), key=lambda result: result["p"])
    for index, result in reversed(list(enumerate(by_p, start=1))):
        previous = min(previous, result["p"] * len(by_p) / index)
        result["q"] = previous

    if statistics is not None:
        statistics["significant"] = sum(row["q"] <= 0.05 for row in by_p) if permutations else None

    best = {}
    for result in sorted(results, key=lambda row: (-row["score"], row["quipu"], str(row["record"]))):
        best.setdefault(result["quipu"], result)
    return list(best.values()), len(results)


def render(report):
    data = json.dumps(report, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    template = (ROOT / "demo.html").read_text(encoding="utf-8")
    return template.replace("__QUIPU_REPORT__", data)



def write_combined_db(model, corpus, destination):
    """Build a canonical SQLite snapshot from a Medium or Large source."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    source_uri = corpus.resolve().as_uri() + "?mode=ro"
    model_uri = model.resolve().as_uri() + "?mode=ro"
    target_uri = destination.resolve().as_uri() + "?mode=rwc"
    destination.touch(exist_ok=False)
    try:
        with (closing(sqlite3.connect(source_uri, uri=True)) as source,
              closing(sqlite3.connect(target_uri, uri=True)) as target, target):
            source.backup(target)
            target.execute("PRAGMA foreign_keys = ON")
            target.execute("ATTACH DATABASE ? AS model", (model_uri,))
            for table in ("quipu", "cord"):
                columns = ", ".join(
                    '"' + row[1].replace('"', '""') + '"'
                    for row in target.execute(f"PRAGMA model.table_info({table})")
                )
                target.execute(f"INSERT INTO main.{table} ({columns}) SELECT {columns} FROM model.{table}")
            view_sql, = target.execute(
                "SELECT sql FROM model.sqlite_master WHERE name = 'model_group_spacing'"
            ).fetchone()
            target.execute(view_sql)
    except Exception:
        destination.unlink(missing_ok=True)
        raise


def share(value):
    number = float(value)
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError("se requiere una proporción entre 0 y 1")
    return number


def add_comparison_args(parser):
    parser.add_argument("--weights", nargs=3, type=share, metavar=("POSITION", "VALUE", "COLOR"),
                        default=tuple(WEIGHTS.values()), help="pesos que suman 1 (0.45 0.35 0.20)")
    parser.add_argument("--match-threshold", type=share, default=MATCH_THRESHOLD,
                        help="similitud mínima para resaltar una cuerda (0.8)")
    parser.add_argument("--group-threshold", type=share, default=GROUP_THRESHOLD,
                        help="proporción mínima para resaltar un grupo (0.5)")


def configured_weights(parser, args):
    if not math.isclose(sum(args.weights), 1):
        parser.error("--weights debe sumar 1")
    return dict(zip(WEIGHTS, args.weights))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=ROOT / "quipus.sqlite")
    parser.add_argument("--corpus", type=Path, help="CSV de cuerdas o SQLite con tabla cord")
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    parser.add_argument("--permutations", type=int, default=199)
    parser.add_argument("--combined", type=Path, help="SQLite de salida con modelo y corpus Medium/Large")
    parser.add_argument("--seed", type=int, default=1549)
    add_comparison_args(parser)
    args = parser.parse_args()
    weights = configured_weights(parser, args)
    if args.permutations < 0:
        parser.error("--permutations debe ser mayor o igual a cero")
    if args.combined:
        if not args.corpus or args.corpus.suffix.lower() == ".csv" or args.model.suffix.lower() == ".csv":
            parser.error("--combined requiere un modelo SQLite y un corpus Medium/Large SQLite")
        write_combined_db(args.model, args.corpus, args.combined)
        args.corpus = args.combined
    model, _ = read_cords(args.model)[("QU1001", 1)]
    records = read_cords(args.corpus) if args.corpus else {}
    records = {key: value for key, value in records.items() if key[0] != "QU1001"}
    statistics = {}
    ranking, tested = rank(model, records, args.permutations, args.seed,
                           weights=weights, match_threshold=args.match_threshold,
                           statistics=statistics)
    ranking_hash = hashlib.sha256(json.dumps(ranking, ensure_ascii=True).encode()).hexdigest()
    reference = compare(model, model, evidence=True, weights=weights, match_threshold=args.match_threshold)
    reference.update(quipu="QU1001", record=1, cords=[vars(cord) for cord in model], null=[])
    report = dict(reference=reference, ranking=ranking[:6], candidate_count=len(ranking), weights=weights, groups=GROUPS,
                  match_threshold=args.match_threshold, group_threshold=args.group_threshold,
                  ranking_sha256=ranking_hash, significant=statistics["significant"],
                  tested=tested, excluded=len(records) - tested, seed=args.seed,
                  permutations=args.permutations)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "reporte.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.out / "index.html").write_text(render(report), encoding="utf-8")
    print(f"SHA-256 del ranking completo: {ranking_hash}")
    print(f"{len(ranking)} quipus candidatos, {tested} fichas puntuadas. {args.out / 'index.html'}")


if __name__ == "__main__":
    main()
