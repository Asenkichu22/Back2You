# ==========================================
# LOSTLINK MATCHING SYSTEM
# ==========================================

from stack import Stack
import re

MATERIALS = {
    'leather': {'leather', 'leatherette', 'suede'},
    'silk': {'silk'},
    'cotton': {'cotton', 'denim'},
    'wool': {'wool', 'cashmere'},
    'plastic': {'plastic', 'acrylic'},
    'metal': {'metal', 'steel', 'aluminum', 'aluminium'},
    'wood': {'wood', 'wooden'},
}


def material_groups(description):
    words = set(re.findall(r"[a-z]+", description.lower()))
    return {group for group, terms in MATERIALS.items() if words & terms}


# ==========================================
# EVALUATE EXPRESSION USING STACK
# ==========================================

def evaluate_expression(expression):

    stack = Stack()

    # Split expression into parts
    # Example: "40 + 20 + 20 + 20"
    parts = expression.split()

    for part in parts:

        if part == "+":
            continue

        # Push numbers onto Stack
        stack.push(int(part))

    # Pop numbers and calculate total
    total = 0

    while not stack.is_empty():

        total += stack.pop()

    return total


# ==========================================
# CALCULATE MATCH SCORE
# ==========================================

def calculate_match(lost_item, found_item, location_graph=None):

    # ======================================
    # INDIVIDUAL MATCH SCORES
    # ======================================

    name_match = 0
    category_match = 0
    location_match = 0
    date_match = 0
    description_match = 0


    # ======================================
    # ITEM NAME MATCH
    # ======================================

    if (
        lost_item.item_name.lower().strip()
        == found_item.item_name.lower().strip()
    ):

        name_match = 35


    # ======================================
    # CATEGORY MATCH
    # ======================================

    if (
        lost_item.category.lower().strip()
        == found_item.category.lower().strip()
    ):

        category_match = 15


    # ======================================
    # LOCATION MATCH
    # ======================================

    if (
        lost_item.location.lower().strip()
        == found_item.location.lower().strip()
    ):

        location_match = 20

    # Not an exact match - check if the found item was
    # reported somewhere NEARBY on the campus graph
    # (within 2 hops), using BFS. Nearby locations still
    # earn partial credit instead of zero.
    elif location_graph is not None:

        nearby_locations = location_graph.nearby(
            lost_item.location,
            max_hops=2
        )

        nearby_locations_lower = [
            location.lower().strip() for location in nearby_locations
        ]

        if found_item.location.lower().strip() in nearby_locations_lower:

            location_match = 10


    # ======================================
    # DATE MATCH
    # ======================================

    if lost_item.date == found_item.date:

        date_match = 20

    # Simple token overlap gives description similarity a small, explainable weight.
    lost_words = {word.strip(".,!?;:").lower() for word in lost_item.description.split() if len(word.strip(".,!?;:") ) > 3}
    found_words = {word.strip(".,!?;:").lower() for word in found_item.description.split() if len(word.strip(".,!?;:") ) > 3}
    if lost_words and found_words:
        overlap = len(lost_words & found_words) / len(lost_words | found_words)
        description_match = round(overlap * 10)

    # Material is a useful identifying detail. Reward the same material and
    # penalize an explicit conflict so shared generic words cannot dominate.
    lost_materials = material_groups(lost_item.description)
    found_materials = material_groups(found_item.description)
    if lost_materials and found_materials:
        if lost_materials & found_materials:
            description_match += 15
        elif lost_materials.isdisjoint(found_materials):
            description_match -= 30


    # ======================================
    # CREATE MATCH EXPRESSION
    # ======================================

    expression = (
        str(name_match)
        + " + "
        + str(category_match)
        + " + "
        + str(location_match)
        + " + "
        + str(date_match)
        + " + "
        + str(description_match)
    )


    # ======================================
    # EVALUATE EXPRESSION USING STACK
    # ======================================

    total_score = evaluate_expression(expression)


    # ======================================
    # RETURN FINAL SCORE
    # ======================================

    return max(0, total_score)
