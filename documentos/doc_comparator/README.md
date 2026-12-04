# Document Comparator Microservice (Puerto 8011)

## ¿Para qué sirve?
Compara el texto de dos documentos (PDF, Word o TXT) utilizando `difflib` y genera un informe de diferencias en formato HTML.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /compare`: Recibe `file1` y `file2` y devuelve un archivo HTML con la comparativa visual.
