# ==========================================
# STACK USING LINKED LIST
# ==========================================

class StackNode:

    def __init__(self, item):
        self.item = item
        self.next = None


class Stack:

    def __init__(self):
        self.top = None
        self.size = 0

    # ======================================
    # PUSH
    # Add an item to the top of the stack
    # ======================================

    def push(self, item):

        new_node = StackNode(item)

        # New node becomes the top
        new_node.next = self.top
        self.top = new_node

        self.size += 1

    # ======================================
    # POP
    # Remove the most recent item
    # ======================================

    def pop(self):

        if self.top is None:
            return None

        removed_item = self.top.item

        self.top = self.top.next

        self.size -= 1

        return removed_item

    # ======================================
    # PEEK
    # View the top item without removing it
    # ======================================

    def peek(self):

        if self.top is None:
            return None

        return self.top.item

    # ======================================
    # CHECK IF STACK IS EMPTY
    # ======================================

    def is_empty(self):

        return self.top is None

    # ======================================
    # GET STACK SIZE
    # ======================================

    def __len__(self):

        return self.size

if __name__ == "__main__":

    stack = Stack()

    stack.push("Report 1")
    stack.push("Report 2")
    stack.push("Report 3")

    print("Top:", stack.peek())

    print("Removed:", stack.pop())
    print("Removed:", stack.pop())
    print("Removed:", stack.pop())

    print("Stack empty:", stack.is_empty())