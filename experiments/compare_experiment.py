"""체이닝과 선형 탐지의 적재율별 탐색 비용을 비교한다."""

import csv
from pathlib import Path
import random

from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable


BUCKET_COUNT = 4093
MIN_LOAD_FACTOR = 0.1
MAX_LOAD_FACTOR = 0.9
PROBE_SAMPLES = 10_000
RANDOM_SEED = 20261129
OUTPUT_DIR = Path(__file__).resolve().parent
CSV_PATH = OUTPUT_DIR / "compare_results.csv"
SVG_PATH = OUTPUT_DIR / "compare_results.svg"

CSV_FIELDS = (
    "target_load_factor",
    "actual_load_factor",
    "item_count",
    "chaining_success_average_nodes",
    "chaining_success_theory_nodes",
    "chaining_failure_average_nodes",
    "chaining_failure_theory_nodes",
    "linear_probing_success_average_slots",
    "linear_probing_success_theory_slots",
    "linear_probing_failure_average_slots",
    "linear_probing_failure_theory_slots",
)

SERIES = (
    (
        "chaining_success_average_nodes",
        "Chaining success: measured",
        "#1769aa",
        "",
    ),
    (
        "chaining_success_theory_nodes",
        "Chaining success: theory",
        "#1769aa",
        "6 4",
    ),
    (
        "chaining_failure_average_nodes",
        "Chaining failure: measured",
        "#d45a24",
        "",
    ),
    (
        "chaining_failure_theory_nodes",
        "Chaining failure: theory",
        "#d45a24",
        "6 4",
    ),
    (
        "linear_probing_success_average_slots",
        "Linear probing success: measured",
        "#18835e",
        "",
    ),
    (
        "linear_probing_success_theory_slots",
        "Linear probing success: theory",
        "#18835e",
        "6 4",
    ),
    (
        "linear_probing_failure_average_slots",
        "Linear probing failure: measured",
        "#8a50a4",
        "",
    ),
    (
        "linear_probing_failure_theory_slots",
        "Linear probing failure: theory",
        "#8a50a4",
        "6 4",
    ),
)


def _random_urls(count: int) -> list[str]:
    generator = random.Random(RANDOM_SEED)
    return [
        f"https://example.test/{index}/{generator.getrandbits(64):016x}"
        for index in range(count)
    ]


def _average_search_cost(
    table: HashTable[str] | LinearProbingTable[str],
    queries: list[str],
    expected_found: bool,
) -> float:
    total_cost = 0
    for query in queries:
        value, cost = table.get_with_comparisons(query)
        if (value is not None) != expected_found:
            raise RuntimeError("탐색 결과가 예상과 다릅니다.")
        total_cost += cost
    return total_cost / len(queries)


def _measure_load_factor(
    target_load_factor: float, urls: list[str]
) -> dict[str, float | int]:
    item_count = int(BUCKET_COUNT * target_load_factor)
    actual_load_factor = item_count / BUCKET_COUNT
    chaining: HashTable[str] = HashTable(
        bucket_count=BUCKET_COUNT, max_load=None
    )
    linear: LinearProbingTable[str] = LinearProbingTable(
        bucket_count=BUCKET_COUNT, max_load=None
    )

    selected_urls = urls[:item_count]
    for url in selected_urls:
        chaining.insert(url, url)
        linear.insert(url, url)

    if chaining.bucket_count != BUCKET_COUNT or linear.bucket_count != BUCKET_COUNT:
        raise RuntimeError("비교 도중 해시 테이블의 용량이 변경되었습니다.")

    generator = random.Random(RANDOM_SEED + item_count)
    successful_queries = [
        selected_urls[generator.randrange(item_count)]
        for _ in range(PROBE_SAMPLES)
    ]
    failed_queries = [
        f"https://missing.invalid/{item_count}/"
        f"{generator.getrandbits(128):032x}/{index}"
        for index in range(PROBE_SAMPLES)
    ]

    chaining_success = _average_search_cost(chaining, successful_queries, True)
    chaining_failure = _average_search_cost(chaining, failed_queries, False)
    linear_success = _average_search_cost(linear, successful_queries, True)
    linear_failure = _average_search_cost(linear, failed_queries, False)

    return {
        "target_load_factor": target_load_factor,
        "actual_load_factor": actual_load_factor,
        "item_count": item_count,
        "chaining_success_average_nodes": chaining_success,
        "chaining_success_theory_nodes": 1 + actual_load_factor / 2,
        "chaining_failure_average_nodes": chaining_failure,
        "chaining_failure_theory_nodes": actual_load_factor,
        "linear_probing_success_average_slots": linear_success,
        "linear_probing_success_theory_slots": 0.5
        * (1 + 1 / (1 - actual_load_factor)),
        "linear_probing_failure_average_slots": linear_failure,
        "linear_probing_failure_theory_slots": 0.5
        * (1 + 1 / (1 - actual_load_factor) ** 2),
    }


