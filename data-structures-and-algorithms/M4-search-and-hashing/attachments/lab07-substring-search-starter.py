#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 7. Сравнительный анализ КМП, Рабина–Карпа и Бойера–Мура.

Соглашения:
- каждая функция поиска возвращает пару (occurrences, comparisons):
  список ВСЕХ индексов вхождений шаблона (включая перекрывающиеся,
  по возрастанию) и число выполненных сравнений символов;
- пустой шаблон считаем не встречающимся: возвращаем ([], 0);
- таблица плохого символа строится словарём {символ: индекс}, а не списком
  на 256 позиций — тексты могут содержать произвольные символы Юникода.

Запуск: python lab07-substring-search-starter.py --variant N
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Алгоритмы поиска подстрок (реализуются вручную, без re и str.find
#    в основной части; str.find используется только в эталоне для сверки)
# ---------------------------------------------------------------------------


def naive_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Наивный поиск, O(nm) в худшем случае."""
    n, m = len(text), len(pattern)
    if not m or m > n:
        return [], 0
    occurrences, comparisons = [], 0
    for start in range(n - m + 1):
        for j in range(m):
            comparisons += 1
            if text[start + j] != pattern[j]:
                break
        else:
            occurrences.append(start)
    return occurrences, comparisons


def prefix_function(pattern: str) -> list[int]:
    """Длина наибольшего собственного префикса, равного суффиксу; O(m)."""
    pi = [0] * len(pattern)
    for i in range(1, len(pattern)):
        j = pi[i - 1]
        while j > 0 and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi


def kmp_search(text: str, pattern: str) -> tuple[list[int], int]:
    """КМП, O(n+m); счётчик учитывает сравнения текста с шаблоном."""
    n, m = len(text), len(pattern)
    if not m or m > n:
        return [], 0
    pi = prefix_function(pattern)
    occurrences, comparisons = [], 0
    j = 0
    for i, character in enumerate(text):
        while True:
            comparisons += 1
            if character == pattern[j]:
                j += 1
                if j == m:
                    occurrences.append(i - m + 1)
                    j = pi[m - 1]
                break
            if j == 0:
                break
            j = pi[j - 1]
    return occurrences, comparisons


def rabin_karp_search(
    text: str, pattern: str, base: int = 256, mod: int = 1_000_000_007
) -> tuple[list[int], int]:
    """Скользящий хеш и обязательная проверка каждого совпадения хешей."""
    n, m = len(text), len(pattern)
    if not m or m > n:
        return [], 0
    if base < 1 or mod < 2:
        raise ValueError("base должен быть положительным, mod >= 2")
    pattern_hash = window_hash = 0
    for j in range(m):
        pattern_hash = (pattern_hash * base + ord(pattern[j])) % mod
        window_hash = (window_hash * base + ord(text[j])) % mod
    high_power = pow(base, m - 1, mod)
    occurrences, comparisons = [], 0
    for start in range(n - m + 1):
        if window_hash == pattern_hash:
            for j in range(m):
                comparisons += 1
                if text[start + j] != pattern[j]:
                    break
            else:
                occurrences.append(start)
        if start < n - m:
            window_hash = (
                (window_hash - ord(text[start]) * high_power) * base
                + ord(text[start + m])
            ) % mod
    return occurrences, comparisons


def bad_char_table(pattern: str) -> dict[str, int]:
    """Индекс последнего вхождения каждого символа, O(m)."""
    return {character: i for i, character in enumerate(pattern)}


def good_suffix_table(pattern: str) -> list[int]:
    """Сдвиги сильной эвристики хорошего суффикса; O(m) времени и памяти.

    shift[j+1] используется после несовпадения в позиции j, shift[0] —
    после полного совпадения. border хранит границы собственных суффиксов.
    """
    m = len(pattern)
    shift, border = [0] * (m + 1), [0] * (m + 1)
    i, j = m, m + 1
    border[i] = j
    while i > 0:
        while j <= m and pattern[i - 1] != pattern[j - 1]:
            if shift[j] == 0:
                shift[j] = j - i
            j = border[j]
        i -= 1
        j -= 1
        border[i] = j

    # Если повтор подходящего суффикса отсутствует, совмещаем его
    # с наиболее длинным подходящим префиксом.
    j = border[0]
    for i in range(m + 1):
        if shift[i] == 0:
            shift[i] = j
        if i == j:
            j = border[j]
    return shift


def boyer_moore_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Бойер–Мур с плохим символом и хорошим суффиксом, включая перекрытия."""
    n, m = len(text), len(pattern)
    if not m or m > n:
        return [], 0
    last = bad_char_table(pattern)
    suffix = good_suffix_table(pattern)
    occurrences, comparisons = [], 0
    start = 0
    while start <= n - m:
        j = m - 1
        while j >= 0:
            comparisons += 1
            if text[start + j] != pattern[j]:
                break
            j -= 1
        if j < 0:
            occurrences.append(start)
            start += suffix[0]
        else:
            bad_shift = j - last.get(text[start + j], -1)
            start += max(1, bad_shift, suffix[j + 1])
    return occurrences, comparisons


# ---------------------------------------------------------------------------
# 2. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------


def reference_occurrences(text: str, pattern: str) -> list[int]:
    """Эталон из стандартной библиотеки: все вхождения через str.find
    с шагом 1 (перекрывающиеся вхождения учитываются)."""
    if not pattern:
        return []
    result = []
    pos = text.find(pattern)
    while pos != -1:
        result.append(pos)
        pos = text.find(pattern, pos + 1)
    return result


def self_check(seed: int = 47) -> None:
    """Граничные и типовые случаи + сверка всех алгоритмов с эталоном."""
    # эталон сам по себе должен вести себя ожидаемо
    assert reference_occurrences("aaaa", "aa") == [0, 1, 2]
    assert reference_occurrences("abc", "abcd") == []

    # префикс-функция: классические примеры (проверьте вручную на бумаге)
    assert prefix_function("abcabcd") == [0, 0, 0, 1, 2, 3, 0]
    assert prefix_function("aabaaab") == [0, 1, 0, 1, 2, 2, 3]

    algorithms = [naive_search, kmp_search, rabin_karp_search, boyer_moore_search]
    for search in algorithms:
        name = search.__name__
        occ, _ = search("aaaa", "aa")
        assert occ == [0, 1, 2], f"{name}: перекрывающиеся вхождения теряются"
        occ, _ = search("abc", "abc")
        assert occ == [0], f"{name}: шаблон, равный тексту"
        occ, _ = search("abc", "abcd")
        assert occ == [], f"{name}: шаблон длиннее текста"
        occ, _ = search("", "a")
        assert occ == [], f"{name}: пустой текст"
        occ, _ = search("abc", "")
        assert occ == [], f"{name}: пустой шаблон (инвариант заготовки)"

    # сверка с эталоном на случайных строках над малым алфавитом:
    # короткий алфавит провоцирует и перекрытия, и коллизии хешей
    rng = random.Random(seed)
    for _ in range(300):
        text = "".join(rng.choice("ab") for _ in range(rng.randint(1, 60)))
        pattern = "".join(rng.choice("ab") for _ in range(rng.randint(1, 5)))
        expected = reference_occurrences(text, pattern)
        for search in algorithms:
            occ, comparisons = search(text, pattern)
            assert occ == expected, (
                f"{search.__name__}: text={text!r}, pattern={pattern!r}, "
                f"получено {occ}, ожидалось {expected}"
            )
            assert comparisons >= 0
    # Намеренная коллизия: суммы ord("ba") и ord("ab") равны.
    assert rabin_karp_search("ba", "ab", base=1, mod=2) == ([], 1)
    for search in algorithms:
        assert search("я🙂я🙂я", "я🙂я")[0] == [0, 2]
        assert search("aaaa", "a")[0] == [0, 1, 2, 3]
        assert search("xyzxyz", "xx")[0] == []
        assert search("abababa", "aba")[0] == [0, 2, 4]
    # Полный перебор малых двоичных строк проверяет обе эвристики сдвига.
    from itertools import product

    texts = ["".join(chars) for n in range(8) for chars in product("ab", repeat=n)]
    patterns = [
        "".join(chars) for m in range(1, 5) for chars in product("ab", repeat=m)
    ]
    for text in texts:
        for pattern in patterns:
            assert boyer_moore_search(text, pattern)[0] == reference_occurrences(
                text, pattern
            )
    print(
        "self_check: OK (300 случайных пар, Unicode, коллизия, 7650 пар для Бойера–Мура)"
    )


# ---------------------------------------------------------------------------
# 3. Данные по варианту и бенчмарк (методика — docs/reproducibility.md;
#    полные наборы по варианту генерирует scripts/generate_data.py)
# ---------------------------------------------------------------------------

PATTERN_LENGTHS = [4, 16, 64]
REPEATS = 5
ROOT = Path(__file__).resolve().parents[2]

ALGORITHMS = [
    ("naive", naive_search),
    ("kmp", kmp_search),
    ("rabin_karp", rabin_karp_search),
    ("boyer_moore", boyer_moore_search),
]


def read_data(
    data_dir: Path, variant: int
) -> tuple[dict[str, str], list[tuple[str, str]]]:
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    if (
        manifest["variant"] != variant
        or manifest["seed"] != 30 + variant
        or "texts" not in manifest["sets"]
    ):
        raise ValueError(
            "Сгенерируйте тексты нужного варианта: scripts/generate_data.py --only texts"
        )
    filenames = {"texts_small_alphabet.txt": "small", "texts_natural.txt": "natural"}
    texts = {
        label: (data_dir / filename).read_text(encoding="utf-8").removesuffix("\n")
        for filename, label in filenames.items()
    }
    patterns = [
        (filenames[name], pattern)
        for name, pattern in (
            line.split("\t", 1)
            for line in (data_dir / "patterns.txt")
            .read_text(encoding="utf-8")
            .splitlines()
        )
    ]
    return texts, patterns


def bench(search, text: str, pattern: str) -> float:
    """Медиана времени выполнения search(text, pattern) по REPEATS запускам."""
    search(text, pattern)  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        search(text, pattern)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(seed: int, data_dir: Path, out_dir: Path) -> None:
    texts, supplied_patterns = read_data(data_dir, seed - 30)
    rng = random.Random(seed)
    # Отдельная реальная сверка всех шаблонов генератора.
    for text_name, pattern in supplied_patterns:
        text = texts[text_name]
        expected = reference_occurrences(text, pattern)
        assert expected, (text_name, pattern)
        for name, search in ALGORITHMS:
            assert search(text, pattern)[0] == expected, name

    # Фиксированный размер текста позволяет сравнить влияние длины шаблона.
    # Третий текст над {a,b} дополняет 7-буквенный набор генератора.
    size = 100_000
    texts = {name: text[:size] for name, text in texts.items()}
    texts["binary"] = "".join(rng.choices("ab", k=size))
    rows = []
    for text_name, text in texts.items():
        for m in PATTERN_LENGTHS:
            start = rng.randrange(0, len(text) - m + 1)
            pattern = text[start : start + m]
            expected = reference_occurrences(text, pattern)
            assert expected
            for name, search in ALGORITHMS:
                occurrences, comparisons = search(text, pattern)
                assert occurrences == expected, name
                elapsed = bench(search, text, pattern) * 1000
                rows.append(
                    (
                        text_name,
                        len(text),
                        m,
                        pattern,
                        name,
                        len(occurrences),
                        comparisons,
                        elapsed,
                    )
                )
                print(
                    f"{text_name:7} |P|={m:2} {name:12} найдено={len(occurrences):5} "
                    f"сравнений={comparisons:7}, {elapsed:7.3f} мс"
                )
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "lab07_benchmark.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            (
                "text",
                "n",
                "m",
                "pattern",
                "algorithm",
                "occurrences",
                "comparisons",
                "ms",
            )
        )
        writer.writerows(rows)
    plot_results(rows, out_dir)
    print(
        f"Проверены все {len(supplied_patterns)} шаблонов генератора на полных текстах."
    )


