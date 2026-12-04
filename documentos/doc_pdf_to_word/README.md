# PDF to Word Microservice (Puerto 8008)

## ¿Para qué sirve?
Convierte archivos PDF en documentos Word editables (.docx) utilizando `pdf2docx`.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /convert`: Recibe un PDF y devuelve un archivo DOCX.
