# Doc Converter Microservice (Puerto 8002)

## ¿Para qué sirve?
Este microservicio se encarga de **convertir documentos de Office (Word `.doc`, `.docx` o PowerPoint `.ppt`, `.pptx`) a formato PDF** utilizando **LibreOffice en modo headless** (sin interfaz gráfica) dentro del contenedor Docker. Garantiza una conversión fiel, rápida y totalmente limpia (*stateless*), solicitando al usuario dónde guardar el archivo resultante.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web interactiva para arrastrar documentos Office y convertirlos.
- `GET /health`: Verificación de estado del servicio (`{"status": "active", "service": "doc-converter"}`).
- `POST /convert`: Recibe un archivo mediante `multipart/form-data` en el campo `file` y devuelve el PDF convertido.

---

## Cómo Ejecutar e Instalar en Docker (Independiente)

### 1. Construir la imagen Docker
Desde la carpeta `doc-converter-service`, ejecuta:
```bash
docker build -t doc-converter-service .
```

### 2. Ejecutar el contenedor
Expone el servicio en el puerto `8002`:
```bash
docker run -d -p 8002:8002 --name doc-converter-container doc-converter-service
```

### 3. Uso
Abre tu navegador en **[http://localhost:8002](http://localhost:8002)** para usar su interfaz gráfica o intégralo mediante peticiones HTTP / iframes.
