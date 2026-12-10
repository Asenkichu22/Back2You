
from models import Item

from search_sort import (
    linear_search,
    binary_search,
    merge_sort,
    insertion_sort
)

# Create sample items
items = [
    Item(1, "Travel Bag", "Bag", "LOST",
         "Central Library", "2026-10-10", "Blue travel bag"),

    Item(2, "Black Backpack", "Bag", "FOUND",
         "Student Center", "2026-10-12", "Black backpack"),

    Item(3, "Water Bottle", "Bottle", "LOST",
         "Cafeteria", "2026-10-11", "Steel bottle"),

    Item(4, "Black Backpack", "Bag", "LOST",
         "Lecture Hall A", "2026-10-09", "Backpack with books")
]

# Test Linear Search
print("\n--- LINEAR SEARCH ---")
results = linear_search(items, "bag")

for item in results:
    print(item.item_name)

# Test Binary Search
print("\n--- BINARY SEARCH ---")
results = binary_search(items, "Black Backpack")

for item in results:
    print(item.item_name, "-", item.status)

# Test Merge Sort
print("\n--- MERGE SORT: A-Z ---")
results = merge_sort(items)

for item in results:
    print(item.item_name)

# Test Insertion Sort
print("\n--- INSERTION SORT: NEWEST FIRST ---")
results = insertion_sort(items)

for item in results:
    print(item.date, "-", item.item_name)
