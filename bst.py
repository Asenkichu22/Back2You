# ==========================================
# BINARY SEARCH TREE
# Indexes items by DATE for efficient
# chronological lookup and traversal
# ==========================================

class BSTNode:

    def __init__(self, key, item):

        self.key = key

        # Multiple items can share the same date,
        # so each node holds a list of items
        self.items = [item]

        self.left = None
        self.right = None


class BST:

    def __init__(self):
        self.root = None

    # ======================================
    # INSERT
    # ======================================

    def insert(self, key, item):

        self.root = self._insert(self.root, key, item)

    def _insert(self, node, key, item):

        # Empty spot found, create new node
        if node is None:
            return BSTNode(key, item)

        if key == node.key:

            # Same date, add to existing node's list
            node.items.append(item)

        elif key < node.key:

            node.left = self._insert(node.left, key, item)

        else:

            node.right = self._insert(node.right, key, item)

        return node

    # ======================================
    # SEARCH
    # Returns list of items stored at that key
    # (empty list if the key does not exist)
    # ======================================

    def search(self, key):

        node = self._search(self.root, key)

        if node is None:
            return []

        return node.items

    def _search(self, node, key):

        if node is None:
            return None

        if key == node.key:
            return node

        if key < node.key:
            return self._search(node.left, key)

        return self._search(node.right, key)

    # ======================================
    # DELETE ONE ITEM
    # Removes a single item (by item_id) from
    # whichever node holds the given key. If
    # that empties the node, remove the node
    # itself using standard BST deletion.
    # ======================================

    def delete(self, key, item_id):

        node = self._search(self.root, key)

        if node is None:
            return False

        before = len(node.items)

        node.items = [
            existing_item for existing_item in node.items
            if existing_item.item_id != item_id
        ]

        removed = len(node.items) < before

        # Node has no items left, remove it from the tree
        if removed and len(node.items) == 0:
            self.root = self._delete_node(self.root, key)

        return removed

    def _delete_node(self, node, key):

        if node is None:
            return None

        if key < node.key:
            node.left = self._delete_node(node.left, key)

        elif key > node.key:
            node.right = self._delete_node(node.right, key)

        else:

            # Node with one child or no child
            if node.left is None:
                return node.right

            if node.right is None:
                return node.left

            # Node with two children:
            # find inorder successor (smallest in right subtree)
            successor = node.right

            while successor.left is not None:
                successor = successor.left

            node.key = successor.key
            node.items = successor.items

            node.right = self._delete_node(node.right, successor.key)

        return node

    # ======================================
    # RANGE QUERY
    # Returns all items with a key between
    # low and high (inclusive), skipping any
    # subtree that provably can't contain a
    # match instead of visiting every node
    # ======================================

    def range_query(self, low, high):

        result = []
        self._range_query(self.root, low, high, result)
        return result

    def _range_query(self, node, low, high, result):

        if node is None:
            return

        # Only look left if there could be
        # smaller keys still >= low in there
        if node.key > low:
            self._range_query(node.left, low, high, result)

        # This node itself is in range
        if low <= node.key <= high:
            result.extend(node.items)

        # Only look right if there could be
        # larger keys still <= high in there
        if node.key < high:
            self._range_query(node.right, low, high, result)

    # ======================================
    # INORDER TRAVERSAL
    # Left, Node, Right -> ascending date order
    # ======================================

    def inorder(self):

        result = []
        self._inorder(self.root, result)
        return result

    def _inorder(self, node, result):

        if node is None:
            return

        self._inorder(node.left, result)

        for item in node.items:
            result.append(item)

        self._inorder(node.right, result)

    # ======================================
    # PREORDER TRAVERSAL
    # Node, Left, Right
    # ======================================

    def preorder(self):

        result = []
        self._preorder(self.root, result)
        return result

    def _preorder(self, node, result):

        if node is None:
            return

        for item in node.items:
            result.append(item)

        self._preorder(node.left, result)
        self._preorder(node.right, result)

    # ======================================
    # POSTORDER TRAVERSAL
    # Left, Right, Node
    # ======================================

    def postorder(self):

        result = []
        self._postorder(self.root, result)
        return result

    def _postorder(self, node, result):

        if node is None:
            return

        self._postorder(node.left, result)
        self._postorder(node.right, result)

        for item in node.items:
            result.append(item)