#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 8. Хеш-таблица с отдельным цепочечным хешированием.

Запуск: python lab08-hash-table-starter.py --variant N
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import string
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Хеш-функции для строковых ключей
# ---------------------------------------------------------------------------

P = 31  # основание полинома (простое число, близкое к размеру алфавита)


def poly_hash(key: str, mod: int) -> int:
    """Полиномиальный хеш строки по модулю mod.

    h(s) = (s[0]·P^(k-1) + s[1]·P^(k-2) + … + s[k-1]) mod mod,
    где s[i] — код символа (ord). Ожидаемое свойство: равномерное
    распределение ключей по бакетам (обосновать в отчёте).
    """
    if mod <= 0:
        raise ValueError("mod должен быть положительным")
    value = 0
    for character in key:
        value = (value * P + ord(character)) % mod
    return value


def bad_hash(key: str, mod: int) -> int:
    """Заведомо плохая хеш-функция: только первый символ ключа.

    Все ключи с общим первым символом попадают в один бакет — используется
    в эксперименте с гистограммой длин цепочек как контрпример.
    """
    return (ord(key[0]) if key else 0) % mod


# ---------------------------------------------------------------------------
# 2. Хеш-таблица с отдельными цепочками
# ---------------------------------------------------------------------------


class HashTable:
    """Хеш-таблица: бакеты — списки пар (ключ, значение) (отдельные цепочки).

    Инварианты (проверяются в check_invariants):
      1) каждая пара лежит в бакете с индексом hash_fn(ключ, число бакетов);
      2) сумма длин всех цепочек равна len(таблицы);
      3) ключи внутри таблицы не повторяются.
    """

    INITIAL_CAPACITY = 8

    def __init__(
        self,
        capacity: int = INITIAL_CAPACITY,
        hash_fn=poly_hash,
        max_load_factor: float = 0.75,
    ) -> None:
        if capacity <= 0 or math.isnan(max_load_factor) or max_load_factor <= 0:
            raise ValueError("Ёмкость и порог загрузки должны быть положительными")
        self._buckets: list[list[tuple[str, object]]] = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        # max_load_factor=float("inf") отключает rehash — нужно в эксперименте,
        # где коэффициент загрузки задаётся вручную
        self._max_load_factor = max_load_factor

    def _bucket_index(self, key: str) -> int:
        """Индекс бакета для ключа при текущем числе бакетов."""
        return self._hash_fn(key, len(self._buckets))

    @property
    def load_factor(self) -> float:
        """Коэффициент загрузки α = размер / число бакетов."""
        return self._size / len(self._buckets)

    def put(self, key: str, value: object) -> None:
        """Вставить либо обновить пару; ожидаемое амортизированное O(1)."""
        chain = self._buckets[self._bucket_index(key)]
        for index, (stored, _) in enumerate(chain):
            if stored == key:
                chain[index] = (key, value)
                return
        chain.append((key, value))
        self._size += 1
        while self.load_factor > self._max_load_factor:
            self._rehash()

    def get(self, key: str, default: object = None) -> object:
        """Вернуть значение по ключу или default, если ключа нет."""
        for stored, value in self._buckets[self._bucket_index(key)]:
            if stored == key:
                return value
        return default

    def delete(self, key: str) -> None:
        """Удалить ключ; если ключа нет — возбудить KeyError."""
        chain = self._buckets[self._bucket_index(key)]
        for index, (stored, _) in enumerate(chain):
            if stored == key:
                del chain[index]
                self._size -= 1
                return
        raise KeyError(key)

    def __len__(self) -> int:
        return self._size

    def _rehash(self) -> None:
        """Удвоить число бакетов и перераспределить все имеющиеся пары."""
        old = self._buckets
        self._buckets = [[] for _ in range(2 * len(old))]
        for chain in old:
            for pair in chain:
                self._buckets[self._bucket_index(pair[0])].append(pair)

    def chain_lengths(self) -> list[int]:
        """Длины всех цепочек — сырьё для гистограммы."""
        return [len(bucket) for bucket in self._buckets]


# ---------------------------------------------------------------------------
# 3. Верификация: инварианты, граничные случаи, сверка с dict
# ---------------------------------------------------------------------------


def check_invariants(table: HashTable) -> None:
    """Программная проверка инвариантов таблицы (см. docstring HashTable)."""
    n_buckets = len(table._buckets)
    seen: set[str] = set()
    for i, bucket in enumerate(table._buckets):
        for key, _value in bucket:
            assert (
                table._hash_fn(key, n_buckets) == i
            ), f"ключ {key!r} лежит не в своём бакете"
            assert key not in seen, f"ключ {key!r} встречается дважды"
            seen.add(key)
    assert sum(table.chain_lengths()) == len(
        table
    ), "сумма длин цепочек не равна размеру таблицы"


