# PDF Compressor Microservice (Puerto 8004)

## ¿Para qué sirve?
Este microservicio está diseñado para **reducir el tamaño y peso de archivos PDF** mediante la optimización de flujos y compresión de objetos internos usando `pypdf`. Funciona de forma *stateless* y solicita al usuario dónde guardar el archivo comprimido.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web independiente con arrastrar y soltar.
- `GET /health`: Verificación de estado (`{"status": "active", "service": "pdf-compressor"}`).
- `POST /compress`: Recibe un PDF y devuelve la versión comprimida.

---

## Cómo Ejecutar en Docker
```bash
docker build -t pdf-compressor-service .
docker run -d -p 8004:8004 --name pdf-compressor-container pdf-compressor-service
```