def plot_results(rows, out_dir: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = {
        "naive": "Наивный",
        "kmp": "КМП",
        "rabin_karp": "Рабин–Карп",
        "boyer_moore": "Бойер–Мур",
    }
    texts = (
        ("binary", "Алфавит из 2 символов"),
        ("small", "Алфавит из 7 символов"),
        ("natural", "Естественно-подобный"),
    )
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), layout="constrained")
    for col, (text_name, title) in enumerate(texts):
        for row, (metric, ylabel) in enumerate(
            ((6, "Сравнения символов"), (7, "Время, мс"))
        ):
            ax = axes[row, col]
            for name, _ in ALGORITHMS:
                points = [
                    point
                    for point in rows
                    if point[0] == text_name and point[4] == name
                ]
                ax.loglog(
                    [point[2] for point in points],
                    [point[metric] for point in points],
                    "o-",
                    label=labels[name],
                )
            ax.set(
                title=title,
                xlabel="Длина шаблона m",
                ylabel=ylabel,
                xticks=PATTERN_LENGTHS,
            )
            ax.set_xticklabels(PATTERN_LENGTHS)
            ax.xaxis.set_minor_formatter(plt.NullFormatter())
            ax.xaxis.set_minor_locator(plt.NullLocator())
            ax.grid(True, which="major", alpha=0.25)
    axes[0, 0].legend(fontsize=8, loc="best")
    fig.savefig(out_dir / "lab07_comparison.png", dpi=135)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "generated")
    ap.add_argument("--out", type=Path, default=ROOT / "reports" / "lab07")
    ap.add_argument(
        "--check-only", action="store_true", help="только проверка реализаций"
    )
    args = ap.parse_args()
    seed = 30 + args.variant
    self_check(seed)
    if not args.check_only:
        run_benchmarks(seed, args.data, args.out)


if __name__ == "__main__":
    main()
