# Image Resizer Microservice (Puerto 8016)

## ¿Para qué sirve?
Este microservicio permite **redimensionar imágenes de forma masiva** por dimensiones (ancho y alto) o porcentaje usando `Pillow`. Funciona de forma *stateless* y devuelve las imágenes procesadas en un archivo ZIP.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web con arrastrar y soltar.
- `GET /health`: Verificación de estado.
- `POST /resize`: Recibe imágenes y parámetros de redimensionamiento (ancho, alto o porcentaje) y devuelve un ZIP.

---

## Cómo Ejecutar en Docker
```bash
docker build -t img-resize-service .
docker run -d -p 8016:8016 --name img-resize-container img-resize-service
```
