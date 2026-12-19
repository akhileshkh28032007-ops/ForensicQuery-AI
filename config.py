import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Gemini API configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

# Flask configuration
SECRET_KEY = os.getenv(
    "FLASK_SECRET_KEY",
    "change-this-development-key"
)

# File upload configuration
UPLOAD_FOLDER = "uploads"

MAX_CONTENT_LENGTH = 16 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "pdf",
    "txt",
    "csv"
}

# Database configuration
DATABASE_PATH = os.path.join(
    "database",
    "forensicquery.db"
)