# PDF Merger Microservice (Puerto 8001)

## ¿Para qué sirve?
Este microservicio está diseñado específicamente para **unir múltiples archivos PDF en masa** en un único documento PDF unificado. Funciona de manera completamente *stateless* (sin estado): los archivos se reciben, se unen temporalmente en memoria/disco con la librería `pypdf`, se envían al cliente para que el navegador pregunte dónde guardarlos y se eliminan automáticamente sin dejar rastro en el servidor.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web interactiva (con soporte de arrastrar y soltar, tarjetas y modal de vista previa).
- `GET /health`: Verificación de estado del servicio (`{"status": "active", "service": "pdf-merger"}`).
- `POST /merge`: Recibe múltiples archivos PDF mediante `multipart/form-data` en el campo `files` y devuelve el PDF combinado.

---

## Cómo Ejecutar e Instalar en Docker (Independiente)

### 1. Construir la imagen Docker
Desde la carpeta `pdf-merger-service`, ejecuta:
```bash
docker build -t pdf-merger-service .
```

### 2. Ejecutar el contenedor
Expone el servicio en el puerto `8001`:
```bash
docker run -d -p 8001:8001 --name pdf-merger-container pdf-merger-service
```

### 3. Uso
Abre tu navegador en **[http://localhost:8001](http://localhost:8001)** para usar su interfaz gráfica, o consúmelo desde un iframe o modal en tu aplicación principal.
