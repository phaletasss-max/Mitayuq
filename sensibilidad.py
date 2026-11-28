"""Recalculate the five leading candidates under alternative weights."""
import argparse
from pathlib import Path

import quipu


SCENARIOS = (
    (45, 35, 20),
    (55, 30, 15),
    (40, 45, 15),
    (40, 30, 30),
    (50, 40, 10),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--model", type=Path, default=quipu.ROOT / "quipus.sqlite")
    quipu.add_comparison_args(parser)
    args = parser.parse_args()
    base = quipu.configured_weights(parser, args)

    model, _ = quipu.read_cords(args.model)[("QU1001", 1)]
    records = {
        key: cords for key, cords in quipu.read_cords(args.corpus).items()
        if key[0] != "QU1001"
    }
    print(f"Umbrales de visualización: cuerda {args.match_threshold:g}, grupo {args.group_threshold:g}")
    common = None
    alternatives = [dict(zip(base, (weight / 100 for weight in scenario))) for scenario in SCENARIOS[1:]]
    for weights in (base, *alternatives):
        ranking, _ = quipu.rank(model, records, permutations=0, seed=1549,
                                weights=weights, match_threshold=args.match_threshold)
        top = [row["quipu"] for row in ranking[:5]]
        if weights is base:
            for row in ranking[:5]:
                orders = {order for order, _ in row["matches"]}
                groups = [
                    f"G{number}" for number, (first, last) in enumerate(quipu.GROUPS, 1)
                    if sum(first <= order <= last for order in orders) / (last - first + 1) >= args.group_threshold
                ]
                print(f"Grupos destacados para {row['quipu']}: {', '.join(groups) or 'ninguno'}")
        common = set(top) if common is None else common.intersection(top)
        print(f"{'/'.join(f'{100 * w:g}' for w in weights.values())}: {', '.join(top)}")

    print("Presentes en los cinco escenarios: " + ", ".join(sorted(common)))


if __name__ == "__main__":
    main()
