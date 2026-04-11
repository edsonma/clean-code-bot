"""Monolithic order processing module.

This module intentionally violates several SOLID principles to serve as
a *before* example for the Clean Code Bot optimizer.

Violations present:
- SRP: OrderProcessor handles validation, pricing, persistence, AND notification.
- OCP: Adding a new discount type requires modifying calculate_total().
- LSP: N/A (no inheritance used).
- ISP: N/A (no interfaces defined).
- DIP: High-level process() method directly instantiates low-level helpers.
"""

import smtplib
import sqlite3
from email.mime.text import MIMEText


class OrderProcessor:
    """Processes customer orders end-to-end."""

    DB_PATH = "orders.db"

    def __init__(self, order: dict):
        self.order = order
        self.total = 0.0

    def validate(self) -> bool:
        if not self.order.get("items"):
            print("Error: order has no items")
            return False
        if not self.order.get("customer_email"):
            print("Error: missing customer email")
            return False
        for item in self.order["items"]:
            if item.get("quantity", 0) <= 0:
                print(f"Error: invalid quantity for {item.get('name')}")
                return False
        return True

    def calculate_total(self) -> float:
        total = 0.0
        for item in self.order["items"]:
            price = item["price"] * item["quantity"]
            if item.get("discount_type") == "percentage":
                price -= price * item.get("discount_value", 0) / 100
            elif item.get("discount_type") == "fixed":
                price -= item.get("discount_value", 0)
            total += price

        if self.order.get("coupon") == "SAVE10":
            total *= 0.9
        elif self.order.get("coupon") == "SAVE20":
            total *= 0.8

        self.total = round(total, 2)
        return self.total

    def save_to_database(self) -> None:
        conn = sqlite3.connect(self.DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS orders "
            "(id INTEGER PRIMARY KEY, email TEXT, total REAL, items TEXT)"
        )
        cursor.execute(
            "INSERT INTO orders (email, total, items) VALUES (?, ?, ?)",
            (self.order["customer_email"], self.total, str(self.order["items"])),
        )
        conn.commit()
        conn.close()

    def send_confirmation_email(self) -> None:
        msg = MIMEText(
            f"Thank you for your order! Your total is ${self.total:.2f}."
        )
        msg["Subject"] = "Order Confirmation"
        msg["From"] = "shop@example.com"
        msg["To"] = self.order["customer_email"]
        with smtplib.SMTP("localhost", 1025) as server:
            server.send_message(msg)

    def process(self) -> bool:
        if not self.validate():
            return False
        self.calculate_total()
        self.save_to_database()
        self.send_confirmation_email()
        print(f"Order processed: ${self.total:.2f}")
        return True
