# Use official Python slim image for a lightweight, secure container
FROM python:3.12-slim

# Prevent Python from writing pyc files to disc and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Cloud Run injects the PORT environment variable (default 8080)
ENV PORT=8080

# Set working directory inside the container
WORKDIR /app

# Install system dependencies if required (clean up cache after to keep image small)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy dependencies file first to leverage Docker layer caching
COPY backend/requirements.txt ./requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code (backend and frontend)
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Expose the port (informative for local docker run; Cloud Run uses $PORT dynamically)
EXPOSE 8080

# Start Uvicorn bound to 0.0.0.0 and the dynamic port specified by Cloud Run
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT}"]
