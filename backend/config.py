import os
from pathlib import Path

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"[Config] Loaded environment from {env_path}")
except ImportError:
    pass  # python-dotenv not installed, use system environment variables

"""
Simple configuration module for the FastAPI backend.

For now, we expose:
  - DATABASE_URL: SQLAlchemy connection string.
  - STREAM_DEV_TOKEN: optional Stream Video development token used
    to authenticate the mobile client in local development.
"""


# PostgreSQL is the only supported database for this backend.
# We point to the DHIS2 database by default using credentials from dhis2/dhis2.conf.
# Default: postgresql+psycopg2://dhis:dhis@kerala2024@localhost:5432/dhis2
DATABASE_URL: str = os.getenv(
    "AROGYAM_BACKEND_DATABASE_URL",
    "postgresql+psycopg2://dhis:dhis%40kerala2024@localhost:5432/dhis2",
)

# Stream Video configuration
# IMPORTANT: Keep your STREAM_SECRET_KEY secure! Never commit it to version control.
# The secret key is used to generate user tokens securely on the backend.
STREAM_API_KEY: str | None = os.getenv("STREAM_API_KEY")
STREAM_SECRET_KEY: str | None = os.getenv("STREAM_SECRET_KEY")

# WhatsApp provider configuration (to be wired to an actual provider such as
# WhatsApp Cloud API or Twilio by the deployment environment).
WHATSAPP_API_BASE_URL: str | None = os.getenv("WHATSAPP_API_BASE_URL")
WHATSAPP_API_TOKEN: str | None = os.getenv("WHATSAPP_API_TOKEN")
WHATSAPP_SENDER_NUMBER: str | None = os.getenv("WHATSAPP_SENDER_NUMBER")

# Detection System Configuration
SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
