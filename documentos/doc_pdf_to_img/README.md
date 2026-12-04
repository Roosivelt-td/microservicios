# PDF to Images Microservice (Puerto 8010)

## ¿Para qué sirve?
Convierte las páginas de un documento PDF en imágenes JPG empaquetadas en un archivo `.zip`.

## Endpoints
- `GET /`: Interfaz gráfica web.
- `GET /health`: Estado del servicio.
- `POST /convert`: Recibe un PDF y devuelve un ZIP con las imágenes de cada página.
