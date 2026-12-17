FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl libgomp1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir \
    "flask>=3.0.0" \
    "gunicorn>=22.0.0" \
    "numpy==1.26.4" \
    "opencv-python-headless==4.10.0.84" \
    "onnxruntime==1.18.1"

COPY . .

RUN if [ ! -f models/mobilenetv2-12.onnx ] && [ -f models/download_model.py ]; then \
        python models/download_model.py; \
    fi

RUN groupadd -g 10001 appgroup && \
    useradd -u 10001 -g appgroup -m -s /usr/sbin/nologin appuser && \
    mkdir -p /app/data && \
    chown -R appuser:appgroup /app /app/data

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:5000/health || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "60", "app:app"]
