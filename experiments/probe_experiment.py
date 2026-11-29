"""체이닝 해시 테이블의 적재율별 평균 탐색 비교 횟수 실험."""

import csv
from pathlib import Path
import random

from src.hash_table import HashTable


BUCKET_COUNT = 4093
MIN_LOAD_FACTOR = 0.25
MAX_LOAD_FACTOR = 4.0
LOAD_FACTOR_STEP = 0.25
PROBE_SAMPLES = 10_000
RANDOM_SEED = 20261129
OUTPUT_DIR = Path(__file__).resolve().parent
CSV_PATH = OUTPUT_DIR / "results.csv"
SVG_PATH = OUTPUT_DIR / "results.svg"

CSV_FIELDS = (
    "target_load_factor",
    "actual_load_factor",
    "item_count",
    "success_average_nodes",
    "success_theory_nodes",
    "failure_average_nodes",
    "failure_theory_nodes",
)


def _random_urls(count: int) -> list[str]:
    generator = random.Random(RANDOM_SEED)
    return [
        f"https://example.test/{index}/{generator.getrandbits(64):016x}"
        for index in range(count)
    ]


def _measure_load_factor(
    target_load_factor: float, urls: list[str]
) -> dict[str, float | int]:
    item_count = int(BUCKET_COUNT * target_load_factor)
    actual_load_factor = item_count / BUCKET_COUNT
    table: HashTable[str] = HashTable(bucket_count=BUCKET_COUNT, max_load=None)

    for url in urls[:item_count]:
        table.insert(url, url)
    if table.bucket_count != BUCKET_COUNT:
        raise RuntimeError("실험 중 해시 테이블의 버킷 수가 변경되었습니다.")

    generator = random.Random(RANDOM_SEED + item_count)
    successful_comparisons = 0
    for _ in range(PROBE_SAMPLES):
        url = urls[generator.randrange(item_count)]
        value, comparisons = table.get_with_comparisons(url)
        if value != url:
            raise RuntimeError("성공 탐색에서 삽입한 URL을 찾지 못했습니다.")
        successful_comparisons += comparisons

    failed_comparisons = 0
    for index in range(PROBE_SAMPLES):
        missing_url = (
            f"https://missing.invalid/{item_count}/"
            f"{generator.getrandbits(128):032x}/{index}"
        )
        value, comparisons = table.get_with_comparisons(missing_url)
        if value is not None:
            raise RuntimeError("실패 탐색 URL이 테이블에 존재합니다.")
        failed_comparisons += comparisons

    return {
        "target_load_factor": target_load_factor,
        "actual_load_factor": actual_load_factor,
        "item_count": item_count,
        "success_average_nodes": successful_comparisons / PROBE_SAMPLES,
        "success_theory_nodes": 1 + actual_load_factor / 2,
        "failure_average_nodes": failed_comparisons / PROBE_SAMPLES,
        "failure_theory_nodes": actual_load_factor,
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
                        f"{row[field]:.6f}"
                        if field != "item_count"
                        else row[field]
                    )
                    for field in CSV_FIELDS
                }
            )


