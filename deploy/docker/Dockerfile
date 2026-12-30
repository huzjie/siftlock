FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SIFTLOCK_PROFILE=standard

WORKDIR /app

COPY pyproject.toml README.md ./
COPY siftlock ./siftlock
COPY configs ./configs
COPY data/docs ./data/docs

# 零第三方依赖，无需 pip install 任何运行时包
RUN python -c "import siftlock; print(siftlock.__version__)" && \
    python -m siftlock index --docs data/docs --out data/index.json

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"

CMD ["python", "-m", "siftlock", "serve", "--host", "0.0.0.0", "--port", "8080", "--index", "data/index.json"]
