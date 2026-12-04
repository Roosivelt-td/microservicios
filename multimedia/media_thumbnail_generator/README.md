# Thumbnail Generator Microservice (Puerto 8019)

## ¿Para qué sirve?
Este microservicio extrae miniaturas (thumbnails/keyframes) de archivos de video en un sello de tiempo específico utilizando `ffmpeg`. Funciona de forma *stateless*.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web con arrastrar y soltar.
- `GET /health`: Verificación de estado.
- `POST /thumbnail`: Recibe un video y un tiempo (ej. `00:00:01`) y devuelve una imagen JPEG.

---

## Cómo Ejecutar en Docker
```bash
docker build -t thumbnail-generator-service .
docker run -d -p 8019:8019 --name thumbnail-generator-container thumbnail-generator-service
```
