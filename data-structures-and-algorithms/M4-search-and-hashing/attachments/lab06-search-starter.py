#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 6. Линейный, бинарный и интерполяционный поиск.

Каждая функция поиска работает с отсортированным по неубыванию массивом
и возвращает пару (индекс найденного элемента или -1, число сравнений ключей).

Запуск: python lab06-search-starter.py --variant N
"""

from __future__ import annotations

import argparse
import bisect
import csv
import random
import statistics
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Алгоритмы поиска (реализуются вручную, без in/index/bisect в основной части)
# ---------------------------------------------------------------------------


def linear_search(a: list[int], key: int) -> tuple[int, int]:
    """Первое вхождение или -1, число сравнений. Худший случай O(n)."""
    comparisons = 0
    for index, value in enumerate(a):
        comparisons += 1
        if value == key:
            return index, comparisons
    return -1, comparisons


def binary_search(a: list[int], key: int) -> tuple[int, int]:
    """Поиск в замкнутом отрезке [lo, hi], O(log n)."""
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        value = a[mid]
        comparisons += 1
        if value == key:
            return mid, comparisons
        comparisons += 1
        if value < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


def interpolation_search(a: list[int], key: int) -> tuple[int, int]:
    """Поиск с оценкой позиции по числовому диапазону; худший случай O(n)."""
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        left, right = a[lo], a[hi]
        comparisons += 1
        if key < left:
            break
        comparisons += 1
        if key > right:
            break
        if left == right:
            # Весь отрезок равен key: это следует из двух проверок выше.
            return lo, comparisons
        mid = lo + (key - left) * (hi - lo) // (right - left)
        value = a[mid]
        comparisons += 1
        if value == key:
            return mid, comparisons
        comparisons += 1
        if value < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


# ---------------------------------------------------------------------------
# 2. Данные по варианту: два распределения, присутствующие/отсутствующие ключи
# ---------------------------------------------------------------------------


def make_dataset(n: int, distribution: str, rng: random.Random) -> list[int]:
    """Отсортированный массив n ключей: 'uniform' — равномерное распределение,
    'exponential' — неравномерное (экспоненциальное, значения сгущаются у нуля)."""
    if distribution == "uniform":
        return sorted(rng.randint(0, 10 * n) for _ in range(n))
    if distribution == "exponential":
        return sorted(int(rng.expovariate(1.0 / 1000.0)) for _ in range(n))
    raise ValueError(f"неизвестное распределение: {distribution!r}")


def pick_keys(a: list[int], rng: random.Random, count: int, present: bool) -> list[int]:
    """count ключей для серии поисков: присутствующие берутся из массива,
    отсутствующие подбираются вне множества его значений."""
    if present:
        return [a[rng.randrange(len(a))] for _ in range(count)]
    have = set(a)
    hi = (a[-1] if a else 0) + 2
    keys: list[int] = []
    while len(keys) < count:
        k = rng.randint(-hi, hi)
        if k not in have:
            keys.append(k)
    return keys


# ---------------------------------------------------------------------------
# 3. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------

ALGORITHMS = [
    ("linear", linear_search),
    ("binary", binary_search),
    ("interpolation", interpolation_search),
]


def self_check(seed: int = 47) -> None:
    """Граничные случаи + сверка с эталоном (оператор in, list.index, bisect)."""
    for name, fn in ALGORITHMS:
        # Пустой массив: элемент не найден, сравнений нет.
        assert fn([], 1) == (-1, 0), f"{name}: пустой массив"
        # Один элемент: найден / не найден.
        assert fn([7], 7)[0] == 0, f"{name}: один элемент, ключ найден"
        assert fn([7], 3)[0] == -1, f"{name}: один элемент, ключ отсутствует"
        # Первый, последний и отсутствующие ключи (внутри и вне диапазона).
        a = [1, 3, 3, 5, 8, 13, 21]
        assert fn(a, 1)[0] == 0, f"{name}: первый элемент"
        assert fn(a, 21)[0] == len(a) - 1, f"{name}: последний элемент"
        assert fn(a, 4)[0] == -1, f"{name}: отсутствующий ключ внутри диапазона"
        assert fn(a, 100)[0] == -1, f"{name}: ключ вне диапазона"

    # Сверка с эталоном стандартной библиотеки на случайных массивах.
    rng = random.Random(seed)
    for _ in range(300):
        a = sorted(rng.randint(-30, 60) for _ in range(rng.randint(1, 40)))
        key = rng.randint(-35, 65)
        # Эталон присутствия ключа — bisect_left (и, эквивалентно, оператор in).
        j = bisect.bisect_left(a, key)
        present = j < len(a) and a[j] == key
        assert present == (key in a)
        for name, fn in ALGORITHMS:
            idx, cmp_count = fn(a, key)
            assert cmp_count >= 1, f"{name}: счётчик сравнений не ведётся"
            if present:
                # При дубликатах бинарный/интерполяционный могут вернуть
                # любое вхождение — проверяем значение по индексу.
                assert idx != -1 and a[idx] == key, f"{name}: ключ не найден"
            else:
                assert idx == -1, f"{name}: найден отсутствующий ключ"
        # Линейный поиск обязан возвращать первое вхождение — эталон list.index.
        if present:
            assert linear_search(a, key)[0] == a.index(key)
    # Равные края и дубликаты — отдельная проверка знаменателя.
    for name, fn in ALGORITHMS:
        assert fn([5] * 100, 5)[0] >= 0, name
        assert fn([5] * 100, 6)[0] == -1, name
        assert fn([-3, -3, 0, 9], -3)[0] in (0, 1)
    assert linear_search([1, 2, 3], 3) == (2, 3)
    assert binary_search([1, 2, 3], 2) == (1, 1)
    assert interpolation_search([1, 2, 3], 2) == (1, 3)
    print("self_check: OK (300 случайных массивов и граничные случаи)")


# ---------------------------------------------------------------------------
# 4. Бенчмарк: сравнения и время от n (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5  # число повторов серии замеров (берётся медиана)
N_KEYS = 200  # число ключей в одной серии поисков


def bench(fn, a: list[int], keys: list[int]) -> float:
    """Медиана времени одной серии поисков по REPEATS запускам, с прогревом."""
    for k in keys:  # прогрев — не учитывается
        fn(a, k)
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        for k in keys:
            fn(a, k)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def mean_comparisons(fn, a: list[int], keys: list[int]) -> float:
    """Среднее число сравнений ключей на один поиск."""
    return statistics.mean(fn(a, k)[1] for k in keys)


def run_benchmarks(seed: int, out_dir: Path) -> None:
    rng = random.Random(seed)
    rows = []
    for distribution in ("uniform", "exponential"):
        for n in SIZES:
            a = make_dataset(n, distribution, rng)
            for present in (True, False):
                keys = pick_keys(a, rng, N_KEYS, present)
                label = "present" if present else "absent"
                for name, fn in ALGORITHMS:
                    comparisons = mean_comparisons(fn, a, keys)
                    elapsed = bench(fn, a, keys) * 1e6 / len(keys)
                    rows.append((distribution, n, label, name, comparisons, elapsed))
                    print(
                        f"{distribution:11} n={n:6} {label:7} {name:13} "
                        f"{comparisons:9.2f} сравнений, {elapsed:9.3f} мкс"
                    )
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "lab06_benchmark.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            (
                "distribution",
                "n",
                "keys",
                "algorithm",
                "mean_comparisons",
                "us_per_search",
            )
        )
        writer.writerows(rows)

    # Контрпример: один далёкий выброс справа сдвигает интерполяционный зонд к lo.
    with (out_dir / "lab06_worst_case.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("n", "algorithm", "comparisons"))
        for n in SIZES:
            data = list(range(n - 1)) + [n * n]
            key = n - 2
            for name, search in ALGORITHMS:
                index, comparisons = search(data, key)
                assert index == n - 2
                writer.writerow((n, name, comparisons))
    plot_results(rows, out_dir)


def plot_results(rows, out_dir: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = {
        "linear": "Линейный",
        "binary": "Бинарный",
        "interpolation": "Интерполяционный",
    }
    for distribution, title in (
        ("uniform", "Равномерное"),
        ("exponential", "Экспоненциальное"),
    ):
        fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
        for column, (key_status, caption) in enumerate(
            (("present", "Ключ есть"), ("absent", "Ключ отсутствует"))
        ):
            for row, (metric, ylabel) in enumerate(
                ((4, "Среднее число сравнений"), (5, "Время, мкс/поиск"))
            ):
                ax = axes[row, column]
                for name, _ in ALGORITHMS:
                    points = [
                        entry
                        for entry in rows
                        if entry[0] == distribution
                        and entry[2] == key_status
                        and entry[3] == name
                    ]
                    ax.loglog(
                        [entry[1] for entry in points],
                        [entry[metric] for entry in points],
                        "o-",
                        label=labels[name],
                    )
                ax.set(title=caption, xlabel="Размер массива n", ylabel=ylabel)
                ax.grid(True, which="major", alpha=0.25)
        axes[0, 0].legend()
        fig.suptitle(f"{title} распределение")
        fig.savefig(out_dir / f"lab06_{distribution}.png", dpi=135)
        plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    ap.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "reports" / "lab06",
    )
    ap.add_argument(
        "--check-only", action="store_true", help="только проверка реализаций"
    )
    args = ap.parse_args()
    seed = 30 + args.variant
    self_check(seed)
    if not args.check_only:
        run_benchmarks(seed, args.out)


if __name__ == "__main__":
    main()
