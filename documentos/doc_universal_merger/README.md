# Universal Merger Microservice (Puerto 8003)

## ¿Para qué sirve?
Este microservicio combina las capacidades de conversión y unión. Permite **unir simultáneamente Word + PowerPoint + PDF** en un solo documento PDF final. 
Internamente, detecta el formato de cada archivo entrante: si es PDF lo utiliza directamente, y si es Word (`.doc`, `.docx`) o PowerPoint (`.ppt`, `.pptx`), lo convierte a PDF al vuelo usando LibreOffice. Finalmente, une todos los fragmentos en orden en un único PDF.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web interactiva con soporte para arrastrar archivos mixtos, tarjetas y vista previa en modal.
- `GET /health`: Verificación de estado del servicio (`{"status": "active", "service": "universal-merger"}`).
- `POST /merge-universal`: Recibe múltiples archivos mixtos mediante `multipart/form-data` en el campo `files` y devuelve el PDF unificado final.

---

## Cómo Ejecutar e Instalar en Docker (Independiente)

### 1. Construir la imagen Docker
Desde la carpeta `universal-merger-service`, ejecuta:
```bash
docker build -t universal-merger-service .
```

### 2. Ejecutar el contenedor
Expone el servicio en el puerto `8003`:
```bash
docker run -d -p 8003:8003 --name universal-merger-container universal-merger-service
```

### 3. Uso
Abre tu navegador en **[http://localhost:8003](http://localhost:8003)** para interactuar con él o llámalo desde tus aplicaciones mediante iframe/API.
