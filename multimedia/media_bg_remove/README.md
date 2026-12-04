# Background Remover Microservice (Puerto 8015)

## ¿Para qué sirve?
Este microservicio elimina automáticamente el fondo de cualquier imagen utilizando `rembg` y `Pillow`. Funciona de forma *stateless* y permite descargar la imagen resultante en formato PNG transparente.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web con arrastrar y soltar.
- `GET /health`: Verificación de estado.
- `POST /remove`: Recibe una imagen y devuelve la imagen sin fondo (PNG).

---

## Cómo Ejecutar en Docker
```bash
docker build -t bg-remove-service .
docker run -d -p 8015:8015 --name bg-remove-container bg-remove-service
```