def _write_svg(rows: list[dict[str, float | int]]) -> None:
    width, height = 960, 560
    left, top, right, bottom = 90, 45, 30, 80
    plot_width = width - left - right
    plot_height = height - top - bottom
    max_value = max(
        float(row[field])
        for row in rows
        for field in (
            "success_average_nodes",
            "success_theory_nodes",
            "failure_average_nodes",
            "failure_theory_nodes",
        )
    )
    y_max = max(1.0, (int(max_value * 2 + 1) / 2))

    def x_position(load_factor: float) -> float:
        return left + (
            (load_factor - MIN_LOAD_FACTOR)
            / (MAX_LOAD_FACTOR - MIN_LOAD_FACTOR)
            * plot_width
        )

    def y_position(value: float) -> float:
        return top + plot_height - (value / y_max * plot_height)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        "<title>Average hash-table nodes compared by load factor</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="480" y="25" text-anchor="middle" font-size="18">'
        "Separate chaining: observed and theoretical probes</text>",
    ]

    for tick in range(int(y_max * 2) + 1):
        value = tick / 2
        y = y_position(value)
        svg.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" '
            f'y2="{y:.1f}" stroke="#dddddd"/>'
        )
        svg.append(
            f'<text x="{left - 12}" y="{y + 4:.1f}" text-anchor="end" '
            f'font-size="12">{value:g}</text>'
        )

    tick = MIN_LOAD_FACTOR
    while tick <= MAX_LOAD_FACTOR:
        x = x_position(tick)
        svg.append(
            f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" '
            f'y2="{height - bottom}" stroke="#eeeeee"/>'
        )
        svg.append(
            f'<text x="{x:.1f}" y="{height - bottom + 22}" text-anchor="middle" '
            f'font-size="12">{tick:g}</text>'
        )
        tick += 0.5

    svg.extend(
        (
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height - bottom}" '
            'stroke="#333333"/>',
            f'<line x1="{left}" y1="{height - bottom}" x2="{width - right}" '
            f'y2="{height - bottom}" stroke="#333333"/>',
            f'<text x="{left + plot_width / 2:.1f}" y="{height - 20}" '
            'text-anchor="middle" font-size="14">Load factor (alpha)</text>',
            f'<text x="22" y="{top + plot_height / 2:.1f}" '
            'text-anchor="middle" font-size="14" '
            f'transform="rotate(-90 22 {top + plot_height / 2:.1f})">'
            "Average nodes compared</text>",
        )
    )

    series = (
        ("success_average_nodes", "Success observed", "#1769aa", ""),
        ("success_theory_nodes", "Success theory: 1 + alpha/2", "#64a6d9", "6 4"),
        ("failure_average_nodes", "Failure observed", "#c43c39", ""),
        ("failure_theory_nodes", "Failure theory: alpha", "#e58b3a", "6 4"),
    )
    for field, label, color, dash in series:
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
            svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{color}"/>')
        legend_y = top + 18 * (series.index((field, label, color, dash)) + 1)
        svg.append(
            f'<line x1="{width - 280}" y1="{legend_y}" x2="{width - 250}" '
            f'y2="{legend_y}" stroke="{color}" stroke-width="2.5"{dash_attribute}/>'
        )
        svg.append(
            f'<text x="{width - 244}" y="{legend_y + 4}" font-size="12">'
            f"{label}</text>"
        )

    svg.append("</svg>")
    SVG_PATH.write_text("\n".join(svg) + "\n", encoding="utf-8")


def _load_factors() -> list[float]:
    load_factor_steps = int(
        (MAX_LOAD_FACTOR - MIN_LOAD_FACTOR) / LOAD_FACTOR_STEP
    )
    return [
        MIN_LOAD_FACTOR + step * LOAD_FACTOR_STEP
        for step in range(load_factor_steps + 1)
    ]


def main() -> None:
    load_factors = _load_factors()
    max_item_count = int(BUCKET_COUNT * MAX_LOAD_FACTOR)
    urls = _random_urls(max_item_count)
    rows = [_measure_load_factor(load_factor, urls) for load_factor in load_factors]

    _write_csv(rows)
    _write_svg(rows)

    print(
        f"{'target α':>9} {'actual α':>9} {'items':>7} "
        f"{'success avg':>12} {'success theory':>15} "
        f"{'failure avg':>12} {'failure theory':>15}"
    )
    for row in rows:
        print(
            f"{row['target_load_factor']:9.2f} "
            f"{row['actual_load_factor']:9.4f} "
            f"{row['item_count']:7d} "
            f"{row['success_average_nodes']:12.4f} "
            f"{row['success_theory_nodes']:15.4f} "
            f"{row['failure_average_nodes']:12.4f} "
            f"{row['failure_theory_nodes']:15.4f}"
        )
    print(f"\nCSV: {CSV_PATH}")
    print(f"SVG: {SVG_PATH}")


if __name__ == "__main__":
    main()
