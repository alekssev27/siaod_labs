# Лабораторные работы 4 и 5

Выполнены лабораторные работы 4 и 5 по варианту 17 (seed 47).

## ЛР 4 — сортировки

- Реализация: `../M2-sorting/attachments/lab04-mergesort-linear-heapsort-starter.py`
- Запуск: `.venv/bin/python M2-sorting/attachments/lab04-mergesort-linear-heapsort-starter.py --variant 17`
- Замеры: `lab04/lab04_benchmark.csv`
- Графики: `lab04/lab04_*.png`

## ЛР 5 — бинарное дерево поиска

- Реализация: `../M3-trees/attachments/lab05-bst-starter.py`
- Запуск: `.venv/bin/python M3-trees/attachments/lab05-bst-starter.py --variant 17`
- Замеры: `lab05/lab05_search_benchmark.csv`
- График: `lab05/lab05_search_benchmark.png`

Подробное объяснение кода и результатов: [`Отчет_ЛР4_ЛР5.docx`](Отчет_ЛР4_ЛР5.docx).

## Лабораторные работы 6–8

Вариант 17 (seed 47). К каждой работе прилагается отчёт с верификацией, графиками и исходными замерами.

- [ЛР 6 — поиск в массивах](lab06/README.md)
- [ЛР 7 — поиск подстрок](lab07/README.md)
- [ЛР 8 — хеш-таблица](lab08/README.md)
- [Текст для защиты ЛР 6–8 (Word)](defense-lab06-08.docx)
- [Защита по исходному коду ЛР 6–8 (Word)](defense-lab06-08-code.docx)

Из каталога `data-structures-and-algorithms`, в окружении с установленными зависимостями:

```bash
python scripts/generate_data.py --variant 17 --only texts
python scripts/generate_data.py --variant 17 --only pairs
python M4-search-and-hashing/attachments/lab06-search-starter.py --variant 17
python M4-search-and-hashing/attachments/lab07-substring-search-starter.py --variant 17
python M4-search-and-hashing/attachments/lab08-hash-table-starter.py --variant 17
```

Каждая программа поддерживает `--check-only` для быстрой проверки алгоритмов и `--out <путь>` для сохранения результатов в другом каталоге. ЛР 7 и 8 читают сгенерированные файлы варианта с проверкой паспорта; каталог можно задать флагом `--data`.

Условия измерений — Apple M2, macOS 15.7.3, CPython 3.14.6, NumPy 2.5.5, Matplotlib 3.11.2. Замеры выполнялись последовательно с питанием от батареи (отклонение от методики курса). Таймер `time.perf_counter()`, после одного прогрева взята медиана пяти повторов. Время подготовки входных данных исключено, время зависит от среды. При подготовке решений использован ИИ, результаты проверены по [методике верификации](../docs/ai-verification.md).
