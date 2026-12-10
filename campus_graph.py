# ==========================================
# CAMPUS GRAPH
# Adjacency-list graph of campus locations,
# used to find "nearby" locations when a
# lost item has no exact-location match
# ==========================================

class Graph:

    def __init__(self):

        # Adjacency list: { location: [neighboring locations] }
        self.adjacency = {}

    # ======================================
    # ADD LOCATION
    # ======================================

    def add_location(self, name):

        if name not in self.adjacency:
            self.adjacency[name] = []

    # ======================================
    # ADD EDGE
    # Campus paths are two-way
    # ======================================

    def add_edge(self, location_a, location_b):

        self.add_location(location_a)
        self.add_location(location_b)

        self.adjacency[location_a].append(location_b)
        self.adjacency[location_b].append(location_a)

    # ======================================
    # BFS
    # Returns locations in breadth-first order,
    # each paired with its distance (in hops)
    # from the starting location
    # ======================================

    def bfs(self, start):

        if start not in self.adjacency:
            return []

        visited = {start}
        queue = [(start, 0)]
        order = []

        while queue:

            location, distance = queue.pop(0)
            order.append((location, distance))

            for neighbor in self.adjacency[location]:

                if neighbor not in visited:

                    visited.add(neighbor)
                    queue.append((neighbor, distance + 1))

        return order

    # ======================================
    # DFS
    # Returns locations in depth-first order
    # ======================================

    def dfs(self, start):

        if start not in self.adjacency:
            return []

        visited = set()
        order = []

        self._dfs_visit(start, visited, order)

        return order

    def _dfs_visit(self, location, visited, order):

        visited.add(location)
        order.append(location)

        for neighbor in self.adjacency[location]:

            if neighbor not in visited:
                self._dfs_visit(neighbor, visited, order)

    # ======================================
    # NEARBY LOCATIONS
    # Locations within max_hops of start,
    # built on top of BFS
    # ======================================

    def nearby(self, start, max_hops=2):

        return [
            location for location, distance in self.bfs(start)
            if 0 < distance <= max_hops
        ]


# ==========================================
# BUILD THE CAMPUS MAP
# A simple, fixed layout of common campus
# locations connected by walking paths
# ==========================================

def build_campus_graph():

    graph = Graph()

    graph.add_edge("Central Library", "Student Center")
    graph.add_edge("Central Library", "Lecture Hall A")
    graph.add_edge("Student Center", "Cafeteria")
    graph.add_edge("Student Center", "Bookstore")
    graph.add_edge("Cafeteria", "Gym")
    graph.add_edge("Lecture Hall A", "Lecture Hall B")
    graph.add_edge("Lecture Hall B", "Science Building")
    graph.add_edge("Gym", "Sports Field")
    graph.add_edge("Bookstore", "Dormitory")
    graph.add_edge("Dormitory", "Parking Lot")
    graph.add_edge("Science Building", "Parking Lot")

    return graph