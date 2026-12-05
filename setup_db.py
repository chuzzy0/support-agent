import os
import psycopg
from dotenv import load_dotenv

load_dotenv()


def init_db():
    conn = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)

    conn.execute("DROP TABLE IF EXISTS support_tickets")
    conn.execute("DROP TABLE IF EXISTS orders")

    conn.execute("""
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer_name TEXT NOT NULL,
            product_name TEXT NOT NULL,
            amount_ngn INT NOT NULL,
            status TEXT NOT NULL,
            days_since_delivery INT,
            has_protector BOOLEAN NOT NULL DEFAULT TRUE
        )
    """)

    conn.execute("""
        CREATE TABLE support_tickets (
            ticket_id SERIAL PRIMARY KEY,
            customer_name TEXT NOT NULL,
            order_id TEXT NOT NULL,
            issue_summary TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'OPEN'
        )
    """)

    sample_orders = [
        (
            "AX-1001",
            "Chinedu Okafor",
            "Axon Orthopedic Firm (King)",
            245000,
            "DELIVERED",
            18,
            True,
        ),
        (
            "AX-1002",
            "Amina Bello",
            "Axon Essential Foam (Double)",
            128500,
            "IN_TRANSIT",
            None,
            True,
        ),
        (
            "AX-1003",
            "Tunde Adeyemi",
            "Axon Orthopedic Plus (Super King)",
            310000,
            "DELIVERED",
            45,
            True,
        ),
        (
            "AX-1004",
            "Ngozi Eze",
            "Axon Orthopedic Firm (Double)",
            185000,
            "DELIVERED",
            10,
            False,
        ),
    ]

    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO orders (order_id, customer_name, product_name, amount_ngn, status, days_since_delivery, has_protector)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            sample_orders,
        )

    print("Database ready! Seeded 4 orders and created support_tickets table.")
    conn.close()


if __name__ == "__main__":
    init_db()