def _write_csv(rows: list[dict[str, float | int]]) -> None:
    with CSV_PATH.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(
            output, fieldnames=CSV_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    field: (
                        row[field]
                        if field == "item_count"
                        else f"{row[field]:.6f}"
                    )
                    for field in CSV_FIELDS
                }
            )


def _write_svg(rows: list[dict[str, float | int]]) -> None:
    width, height = 1180, 620
    left, top, right, bottom = 85, 55, 350, 75
    plot_width = width - left - right
    plot_height = height - top - bottom
    max_value = max(float(row[field]) for row in rows for field, *_ in SERIES)
    y_max = max(5, ((int(max_value / 5) + 1) * 5))

    def x_position(load_factor: float) -> float:
        return left + load_factor * plot_width

    def y_position(value: float) -> float:
        return top + plot_height - (value / y_max * plot_height)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        "<title>Separate chaining and linear probing search costs</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="590" y="28" text-anchor="middle" font-size="18">'
        "Search cost by load factor: measured and theoretical</text>",
    ]

    for value in range(0, y_max + 1, 5):
        y = y_position(value)
        svg.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_width}" '
            f'y2="{y:.1f}" stroke="#dddddd"/>'
        )
        svg.append(
            f'<text x="{left - 12}" y="{y + 4:.1f}" text-anchor="end" '
            f'font-size="12">{value}</text>'
        )

    for tick in range(1, 10):
        load_factor = tick / 10
        x = x_position(load_factor)
        svg.append(
            f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" '
            f'y2="{top + plot_height}" stroke="#eeeeee"/>'
        )
        svg.append(
            f'<text x="{x:.1f}" y="{top + plot_height + 22}" '
            f'text-anchor="middle" font-size="12">{load_factor:.1f}</text>'
        )

    svg.extend(
        (
            f'<line x1="{left}" y1="{top}" x2="{left}" '
            f'y2="{top + plot_height}" stroke="#333333"/>',
            f'<line x1="{left}" y1="{top + plot_height}" '
            f'x2="{left + plot_width}" y2="{top + plot_height}" '
            'stroke="#333333"/>',
            f'<text x="{left + plot_width / 2:.1f}" y="{height - 18}" '
            'text-anchor="middle" font-size="14">Load factor (alpha)</text>',
            f'<text x="20" y="{top + plot_height / 2:.1f}" '
            'text-anchor="middle" font-size="14" '
            f'transform="rotate(-90 20 {top + plot_height / 2:.1f})">'
            "Average nodes compared / slots inspected</text>",
        )
    )

    for series_index, (field, label, color, dash) in enumerate(SERIES):
        points = " ".join(
            f"{x_position(float(row['actual_load_factor'])):.1f},"
            f"{y_position(float(row[field])):.1f}"
            for row in rows
        )
        dash_attribute = f' stroke-dasharray="{dash}"' if dash else ""
        svg.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2.5"{dash_attribute}/>'
        )
        for row in rows:
            x = x_position(float(row["actual_load_factor"]))
            y = y_position(float(row[field]))
            svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{color}"/>')

        legend_y = top + 20 * (series_index + 1)
        svg.append(
            f'<line x1="{width - 330}" y1="{legend_y}" x2="{width - 300}" '
            f'y2="{legend_y}" stroke="{color}" stroke-width="2.5"{dash_attribute}/>'
        )
        svg.append(
            f'<text x="{width - 292}" y="{legend_y + 4}" font-size="12">'
            f"{label}</text>"
        )

    svg.append("</svg>")
    SVG_PATH.write_text("\n".join(svg) + "\n", encoding="utf-8")


def main() -> None:
    load_factors = [step / 10 for step in range(1, 10)]
    urls = _random_urls(int(BUCKET_COUNT * MAX_LOAD_FACTOR))
    rows = [_measure_load_factor(load_factor, urls) for load_factor in load_factors]

    _write_csv(rows)
    _write_svg(rows)

    print(
        f"{'target α':>8} {'actual α':>9} {'items':>6} "
        f"{'chain success':>14} {'chain failure':>14} "
        f"{'linear success':>15} {'linear failure':>15}"
    )
    for row in rows:
        print(
            f"{row['target_load_factor']:8.1f} "
            f"{row['actual_load_factor']:9.4f} "
            f"{row['item_count']:6d} "
            f"{row['chaining_success_average_nodes']:7.3f}/"
            f"{row['chaining_success_theory_nodes']:.3f} "
            f"{row['chaining_failure_average_nodes']:7.3f}/"
            f"{row['chaining_failure_theory_nodes']:.3f} "
            f"{row['linear_probing_success_average_slots']:7.3f}/"
            f"{row['linear_probing_success_theory_slots']:.3f} "
            f"{row['linear_probing_failure_average_slots']:7.3f}/"
            f"{row['linear_probing_failure_theory_slots']:.3f}"
        )
    print(f"\nCSV: {CSV_PATH}")
    print(f"SVG: {SVG_PATH}")


if __name__ == "__main__":
    main()
