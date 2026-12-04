# Image Converter Microservice (Puerto 8017)

## ¿Para qué sirve?
Este microservicio convierte imágenes entre diferentes formatos (`PNG`, `JPG`, `WEBP`, `GIF`, `TIFF`) usando `Pillow`. Si se sube una sola imagen, devuelve el archivo convertido; si son varias, devuelve un archivo ZIP.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web con arrastrar y soltar.
- `GET /health`: Verificación de estado.
- `POST /convert`: Recibe imágenes y el formato de destino (`PNG`, `JPEG`, `WEBP`, `GIF`, `TIFF`).

---

## Cómo Ejecutar en Docker
```bash
docker build -t img-convert-service .
docker run -d -p 8017:8017 --name img-convert-container img-convert-service
```
