
from greedy_match import greedy_select_matches


def show_test(test_name, scores, minimum_score=20, limit=5):
    matches = [
        {"item": f"Item {i + 1}", "score": score}
        for i, score in enumerate(scores)
    ]

    result = greedy_select_matches(
        matches,
        minimum_score=minimum_score,
        limit=limit
    )

    result_scores = [match["score"] for match in result]

    print(f"\n{test_name}")
    print("Input scores: ", scores)
    print("Selected:     ", result_scores)


# Test 1: Select the highest-scoring candidates first
show_test("TEST 1: Highest scores first", [50, 90, 30, 70, 40])

# Test 2: Exclude scores below 20
show_test("TEST 2: Minimum score threshold", [10, 80, 15, 40, 5, 20])

# Test 3: Return no results when the list is empty
show_test("TEST 3: Empty list", [])

# Test 4: Return fewer than five when fewer qualify
show_test("TEST 4: Fewer qualifying matches", [10, 15, 60, 5])

# Test 5: Never return more than the specified limit
show_test("TEST 5: Maximum two results", [30, 90, 50, 80], limit=2)
