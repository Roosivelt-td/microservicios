FROM python:3.10-slim

# Instalar LibreOffice y dependencias necesarias para conversión de Word/PPT
RUN apt-get update && apt-get install -y \
    libreoffice \
    default-jre \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ./app ./app

EXPOSE 8002

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"]
