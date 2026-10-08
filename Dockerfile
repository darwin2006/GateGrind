FROM python:3.11-slim

# Prevent Python from writing .pyc files and enable unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Install Docker CLI and Icarus Verilog toolchain
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        docker.io \
        iverilog \
        ca-certificates \
        curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application directories and files
COPY backend /app/backend
COPY frontend /app/frontend
COPY grader /app/grader
COPY problems /app/problems
COPY sandbox /app/sandbox
COPY README.md NOTES.md /app/

EXPOSE 8000

# Run database initialization/sync, then launch Uvicorn
CMD ["sh", "-c", "python -m backend.database && uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
