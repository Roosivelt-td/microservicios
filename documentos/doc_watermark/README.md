# Watermark Microservice (Puerto 8012)

## ¿Para qué sirve?
Estampa marcas de agua de texto en diagonal (ej. CONFIDENCIAL, COPIA) en las páginas de un documento PDF utilizando `pypdf` y `reportlab`.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /watermark`: Recibe un PDF y el texto de la marca de agua, devolviendo el PDF marcado.
