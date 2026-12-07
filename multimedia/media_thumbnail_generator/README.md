# Thumbnail Generator Microservice (Puerto 7019)

Microservicio para la **extracción de miniaturas (thumbnails / fotogramas clave) de videos**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite capturar un fotograma específico en alta calidad de un archivo de video en un segundo determinado (ejemplo: en el segundo `00:00:03`) para utilizarlo como portada o miniatura representativa.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe el video en `POST /thumbnail` y el parámetro de tiempo `timestamp` (ej. `00:00:01` o `5`).
2. **Extracción con FFmpeg**: Invocación en subproceso:
   `ffmpeg -ss <timestamp> -i <input_video> -vframes 1 <output.jpg>`
3. **Generación de Imagen**: Renderiza el fotograma exacto en formato JPEG.
4. **Respuesta y Limpieza**: Retorna el archivo `.jpg` y elimina los datos temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para extraer portadas de video.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "thumbnail-generator"}`

### 3. Extraer Miniatura
- **URL**: `POST /thumbnail`
- **Parámetros**:
  - `file`: Archivo de video.
  - `timestamp`: Sello de tiempo en segundos o formato `hh:mm:ss` (ej. `3`).
- **Respuesta**: Imagen binaria `.jpg`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Capturar en el segundo 2)
```bash
curl -X POST "http://localhost:7019/thumbnail" \
  -F "file=@conferencia.mp4" \
  -F "timestamp=00:00:02" \
  -o "portada_conferencia.jpg"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7019/thumbnail"
data = {"timestamp": "5"}

with open("video.mp4", "rb") as f:
    files = {"file": ("video.mp4", f, "video/mp4")}
    response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("miniatura.jpg", "wb") as f_out:
        f_out.write(response.content)
    print("¡Fotograma extraído con éxito!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t thumbnail-generator-service .

# Ejecutar el contenedor en el puerto 7019
docker run -d -p 7019:7019 --name thumbnail-generator-container thumbnail-generator-service
```
