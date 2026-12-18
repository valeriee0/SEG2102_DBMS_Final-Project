
"""
Generate synthetic e-commerce orders for the MongoDB indexing project.

Run from the repository root:
    python -m data.generate_data --size 100000
"""

import argparse
import random
from datetime import datetime

from faker import Faker
from pymongo import MongoClient

from config import (
    MONGODB_URI,
    DATABASE_NAME,
    COLLECTION_NAME,
    RANDOM_SEED,
    DATASET_SIZES,
)


# --------------------------------------------------
# DATA GENERATION SETTINGS
# --------------------------------------------------

BATCH_SIZE = 1_000

STATUSES = ["paid", "pending", "cancelled", "shipped"]

CATEGORIES = [
    "electronics",
    "clothing",
    "home",
    "beauty",
    "sports",
    "books",
]

COUNTRIES = [
    "Malaysia",
    "Indonesia",
    "Singapore",
    "Thailand",
    "Vietnam",
]

PAYMENT_METHODS = [
    "card",
    "bank_transfer",
    "e_wallet",
    "cash",
]

# Fixed date range for reproducibility
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2026, 12, 19)


# --------------------------------------------------
# GENERATE ONE ORDER
# --------------------------------------------------

def generate_order(order_number, rng, fake, customer_pool):
    """Generate one synthetic e-commerce order."""

    return {
        "order_id": f"ORD{order_number:08d}",
        "customer_id": rng.choice(customer_pool),
        "status": rng.choice(STATUSES),
        "category": rng.choice(CATEGORIES),
        "country": rng.choice(COUNTRIES),
        "payment_method": rng.choice(PAYMENT_METHODS),
        "price": round(rng.uniform(5.0, 5000.0), 2),
        "quantity": rng.randint(1, 10),
        "created_at": fake.date_time_between(
            start_date=START_DATE,
            end_date=END_DATE,
        ),
    }


# --------------------------------------------------
# MAIN DATA GENERATION PROCESS
# --------------------------------------------------

def generate_dataset(size, reset=False):
    """Generate orders and insert them into MongoDB."""

    rng = random.Random(RANDOM_SEED)

    fake = Faker()
    fake.seed_instance(RANDOM_SEED)

    client = MongoClient(
        MONGODB_URI,
        serverSelectionTimeoutMS=5000,
    )

    try:
        # Check MongoDB connection
        client.admin.command("ping")
        print("MongoDB connection successful.")

        db = client[DATABASE_NAME]
        collection = db[COLLECTION_NAME]

        existing_count = collection.count_documents({})

        if existing_count > 0 and not reset:
            raise ValueError(
                f"The collection already contains {existing_count} "
                "documents. Use --reset to clear it before generating."
            )

        if reset:
            collection.delete_many({})
            print("Existing documents cleared.")

        # Use approximately 10% of dataset size as customer pool
        customer_count = max(size // 10, 1_000)

        customer_pool = [
            f"CUST{i:06d}"
            for i in range(1, customer_count + 1)
        ]

        print(f"Generating {size:,} orders...")

        inserted = 0
        batch = []

        for i in range(1, size + 1):
            order = generate_order(
                i,
                rng,
                fake,
                customer_pool,
            )

            batch.append(order)

            if len(batch) >= BATCH_SIZE:
                collection.insert_many(batch)
                inserted += len(batch)
                batch.clear()

                if inserted % 10_000 == 0:
                    print(f"Inserted {inserted:,} / {size:,}")

        # Insert remaining documents
        if batch:
            collection.insert_many(batch)
            inserted += len(batch)

        print("\nDataset generation completed!")
        print(f"Database: {DATABASE_NAME}")
        print(f"Collection: {COLLECTION_NAME}")
        print(f"Documents inserted: {inserted:,}")
        print(
            "Total documents in collection: "
            f"{collection.count_documents({}):,}"
        )

    finally:
        client.close()


# --------------------------------------------------
# COMMAND-LINE INTERFACE
# --------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate synthetic MongoDB order data."
    )

    parser.add_argument(
        "--size",
        type=int,
        default=DATASET_SIZES[0],
        help="Number of orders to generate.",
    )

    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear the existing orders collection first.",
    )

    args = parser.parse_args()

    if args.size <= 0:
        parser.error("Dataset size must be greater than zero.")

    generate_dataset(
        size=args.size,
        reset=args.reset,
    )
