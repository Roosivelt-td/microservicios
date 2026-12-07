FROM python:3.10-slim

# Instalar qpdf, la herramienta definitiva para optimización y compresión real de PDFs sin bloat
RUN apt-get update && apt-get install -y \
    qpdf \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ./app ./app

EXPOSE 7004

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7004"]
