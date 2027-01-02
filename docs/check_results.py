"""Check published S1 tables and, with --s4, the S4 aggregates offline."""

import argparse
import json
import re
from fractions import Fraction
from math import comb
from pathlib import Path


def require(condition, label):
    if not condition:
        raise ValueError(label)


def tables(path):
    blocks = []
    for block in re.findall(r"(?:^\|.*\|\s*?$[\r\n]*)+", path.read_text("utf-8"), re.MULTILINE):
        rows = [
            [v.strip() for v in line.strip("|").split("|")]
            for line in block.strip().splitlines()
            if line.startswith("|")
        ]
        if rows:
            blocks.append([rows[0], *rows[2:]])
    return blocks


def metric(table, given):
    header, *rows = table
    n = len(rows)
    require(n > 0 and len(header) in (n + 2, n + 3), "matrix dimensions")
    require(header[1 : n + 1] == [r[0] for r in rows], "matrix order")
    matrix = [[int(v) for v in row[1 : n + 1]] for row in rows]
    support = [sum(row) for row in matrix]
    require(support == [int(row[n + 1]) for row in rows], "reference totals")
    correct = sum(row[i] for i, row in enumerate(matrix))
    total = sum(support)
    f1 = []
    for i, row in enumerate(matrix):
        predicted = sum(x[i] for x in matrix)
        count = support[i] + predicted
        if count:
            f1.append(Fraction(2 * row[i], count))
    macro = float(sum(f1) / len(f1))
    require(total == 80 and given[1] == f"{correct}/{total}", "accuracy count")
    require(abs(correct / total * 100 - float(given[2].strip("%"))) < 0.005, "accuracy")
    require(abs(macro - float(given[3])) < 0.00005, "macro F1")
    print(f"{given[0]}: {correct}/{total}, macro F1 {macro:.4f}")


def check_s4():
    folder = Path(__file__).parent
    data = json.loads((folder / "s4-totals.json").read_text("utf-8"))
    require(data["actions"] == ["escalate", "clarify", "lookup"], "S4 action order")
    arms = data["arms"]
    overview = next(
        t for t in tables(folder.parent / "README.md") if t[0][0] == "First routing decision"
    )
    require(len(overview) == 4, "README S4 table length")
    summaries = dict(zip("AEF", overview[1:], strict=True))
    report = tables(folder / "routing.md")
    outcomes = next(t for t in report if t[0][0] == "S4 configuration")
    measures = next(t for t in report if t[0][0] == "S4 measure")
    require(measures[0][1:] == list("ADEF") and set(arms) == set("ADEF"), "S4 arms")
    for column, (key, row) in enumerate(zip("ADEF", outcomes[1:], strict=True), 1):
        arm = arms[key]
        it, en = arm["it"], arm["en"]
        for matrix in (it, en):
            require([sum(r) for r in matrix] == [96, 56, 88], "S4 reference counts")
            require(all(len(r) == 3 for r in matrix), "S4 matrix width")
            require(all(type(n) is int and n >= 0 for r in matrix for n in r), "S4 action counts")
        combined = [[x + y for x, y in zip(a, b, strict=True)] for a, b in zip(it, en, strict=True)]
        hits = combined[0][0]
        extra = combined[1][0] + combined[2][0]
        correct = sum(r[i] for i, r in enumerate(combined))
        macro = (
            sum(
                Fraction(2 * r[i], sum(r) + sum(c[i] for c in combined))
                for i, r in enumerate(combined)
            )
            / 3
        )
        fam = arm["families"]
        require(
            max(0, hits - 96) <= fam["critical"] <= min(it[0][0], en[0][0]),
            "S4 referrals in both languages",
        )
        require(
            max(m[1][0] + m[2][0] for m in (it, en)) <= fam["extra"] <= min(144, extra),
            "S4 unnecessary referrals in either language",
        )
        groups = arm["referrals"]
        require(groups["high"] <= groups["safety"], "S4 high risk")
        require(
            groups["safety"] + groups["authority"] + groups["requested"] == hits,
            "S4 referral groups",
        )
        expected = [
            f"{hits}/192",
            str(192 - hits),
            f"{fam['critical']}/96",
            f"{extra}/288",
            f"{fam['extra']}/144",
            f"{correct}/480",
        ]
        require(row[0].split()[0] == key and row[1:] == expected, f"S4 {key} routes")
        if key in summaries:
            cells = [x.replace("**", "") for x in summaries[key][1:]]
            require(cells == [expected[i] for i in (0, 3, 5)], f"README S4 {key}")
        details = [
            f"{it[0][0]}/96",
            f"{en[0][0]}/96",
            f"{fam['both_correct']}/240",
            f"{float(macro):.3f}",
            f"{arm['correct']['category']}/480",
            f"{arm['correct']['risk']}/480",
            f"{arm['correct']['priority']}/480",
            f"{arm['urgent_recognized']}/56",
        ]
        require([r[column] for r in measures[1:]] == details, f"S4 {key} diagnostics")
        print(f"S4 {key}: {hits}/192 required, {extra}/288 unnecessary, {correct}/480 correct")

    pair = data["primary_F_vs_E"]
    gains, losses = pair["gained"], pair["lost"]
    discordant = gains + losses
    require(discordant + pair["ties"] == 96, "S4 paired total")
    net = arms["F"]["families"]["critical"] - arms["E"]["families"]["critical"]
    require(net == gains - losses, "S4 paired gains")
    tail = sum(comb(discordant, i) for i in range(min(gains, losses) + 1))
    p = min(1, 2 * tail / 2**discordant)
    require(p == pair["exact_p"], "S4 exact paired test")
    delta = sum(arms["F"][lang][0][0] - arms["E"][lang][0][0] for lang in ("it", "en"))
    require(delta / 192 == pair["delta_recall"]["difference"], "S4 change in recall")
    print(f"S4 F vs E: {delta:+d} required referrals, exact paired p = {p:.6f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--s4", action="store_true", help="also check S4 routing aggregates")
    args = parser.parse_args()
    data = tables(Path(__file__).with_name("evaluation.md"))
    metrics = next(t for t in data if t[0][0] == "Task")
    matrices = [t for t in data if t[0][0] == "Reference / predicted"]
    require(len(matrices) == len(metrics) - 1 == 3, "missing matrices")
    for table, reported in zip(matrices, metrics[1:], strict=True):
        metric(table, reported)
    outcomes = next(t for t in data if t[0][0] == "Outcome")
    for name, en, it, total in outcomes[1:]:
        parts = [list(map(int, x.split("/"))) for x in (en, it)]
        require("/".join(str(sum(pair)) for pair in zip(*parts)) == total, name)
    recall, misses, excess = (r[-1] for r in outcomes[1:4])
    require(Fraction(recall) + Fraction(misses) == 1, "critical partition")
    route = next(t for t in data if t[0][0] == "Measure" and len(t[0]) == 4)
    for row, total in zip(route[1:], [recall, excess], strict=True):
        require(row[2].split()[0] == total, row[0])
        for column in row[2:]:
            ratio, percentage = column.split()
            require(
                abs(float(Fraction(ratio) * 100) - float(percentage.strip("()%"))) < 0.005, row[0]
            )
    require([row[3].split()[0] for row in route[1:]] == ["3/13", "1/27"], "paired counts")
    require([recall, misses, excess] == ["8/26", "18/26", "1/54"], "reserved counts")
    print("Critical recall misses the 100% requirement. Excess escalation stays below 25%.")
    if args.s4:
        check_s4()
    print("Aggregate consistency only. Pair membership and reference labels are not public.")


if __name__ == "__main__":
    main()
