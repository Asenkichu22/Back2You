
# ==========================================
# LINEAR SEARCH
# ==========================================

def linear_search(items, search_name):

    results = []

    search_name = search_name.strip().lower()

    for item in items:

        if search_name in item.item_name.lower():
            results.append(item)

    return results


# ==========================================
# MERGE SORT
# Sort items alphabetically by name
# ==========================================

def merge_sort(items):

    if len(items) <= 1:
        return items

    middle = len(items) // 2

    left_half = merge_sort(items[:middle])
    right_half = merge_sort(items[middle:])

    return merge(left_half, right_half)


def merge(left, right):

    result = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):

        if left[i].item_name.lower() <= right[j].item_name.lower():
            result.append(left[i])
            i += 1

        else:
            result.append(right[j])
            j += 1

    result.extend(left[i:])
    result.extend(right[j:])

    return result

# ==========================================
# BINARY SEARCH
# Search items by name in an alphabetically
# sorted list
# ==========================================

def binary_search(items, search_name):

    search_name = search_name.strip().lower()

    # Binary search requires sorted items
    sorted_items = merge_sort(items)

    low = 0
    high = len(sorted_items) - 1
    results = []

    while low <= high:

        middle = (low + high) // 2
        current_name = sorted_items[middle].item_name.lower()

        if current_name == search_name:

            # Include all items with the same name
            results.append(sorted_items[middle])

            left = middle - 1
            while (
                left >= 0
                and sorted_items[left].item_name.lower() == search_name
            ):
                results.append(sorted_items[left])
                left -= 1

            right = middle + 1
            while (
                right < len(sorted_items)
                and sorted_items[right].item_name.lower() == search_name
            ):
                results.append(sorted_items[right])
                right += 1

            return results

        elif current_name < search_name:
            low = middle + 1

        else:
            high = middle - 1

    return results


# ==========================================
# INSERTION SORT
# Sort items by date, newest first
# ==========================================

def insertion_sort(items):

    sorted_items = items.copy()

    for i in range(1, len(sorted_items)):

        current_item = sorted_items[i]
        j = i - 1

        while (
            j >= 0
            and sorted_items[j].date < current_item.date
        ):
            sorted_items[j + 1] = sorted_items[j]
            j -= 1

        sorted_items[j + 1] = current_item

    return sorted_items
