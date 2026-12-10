
import time
from types import SimpleNamespace

from search_sort import (
    linear_search,
    binary_search,
    merge_sort,
    insertion_sort
)


# Create sample items for testing
def create_sample_items(size):

    items = []

    for i in range(size):

        item = SimpleNamespace(
            item_name=f"Equipment {size - i:05d}",
            date=f"2026-01-{(i % 28) + 1:02d}"
        )

        items.append(item)

    return items


# Measure average execution time
def measure_time(function, *args):

    repetitions = 5
    start = time.perf_counter()

    for _ in range(repetitions):
        function(*args)

    end = time.perf_counter()

    return (end - start) / repetitions


# Compare algorithms at different data sizes
def run_performance_test():

    data_sizes = [100, 500, 1000, 2000]

    print("\nBACK2YOU - PHASE 3 PERFORMANCE COMPARISON")
    print("=" * 76)

    print(
        f"{'Items':<10}"
        f"{'Linear Search':<17}"
        f"{'Binary Search':<17}"
        f"{'Merge Sort':<17}"
        f"{'Insertion Sort':<17}"
    )

    print("-" * 76)

    for size in data_sizes:

        items = create_sample_items(size)

        # Search for an item that exists
        search_name = items[size // 2].item_name

        linear_time = measure_time(
            linear_search, items, search_name
        )

        binary_time = measure_time(
            binary_search, items, search_name
        )

        merge_time = measure_time(
            merge_sort, items
        )

        insertion_time = measure_time(
            insertion_sort, items
        )

        print(
            f"{size:<10}"
            f"{linear_time * 1000:<17.4f}"
            f"{binary_time * 1000:<17.4f}"
            f"{merge_time * 1000:<17.4f}"
            f"{insertion_time * 1000:<17.4f}"
        )

    print("-" * 76)
    print("Execution times are average milliseconds per operation.")
    print("Binary search time includes the sorting done inside its function.")


if __name__ == "__main__":
    run_performance_test()
