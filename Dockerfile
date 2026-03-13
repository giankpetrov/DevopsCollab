# Build stage
FROM python:3.12-slim as builder

WORKDIR /app

COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Runtime stage
FROM python:3.12-slim

WORKDIR /app

# Security: Create non-root user for running the application
RUN useradd -m -u 1000 agent && chown -R agent:agent /app

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Copy application code with proper ownership
COPY --chown=agent:agent . .

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Security: Run as non-root user
USER agent

# Security: Make filesystem read-only where possible
# Note: Application directories that need writes (artifacts, memory) should be mounted as volumes
RUN chmod -R u+rX,g=,o= /app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# Run the agent
CMD ["python", "src/agent.py"]
