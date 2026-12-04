# Document Organizer Microservice (Puerto 8014)

## ¿Para qué sirve?
Organiza y renombra archivos de forma masiva basándose en prefijos, sufijos y numeración secuencial, empaquetándolos en un archivo `.zip`.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /organize`: Recibe múltiples archivos y parámetros de renombrado, devolviendo un ZIP con los archivos organizados.
