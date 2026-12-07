FROM python:3.11-slim
RUN apt-get update && apt-get install -y stockfish && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
ENV PYTHONPATH=/srv
CMD ["uvicorn","app.api:app","--host","0.0.0.0","--port","8000"]
