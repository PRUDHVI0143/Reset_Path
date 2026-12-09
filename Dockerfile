# Reset Path 2.0 — CPU-Optimized Production Dockerfile
# Compatible with Hugging Face Spaces (port 7860, non-root UID 1000), Oracle Cloud ARM/VM, and Docker hosts.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=7860 \
    ENVIRONMENT=production \
    HF_HOME=/home/user/.cache/huggingface \
    PRELOAD_BGE=true

# Create non-root user (required by Hugging Face Spaces security policy)
RUN useradd -m -u 1000 user
WORKDIR /app

# Install CPU-only PyTorch first to avoid downloading ~2 GB CUDA libraries
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch>=2.2.0"

# Install remaining backend dependencies cleanly
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend source and database schemas
COPY backend /app/backend
COPY database /app/database

# Pre-cache BAAI/bge-small-en-v1.5 weights so cold starts skip Hugging Face Hub downloads
RUN mkdir -p /home/user/.cache/huggingface && \
    python -c "from transformers import AutoTokenizer, AutoModel; \
AutoTokenizer.from_pretrained('BAAI/bge-small-en-v1.5'); \
AutoModel.from_pretrained('BAAI/bge-small-en-v1.5')" && \
    chown -R user:user /app /home/user/.cache

USER user
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=10s --start-period=25s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"7860\")}/api/v2/health', timeout=5)"

# Single worker keeps BGE peak RSS ~596 MB instead of duplicating PyTorch across workers
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-7860} --workers 1 --timeout-keep-alive 75"]
