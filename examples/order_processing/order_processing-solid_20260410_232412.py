import smtplib
import sqlite3
from email.mime.text import MIMEText
from abc import ABC, abstractmethod

class OrderValidator:
    """Validates customer orders. (SRP)"""
    def validate(self, order: dict) -> bool:
        """Validates the order."""
        if not order.get("items"):
            print("Error: order has no items")
            return False
        if not order.get("customer_email"):
            print("Error: missing customer email")
            return False
        for item in order["items"]:
            if item.get("quantity", 0) <= 0:
                print(f"Error: invalid quantity for {item.get('name')}")
                return False
        return True

class DiscountCalculator(ABC):
    """Calculates discounts for orders. (OCP)"""
    @abstractmethod
    def calculate_discount(self, item: dict) -> float:
        """Calculates the discount for the item."""
        pass

class PercentageDiscountCalculator(DiscountCalculator):
    """Calculates percentage discounts for orders. (OCP)"""
    def calculate_discount(self, item: dict) -> float:
        """Calculates the percentage discount for the item."""
        return item["price"] * item["quantity"] * item.get("discount_value", 0) / 100

class FixedDiscountCalculator(DiscountCalculator):
    """Calculates fixed discounts for orders. (OCP)"""
    def calculate_discount(self, item: dict) -> float:
        """Calculates the fixed discount for the item."""
        return item.get("discount_value", 0)

class CouponCalculator(ABC):
    """Calculates coupon discounts for orders. (OCP)"""
    @abstractmethod
    def calculate_coupon_discount(self, order: dict) -> float:
        """Calculates the coupon discount for the order."""
        pass

class Save10CouponCalculator(CouponCalculator):
    """Calculates SAVE10 coupon discounts for orders. (OCP)"""
    def calculate_coupon_discount(self, order: dict) -> float:
        """Calculates the SAVE10 coupon discount for the order."""
        return 0.1

class Save20CouponCalculator(CouponCalculator):
    """Calculates SAVE20 coupon discounts for orders. (OCP)"""
    def calculate_coupon_discount(self, order: dict) -> float:
        """Calculates the SAVE20 coupon discount for the order."""
        return 0.2

class OrderPricer:
    """Calculates the total price of an order. (OCP)"""
    def __init__(self, discount_calculator: DiscountCalculator, coupon_calculator: CouponCalculator):
        self.discount_calculator = discount_calculator
        self.coupon_calculator = coupon_calculator

    def calculate_total(self, order: dict) -> float:
        """Calculates the total price of the order."""
        total = 0.0
        for item in order["items"]:
            price = item["price"] * item["quantity"]
            discount = self.discount_calculator.calculate_discount(item)
            price -= discount
            total += price
        coupon_discount = self.coupon_calculator.calculate_coupon_discount(order)
        total *= (1 - coupon_discount)
        return round(total, 2)

class DatabaseConnection(ABC):
    """Interface for database connections. (DIP)"""
    @abstractmethod
    def connect(self) -> None:
        """Connects to the database."""
        pass

    @abstractmethod
    def execute(self, query: str, params: tuple) -> None:
        """Executes a query on the database."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Closes the database connection."""
        pass

class SQLiteDatabaseConnection(DatabaseConnection):
    """SQLite database connection implementation. (DIP)"""
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None

    def connect(self) -> None:
        """Connects to the SQLite database."""
        self.conn = sqlite3.connect(self.db_path)

    def execute(self, query: str, params: tuple) -> None:
        """Executes a query on the SQLite database."""
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        self.conn.commit()

    def close(self) -> None:
        """Closes the SQLite database connection."""
        self.conn.close()

class OrderSaver:
    """Saves orders to the database. (DIP)"""
    def __init__(self, database_connection: DatabaseConnection):
        self.database_connection = database_connection

    def save(self, order: dict, total: float) -> None:
        """Saves the order to the database."""
        self.database_connection.connect()
        self.database_connection.execute(
            "CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, email TEXT, total REAL, items TEXT)",
            ()
        )
        self.database_connection.execute(
            "INSERT INTO orders (email, total, items) VALUES (?, ?, ?)",
            (order["customer_email"], total, str(order["items"]))
        )
        self.database_connection.close()

class OrderNotifier:
    """Sends confirmation emails for orders. (SRP)"""
    def send_confirmation_email(self, order: dict, total: float) -> None:
        """Sends a confirmation email for the order."""
        msg = MIMEText(
            f"Thank you for your order! Your total is ${total:.2f}."
        )
        msg["Subject"] = "Order Confirmation"
        msg["From"] = "shop@example.com"
        msg["To"] = order["customer_email"]
        with smtplib.SMTP("localhost", 1025) as server:
            server.send_message(msg)

class OrderProcessor:
    """Processes customer orders end-to-end. (SRP)"""
    def __init__(self, order_validator: OrderValidator, order_pricer: OrderPricer, order_saver: OrderSaver, order_notifier: OrderNotifier):
        self.order_validator = order_validator
        self.order_pricer = order_pricer
        self.order_saver = order_saver
        self.order_notifier = order_notifier

    def process(self, order: dict) -> bool:
        """Processes the order."""
        if not self.order_validator.validate(order):
            return False
        total = self.order_pricer.calculate_total(order)
        self.order_saver.save(order, total)
        self.order_notifier.send_confirmation_email(order, total)
        print(f"Order processed: ${total:.2f}")
        return True

# Example usage:
order = {
    "items": [
        {"name": "Item 1", "price": 10.0, "quantity": 2},
        {"name": "Item 2", "price": 20.0, "quantity": 1}
    ],
    "customer_email": "customer@example.com"
}

order_validator = OrderValidator()
discount_calculator = PercentageDiscountCalculator()
coupon_calculator = Save10CouponCalculator()
order_pricer = OrderPricer(discount_calculator, coupon_calculator)
database_connection = SQLiteDatabaseConnection("orders.db")
order_saver = OrderSaver(database_connection)
order_notifier = OrderNotifier()
order_processor = OrderProcessor(order_validator, order_pricer, order_saver, order_notifier)

order_processor.process(order)
