# ==========================================
# QUEUE USING LINKED LIST
# ==========================================

class QueueNode:

    def __init__(self, item):
        self.item = item
        self.next = None


class Queue:

    def __init__(self):
        self.front = None
        self.rear = None
        self.size = 0

    # ======================================
    # ENQUEUE
    # Add an item to the rear
    # ======================================

    def enqueue(self, item):

        new_node = QueueNode(item)

        # If queue is empty
        if self.rear is None:

            self.front = new_node
            self.rear = new_node

        else:

            self.rear.next = new_node
            self.rear = new_node

        self.size += 1

    # ======================================
    # DEQUEUE
    # Remove the item from the front
    # ======================================

    def dequeue(self):

        if self.front is None:
            return None

        removed_item = self.front.item

        self.front = self.front.next

        # If queue becomes empty
        if self.front is None:
            self.rear = None

        self.size -= 1

        return removed_item

    # ======================================
    # PEEK
    # View the first item
    # ======================================

    def peek(self):

        if self.front is None:
            return None

        return self.front.item

    # ======================================
    # CHECK IF QUEUE IS EMPTY
    # ======================================

    def is_empty(self):

        return self.front is None

    # ======================================
    # GET QUEUE SIZE
    # ======================================

    def __len__(self):

        return self.size
