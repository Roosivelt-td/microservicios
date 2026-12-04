# OCR Microservice (Puerto 8007)

## ¿Para qué sirve?
Extrae texto de imágenes o PDFs escaneados utilizando `pytesseract` y `pdf2image`. Funciona de manera completamente *stateless* y devuelve un archivo `.txt` con el texto reconocido.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /ocr`: Recibe una imagen o PDF y devuelve el archivo de texto extraído.
