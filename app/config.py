"""Application settings, read from environment variables."""

import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://advisor:advisor@localhost:5432/advisor_tracker",
)

# How long a login token stays valid (NFR-03).
TOKEN_TTL_HOURS = int(os.getenv("TOKEN_TTL_HOURS", "8"))

# Largest file a student may upload (NFR-04).
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))

# Largest number of students in one project group (BR-01).
MAX_GROUP_SIZE = 2
