# PDF Splitter Microservice (Puerto 8006)

## ¿Para qué sirve?
Este microservicio permite **dividir un archivo PDF** por rangos de páginas específicos o cada N páginas. Si genera múltiples documentos, los comprime automáticamente en un archivo `.zip` para su descarga directa.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web interactiva.
- `GET /health`: Verificación de estado (`{"status": "active", "service": "pdf-splitter"}`).
- `POST /split`: Recibe un PDF y parámetros de división, devolviendo los archivos divididos o un `.zip`.

---

## Cómo Ejecutar en Docker
```bash
docker build -t pdf-splitter-service .
docker run -d -p 8006:8006 --name pdf-splitter-container pdf-splitter-service
```
