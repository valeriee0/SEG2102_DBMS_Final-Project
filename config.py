
"""
Shared experiment configuration.
SEG2102 DBMS Final Project
Member A + Member B
"""

import os

# --------------------------------------------------
# 1. DATABASE SETTINGS
# --------------------------------------------------

MONGODB_URI = os.getenv(
    "MONGODB_URI",
    "mongodb://localhost:27017/"
)

DATABASE_NAME = "indexlab"
COLLECTION_NAME = "orders"


# --------------------------------------------------
# 2. DATASET SETTINGS
# --------------------------------------------------

RANDOM_SEED = 42

DATASET_SIZES = [
    100_000,
    500_000,
]

# Only run this if the laptop has enough memory.
OPTIONAL_DATASET_SIZE = 1_000_000


# --------------------------------------------------
# 3. INDEX RECOMMENDER SETTINGS
# --------------------------------------------------

INDEX_BUDGET_K = 5

# Optional experiments, only if time permits.
OPTIONAL_INDEX_BUDGETS = [3, 8]


# --------------------------------------------------
# 4. BENCHMARK SETTINGS
# --------------------------------------------------

REPETITIONS = 5

WARMUP_READS = 50

OPERATIONS_PER_RUN = 1_000

READ_WRITE_MIXES = {
    "90_read_10_write": {
        "read_ratio": 0.90,
        "write_ratio": 0.10,
    },
    "70_read_30_write": {
        "read_ratio": 0.70,
        "write_ratio": 0.30,
    },
}


# --------------------------------------------------
# 5. WRITE THROUGHPUT SETTINGS
# --------------------------------------------------

WRITE_PROBE_DOCUMENTS = 10_000

WRITE_BATCH_SIZE = 1_000


# --------------------------------------------------
# 6. EXPERIMENT SCENARIOS
# --------------------------------------------------

SCENARIOS = [
    "S1_no_index",
    "S2_single_field",
    "S3_manual_ESR",
    "S4_recommender",
]


# --------------------------------------------------
# 7. OUTPUT SETTINGS
# --------------------------------------------------

RESULTS_DIR = "results"
FIGURES_DIR = "figures"
SCREENSHOTS_DIR = "screenshots"


# --------------------------------------------------
# 8. DATA VALIDATION
# --------------------------------------------------

if not 0 < INDEX_BUDGET_K:
    raise ValueError("Index budget K must be positive.")

if REPETITIONS < 1:
    raise ValueError("Repetitions must be at least 1.")

if WRITE_BATCH_SIZE > WRITE_PROBE_DOCUMENTS:
    raise ValueError("Write batch size cannot exceed write probe size.")

if not DATASET_SIZES:
    raise ValueError("At least one dataset size must be specified.")
