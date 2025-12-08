import os

"""
Simple configuration module for the FastAPI backend.

For now, we expose:
  - DATABASE_URL: SQLAlchemy connection string.
  - STREAM_DEV_TOKEN: optional Stream Video development token used
    to authenticate the mobile client in local development.
"""


DATABASE_URL: str = os.getenv("AROGYAM_BACKEND_DATABASE_URL", "sqlite:///./locations.db")

# Stream Video configuration
# IMPORTANT: Keep your STREAM_SECRET_KEY secure! Never commit it to version control.
# The secret key is used to generate user tokens securely on the backend.
STREAM_API_KEY: str | None = os.getenv("STREAM_API_KEY")
STREAM_SECRET_KEY: str | None = os.getenv("STREAM_SECRET_KEY")

