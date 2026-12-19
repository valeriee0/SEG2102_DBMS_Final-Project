
from pymongo import MongoClient
from config import MONGODB_URI, DATABASE_NAME, COLLECTION_NAME


def validate_dataset():
    client = MongoClient(MONGODB_URI)

    try:
        db = client[DATABASE_NAME]
        collection = db[COLLECTION_NAME]

        print("=== DATASET VALIDATION ===")

        # 1. Document count
        document_count = collection.count_documents({})
        print(f"Total documents: {document_count:,}")

        # 2. Index information
        indexes = list(collection.list_indexes())
        print("\nIndexes:")
        for index in indexes:
            print(f"- {index['name']}: {index['key']}")

        # 3. Sample document
        sample = collection.find_one()

        if sample:
            print("\nSample document:")
            for field, value in sample.items():
                print(f"- {field}: {value} ({type(value).__name__})")

        # 4. Required fields
        expected_fields = {
            "order_id",
            "customer_id",
            "status",
            "category",
            "country",
            "payment_method",
            "price",
            "quantity",
            "created_at",
        }

        if sample:
            actual_fields = set(sample.keys()) - {"_id"}
            missing_fields = expected_fields - actual_fields

            print("\nField validation:")
            if not missing_fields:
                print("All expected fields are present.")
            else:
                print(f"Missing fields: {missing_fields}")

        # 5. Duplicate order IDs
        duplicate_count = (
            collection.count_documents({})
            - len(collection.distinct("order_id"))
        )
        print(f"\nDuplicate order IDs: {duplicate_count}")

        print("\n=== VALIDATION COMPLETED ===")

    finally:
        client.close()


if __name__ == "__main__":
    validate_dataset()
