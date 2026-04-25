from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData
from sqlalchemy.ext.associationproxy import association_proxy
from marshmallow import Schema, fields

metadata = MetaData(
    naming_convention={
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    }
)

db = SQLAlchemy(metadata=metadata)


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String)

    # A Customer can have many Review objects.
    # back_populates connects this relationship to Review.customer below.
    reviews = db.relationship("Review", back_populates="customer")

    # Association proxy lets us access customer.items directly,
    # even though the real connection goes through customer.reviews -> review.item.
    items = association_proxy("reviews", "item")

    def __repr__(self):
        return f"<Customer {self.id}, {self.name}>"


class Item(db.Model):
    __tablename__ = "items"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String)
    price = db.Column(db.Float)

    # An Item can have many Review objects.
    # This matches Review.item below.
    reviews = db.relationship("Review", back_populates="item")

    # This lets us access item.customers directly,
    # even though customers are connected through reviews.
    customers = association_proxy("reviews", "customer")

    def __repr__(self):
        return f"<Item {self.id}, {self.name}, {self.price}>"


class Review(db.Model):
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    comment = db.Column(db.String)

    # These foreign keys store the actual database links.
    # Each review belongs to one customer and one item.
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"))
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"))

    # These relationships let Python access the full related objects,
    # not just the foreign key id values.
    customer = db.relationship("Customer", back_populates="reviews")
    item = db.relationship("Item", back_populates="reviews")

    def __repr__(self):
        return (
            f"<Review {self.id}, Customer {self.customer_id}, "
            f"Item {self.item_id}, {self.comment}>"
        )


class CustomerSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.String()

    # Nested ReviewSchema means serialized customers can include their reviews.
    # exclude=("customer",) prevents an infinite loop: customer -> reviews -> customer -> reviews...
    reviews = fields.Nested(lambda: ReviewSchema(exclude=("customer",)), many=True)

    # This serializes the association_proxy customer.items.
    # exclude=("customers",) prevents item -> customers -> items recursion.
    items = fields.Nested(lambda: ItemSchema(exclude=("customers",)), many=True)


class ItemSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.String()
    price = fields.Float()

    # Include all reviews for this item,
    # but exclude "item" from each review to avoid looping back.
    reviews = fields.Nested(lambda: ReviewSchema(exclude=("item",)), many=True)

    # Include customers connected to this item through reviews.
    # We exclude nested items/reviews to keep the JSON from getting too deep.
    customers = fields.Nested(lambda: CustomerSchema(exclude=("items", "reviews",)), many=True)


class ReviewSchema(Schema):
    id = fields.Int(dump_only=True)
    comment = fields.String()

    # Each review can include its customer,
    # but we exclude that customer's reviews/items to avoid circular nesting.
    customer = fields.Nested(lambda: CustomerSchema(exclude=("reviews", "items",)))

    # Each review can include its item,
    # but we exclude that item's reviews/customers to avoid circular nesting.
    item = fields.Nested(lambda: ItemSchema(exclude=("reviews", "customers",)))