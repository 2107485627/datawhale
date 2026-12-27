FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
CMD ["sh", "-c", "python -m scripts.init_demo && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