def random_keys(rng: random.Random, n: int, length: int = 8) -> list[str]:
    """Различные случайные строки в воспроизводимом порядке генерации."""
    if n < 0 or length < 0 or n > len(string.ascii_lowercase) ** length:
        raise ValueError("Невозможно сгенерировать столько уникальных строк")
    seen: set[str] = set()
    keys = []
    while len(keys) < n:
        key = "".join(rng.choices(string.ascii_lowercase, k=length))
        if key not in seen:
            seen.add(key)
            keys.append(key)
    return keys


def self_check(seed: int = 47) -> None:
    """Граничные и типовые случаи + сверка поведения с эталоном dict."""
    t = HashTable()
    assert len(t) == 0
    assert t.get("нет") is None  # отсутствующий ключ -> default
    t.put("a", 1)
    t.put("a", 2)  # обновление значения, а не дубликат
    assert len(t) == 1 and t.get("a") == 2
    t.delete("a")
    assert len(t) == 0
    try:
        t.delete("a")
        raise AssertionError("delete отсутствующего ключа обязан дать KeyError")
    except KeyError:
        pass

    # rehash: после массовой вставки α не превышает порога, ключи не теряются
    t = HashTable()
    rng = random.Random(seed)
    grown_keys = random_keys(rng, 100)
    for index, key in enumerate(grown_keys):
        t.put(key, index)
    assert all(t.get(key) == i for i, key in enumerate(grown_keys))
    assert len(t._buckets) > HashTable.INITIAL_CAPACITY
    assert len(t) == 100 and t.load_factor <= t._max_load_factor
    check_invariants(t)

    # сверка с dict на последовательности случайных операций
    t, etalon = HashTable(), {}
    keys = random_keys(rng, 40)
    for step in range(2000):
        key, op = rng.choice(keys), rng.random()
        if op < 0.5:
            value = rng.randint(0, 999)
            t.put(key, value)
            etalon[key] = value
        elif op < 0.8:
            assert t.get(key, -1) == etalon.get(key, -1)
        elif key in etalon:
            t.delete(key)
            del etalon[key]
        else:
            try:
                t.delete(key)
            except KeyError:
                pass
            else:
                raise AssertionError("Отсутствующее удаление должно дать KeyError")
        assert len(t) == len(etalon)
        if step % 50 == 0:
            check_invariants(t)
            assert all(t.get(key, -1) == etalon.get(key, -1) for key in keys)
    check_invariants(t)
    assert {key: value for chain in t._buckets for key, value in chain} == etalon

    collisions = HashTable(capacity=1, hash_fn=bad_hash)
    for index in range(30):
        collisions.put(f"a{index}", index)
    collisions.put("", None)
    collisions.put("я🙂", 42)
    assert collisions.get("", -1) is None and collisions.get("я🙂") == 42
    collisions.delete("a15")
    assert all(collisions.get(f"a{i}") == i for i in range(30) if i != 15)
    assert collisions.get("a15", -1) == -1
    check_invariants(collisions)
    print("self_check: OK (2000 случайных операций, rehash, коллизии и Unicode)")


# ---------------------------------------------------------------------------
# 4. Эксперимент: гистограмма длин цепочек для двух хеш-функций
# ---------------------------------------------------------------------------


ROOT = Path(__file__).resolve().parents[2]
ALPHAS = [0.1, 0.25, 0.5, 0.75, 1.0, 2.0]
CAPACITY = 4096
N_PROBES = 1000
N_INSERTS = 128
REPEATS = 5


def read_keys(data_dir: Path, variant: int) -> list[str]:
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    if (
        manifest["variant"] != variant
        or manifest["seed"] != 30 + variant
        or "pairs" not in manifest["sets"]
    ):
        raise ValueError(
            "Сгенерируйте ключи нужного варианта: scripts/generate_data.py --only pairs"
        )
    # Генератор даёт 100 000 обращений с повторами; порядок первых
    # вхождений сохраняется для детерминированного набора различных ключей.
    return list(
        dict.fromkeys(
            (data_dir / "pairs_keys.txt").read_text(encoding="utf-8").splitlines()
        )
    )


