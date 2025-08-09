FROM python:3.11-slim

WORKDIR /app

# Install system dependencies including CA certificates
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install PP certificates
COPY certs/pypl12.crt /usr/local/share/ca-certificates/pypl12.crt
RUN chmod 644 /usr/local/share/ca-certificates/pypl12.crt && \
    update-ca-certificates && \
    pip config set global.cert /etc/ssl/certs/ca-certificates.crt

# Copy requirements first for better caching
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ .

# Create certs directory and copy certificates for application use
RUN mkdir -p /app/certs
COPY certs/pypl12.crt /app/certs/pypl12.crt

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
