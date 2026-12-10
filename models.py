
class Item:

    def __init__(
        self,
        item_id,
        item_name,
        category,
        status,
        location,
        date,
        description,
        image_path=None
    ):
        self.item_id = item_id
        self.item_name = item_name
        self.category = category
        self.status = status
        self.location = location
        self.date = date
        self.description = description
        self.image_path = image_path

    def display(self):
        return {
            "id": self.item_id,
            "name": self.item_name,
            "category": self.category,
            "status": self.status,
            "location": self.location,
            "date": self.date,
            "description": self.description,
            "image_path": self.image_path
        }
