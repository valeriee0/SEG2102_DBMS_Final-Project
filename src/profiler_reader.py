"""Enable/disable MongoDB profiler and read captured find queries."""
from pprint import pprint
from pymongo import MongoClient


def setup_profiler(db, size_mb: int = 100) -> dict:
    """Set profiler to level 2 with a resized capped system.profile."""
    db.command("profile", 0)
    if "system.profile" in db.list_collection_names():
        db["system.profile"].drop()
    db.create_collection(
        "system.profile",
        capped=True,
        size=size_mb * 1024 * 1024,
    )
    db.command("profile", 2)
    return db.command("profile", -1)


def disable_profiler(db) -> dict:
    """Turn profiling off (level 0) so explain/timing runs stay clean."""
    return db.command("profile", 0)


def read_profiled_queries(db, coll_name: str) -> list[dict]:
    """Fetch captured find commands for the specified collection."""
    ns = f"{db.name}.{coll_name}"

    cursor = db["system.profile"].find({
        "ns": ns,
        "$or": [
            {"command.find": coll_name},
            {"command.filter": {"$exists": True}, "command.find": {"$exists": True}},
        ],
    })

    return list(cursor)



if __name__ == "__main__":
    from config import COLLECTION_NAME, DATABASE_NAME, MONGODB_URI

    client = MongoClient(MONGODB_URI)
    db = client[DATABASE_NAME]
    status = db.command("profile", -1)
    print("Profiler status:", status)
    if "system.profile" in db.list_collection_names():
        stats = db.command("collStats", "system.profile")
        print("system.profile maxSize (bytes):", stats.get("maxSize"))
        docs = read_profiled_queries(db, COLLECTION_NAME)
        print(f"Captured find queries on {DATABASE_NAME}.{COLLECTION_NAME}: {len(docs)}")
        if docs:
            print("\nSample profiled query document:")
            pprint(docs[0])
