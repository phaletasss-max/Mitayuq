"""Build or audit the public demo using the private reference report."""
import argparse
from dataclasses import asdict
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlsplit

import quipu

RANK = ("QU0175", "QU0329", "QU0537", "QU0550", "QU0192", "QU0229")
SCORES = ("0.73461", "0.73065", "0.72698", "0.72288", "0.71448", "0.71267")
ALLOWED = {"QU1001", *RANK}


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.read_report = False
        self.parts = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ("src", "href", "srcset"):
            value = attrs.get(key)
            require(not value or not urlsplit(value).scheme and value.startswith("#"),
                    f"Recurso externo o archivo adicional: {value}")
        if tag == "script" and attrs.get("id") == "report":
            require(not self.parts, "Bloque de datos duplicado")
            self.read_report = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.read_report = False

    def handle_data(self, data):
        if self.read_report:
            self.parts.append(data)


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def audit(source, reference):
    import re

    public = json.loads("".join(Page(source).parts))
    require(set(re.findall(r"\bQU\d+\b", source)) == ALLOWED, "Identificadores QU inesperados")
    require(public == reference, "El contenido público difiere del reporte validado")
    rows = public["ranking"]
    require(tuple(row["quipu"] for row in rows) == RANK, "Orden del ranking inesperado")
    require(tuple(f"{row['score']:.5f}" for row in rows) == SCORES, "Puntajes inesperados")
    require(public["reference"]["quipu"] == "QU1001", "Referencia inesperada")

    model = quipu.read_cords(quipu.ROOT / "quipus.sqlite")
    corpus = quipu.read_cords(quipu.ROOT / "data/medium.sqlite")
    count = 0
    for row in [public["reference"], *rows]:
        key = (row["quipu"], row["record"])
        catalog = model if row["quipu"] == "QU1001" else corpus
        ordered, unordered = catalog[key]
        require(row["cords"] == [asdict(cord) for cord in ordered + unordered],
                f"Cuerdas ajenas o modificadas en {key}")
        count += len(row["cords"])
    print("PASA · identificadores: " + ", ".join(("QU1001", *RANK)))
    print(f"PASA · {count} cuerdas coinciden con sus fichas de origen. Cuerdas ajenas: 0.")
    print("PASA · puntajes: " + ", ".join(SCORES))
    print(f"PASA · SHA-256 del ranking completo: {public['ranking_sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Regenerar site/index.html")
    args = parser.parse_args()
    root = quipu.ROOT
    site = root / "site"
    index = site / "index.html"
    report = json.loads((root / "output/reporte.json").read_text(encoding="utf-8"))
    if args.build:
        source = quipu.render(report)
        audit(source, report)
        site.mkdir(exist_ok=True)
        index.write_text(source, encoding="utf-8")
    require(list(site.iterdir()) == [index] and index.is_file(), "site/ debe contener solo index.html")
    if not args.build:
        audit(index.read_text(encoding="utf-8"), report)
    print("PASA · site/ contiene un único archivo autocontenido: index.html")


if __name__ == "__main__":
    main()
