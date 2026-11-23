FROM python:3.11-slim

WORKDIR /app

# lightgbm's wheel links against libgomp, which the slim base image omits.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Layer caching: install pinned deps before copying source trees.
COPY requirements.txt security-constraints.txt ./
# PyPI can stall on large wheels (xgboost); keep the install retrying.
# Constrain versions with security-constraints.txt so the image matches CI
# exactly (CI runs `pip install -r requirements.txt -c security-constraints.txt`).
RUN pip install --no-cache-dir --timeout 120 --retries 10 -r requirements.txt -c security-constraints.txt

COPY api ./api
COPY src ./src
COPY config ./config

# MLflow 3.x file-store gate is opt-in per process (Pitfall 2); the
# container process does not inherit repo shell env, so set it here.
ENV MLFLOW_ALLOW_FILE_STORE=true

EXPOSE 8000

CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