def chain_length_experiment(
    seed: int, keys: list[str], out_dir: Path, n_keys: int = 2000, capacity: int = 512
) -> None:
    rng = random.Random(seed)
    sample = rng.sample(keys, n_keys)
    rows = []
    for name, fn in (("poly_hash", poly_hash), ("bad_hash", bad_hash)):
        table = HashTable(capacity=capacity, hash_fn=fn, max_load_factor=float("inf"))
        for key in sample:
            table.put(key, 0)
        check_invariants(table)
        lengths = table.chain_lengths()
        rows.extend((name, index, length) for index, length in enumerate(lengths))
        print(
            f"{name}: max цепочка = {max(lengths)}, пустых = {lengths.count(0)} из {capacity}"
        )
    with (out_dir / "lab08_chains.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("hash", "bucket", "length"))
        writer.writerows(rows)
    plot_chains(rows, out_dir)


def bench(fn, setup=lambda: None) -> float:
    """Прогрев и медиана пяти запусков; подготовка состояния вне таймера."""
    fn(setup())
    times = []
    for _ in range(REPEATS):
        instance = setup()
        start = time.perf_counter()
        fn(instance)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def make_table(keys: list[str]) -> HashTable:
    table = HashTable(capacity=CAPACITY, max_load_factor=float("inf"))
    for key in keys:
        table.put(key, 0)
    return table


def run_benchmarks(seed: int, key_pool: list[str], out_dir: Path) -> None:
    rng = random.Random(seed)
    rows = []
    for target_alpha in ALPHAS:
        n = int(CAPACITY * target_alpha)
        sample = rng.sample(key_pool, n + N_INSERTS)
        keys, insert_keys = sample[:n], sample[n:]
        # Эти ключи гарантированно отсутствуют: префикс другой.
        probes = [rng.choice(keys) for _ in range(N_PROBES // 2)]
        probes += [f"missing_{i}" for i in range(N_PROBES // 2)]
        rng.shuffle(probes)
        updates = [rng.choice(keys) for _ in range(N_PROBES)]

        def make_dict():
            return dict.fromkeys(keys, 0)

        def probe_table(table):
            for key in probes:
                table.get(key)

        def probe_dict(etalon):
            for key in probes:
                etalon.get(key)

        def update_table(table):
            for key in updates:
                table.put(key, 1)

        def update_dict(etalon):
            for key in updates:
                etalon[key] = 1

        def insert_table(table):
            for key in insert_keys:
                table.put(key, 1)

        def insert_dict(etalon):
            for key in insert_keys:
                etalon[key] = 1

        operations = (
            ("get", probe_table, probe_dict, N_PROBES),
            ("put_update", update_table, update_dict, N_PROBES),
            ("put_insert", insert_table, insert_dict, N_INSERTS),
        )
        for operation, table_run, dict_run, count in operations:
            table_time = bench(table_run, lambda: make_table(keys)) * 1e6 / count
            dict_time = bench(dict_run, make_dict) * 1e6 / count
            rows.append(
                (target_alpha, n / CAPACITY, n, operation, table_time, dict_time)
            )
            print(
                f"α={n / CAPACITY:5.3f} {operation:10} HashTable={table_time:.3f} мкс, dict={dict_time:.3f} мкс"
            )
    with (out_dir / "lab08_benchmark.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            (
                "target_alpha",
                "actual_alpha",
                "keys",
                "operation",
                "hash_table_us",
                "dict_us",
            )
        )
        writer.writerows(rows)
    plot_benchmark(rows, out_dir)


def plot_chains(rows, out_dir: Path) -> None:
    from collections import Counter
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, (name, title) in zip(
        axes, (("poly_hash", "Полиномиальный хеш"), ("bad_hash", "Хеш первого символа"))
    ):
        counts = Counter(row[2] for row in rows if row[0] == name)
        lengths = sorted(counts)
        ax.bar(
            range(len(lengths)), [counts[length] for length in lengths], color="#32638a"
        )
        ax.set(
            title=title,
            xlabel="Длина цепочки",
            ylabel="Количество бакетов",
            xticks=range(len(lengths)),
            xticklabels=lengths,
            yscale="log",
        )
        ax.grid(axis="y", alpha=0.25)
    fig.savefig(out_dir / "lab08_chains.png", dpi=135)
    plt.close(fig)


def plot_benchmark(rows, out_dir: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(11, 4), layout="constrained")
    for ax, (operation, title) in zip(
        axes,
        (
            ("get", "get (50% попаданий)"),
            ("put_update", "put (обновление)"),
            ("put_insert", "put (новый ключ)"),
        ),
    ):
        points = [row for row in rows if row[3] == operation]
        for metric, label in ((4, "HashTable"), (5, "dict")):
            ax.plot(
                [row[1] for row in points],
                [row[metric] for row in points],
                "o-",
                label=label,
            )
        ax.set(
            title=title,
            xlabel="Коэффициент загрузки α",
            ylabel="Время, мкс/операция",
            yscale="log",
        )
        ax.grid(True, which="major", alpha=0.25)
    axes[0].legend()
    fig.savefig(out_dir / "lab08_load.png", dpi=135)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "generated")
    ap.add_argument("--out", type=Path, default=ROOT / "reports" / "lab08")
    ap.add_argument(
        "--check-only", action="store_true", help="только проверка реализаций"
    )
    args = ap.parse_args()
    seed = 30 + args.variant
    self_check(seed)
    if not args.check_only:
        key_pool = read_keys(args.data, args.variant)
        args.out.mkdir(parents=True, exist_ok=True)
        chain_length_experiment(seed, key_pool, args.out)
        run_benchmarks(seed, key_pool, args.out)


if __name__ == "__main__":
    main()
