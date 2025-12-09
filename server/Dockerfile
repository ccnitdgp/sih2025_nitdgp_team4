FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for psycopg2 and geo libraries
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    libgeos-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy all source files needed for installation
COPY pyproject.toml README.md ./
COPY app/ ./app/

# Install Python dependencies
RUN pip install --no-cache-dir .

# Copy remaining files (scripts, entrypoint, etc.)
COPY . .

# Expose port
EXPOSE 8000

# Run entrypoint script with bash
CMD ["bash", "entrypoint.sh"]
