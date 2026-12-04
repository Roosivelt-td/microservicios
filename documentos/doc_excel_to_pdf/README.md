# Excel to PDF Microservice (Puerto 8009)

## ¿Para qué sirve?
Convierte archivos de Excel (.xlsx, .xls) a PDF utilizando LibreOffice headless.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /convert`: Recibe un archivo Excel y devuelve un PDF.
