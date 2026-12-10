
def greedy_select_matches(matches, minimum_score=20, limit=5):
    """
    Greedily select the highest-scoring possible matches.

    matches: list of dictionaries containing 'item' and 'score'
    minimum_score: lowest score to consider a possible match
    limit: maximum number of matches to return
    """

    remaining = list(matches)
    selected = []

    while remaining and len(selected) < limit:

        # Find the highest-scoring remaining candidate.
        best_index = 0

        for index in range(1, len(remaining)):
            if remaining[index]["score"] > remaining[best_index]["score"]:
                best_index = index

        # Remove the best candidate from the remaining list.
        best_match = remaining.pop(best_index)

        # Ignore candidates below the minimum score.
        if best_match["score"] < minimum_score:
            break

        selected.append(best_match)

    return selected
