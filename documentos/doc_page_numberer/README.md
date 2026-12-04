# Page Numberer Microservice (Puerto 8013)

## ¿Para qué sirve?
Agrega números de página automáticos (ej. "Página X de Y") a los documentos PDF utilizando `pypdf` y `reportlab`.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /number`: Recibe un PDF y devuelve el documento con su numeración de páginas aplicada.
