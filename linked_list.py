# ==========================================
# NODE
# ==========================================

class Node:

    def __init__(self, item):
        self.item = item
        self.next = None


# ==========================================
# LINKED LIST
# ==========================================

class LinkedList:

    def __init__(self):
        self.head = None
        self.size = 0

        # Item IDs always increase
        # IDs are never reused after deletion
        self._next_id = 1

    # ==========================================
    # GENERATE NEXT ITEM ID
    # ==========================================

    def next_id(self):

        new_id = self._next_id
        self._next_id += 1

        return new_id

    # ==========================================
    # INSERT
    # ==========================================

    def insert(self, item):

        new_node = Node(item)

        # If list is empty
        if self.head is None:

            self.head = new_node

        else:

            current = self.head

            # Move to the last node
            while current.next is not None:
                current = current.next

            # Connect new node
            current.next = new_node

        self.size += 1

    # ==========================================
    # DELETE
    # ==========================================

    def delete(self, item_id):

        current = self.head
        previous = None

        while current is not None:

            if current.item.item_id == item_id:

                # Deleting first node
                if previous is None:

                    self.head = current.next

                # Deleting middle/last node
                else:

                    previous.next = current.next

                self.size -= 1

                return True

            previous = current
            current = current.next

        return False

    # ==========================================
    # TRAVERSE
    # ==========================================

    def traverse(self):

        items = []

        current = self.head

        while current is not None:

            items.append(current.item)

            current = current.next

        return items

    # ==========================================
    # FIND ITEM
    # ==========================================

    def find(self, item_id):

        current = self.head

        while current is not None:

            if current.item.item_id == item_id:
                return current.item

            current = current.next

        return None

    # ==========================================
    # LENGTH
    # ==========================================

    def __len__(self):

        return self.size