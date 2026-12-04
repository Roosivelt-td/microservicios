# Image to PDF Microservice (Puerto 8005)

## ¿Para qué sirve?
Este microservicio convierte y agrupa **múltiples imágenes (JPG, PNG, WEBP)** en un único documento PDF ordenado utilizando la biblioteca `Pillow`. Es ideal para digitalizaciones y fotos escaneadas.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web con vista previa de imágenes y arrastrar y soltar.
- `GET /health`: Verificación de estado (`{"status": "active", "service": "img-to-pdf"}`).
- `POST /convert`: Recibe imágenes y devuelve un PDF combinado.

---

## Cómo Ejecutar en Docker
```bash
docker build -t img-to-pdf-service .
docker run -d -p 8005:8005 --name img-to-pdf-container img-to-pdf-service
```
