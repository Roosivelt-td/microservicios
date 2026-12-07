# Video Compressor Microservice (Puerto 7018)

Microservicio de **compresión y re-codificación eficiente de video con FFmpeg**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Reduce dramáticamente el tamaño de archivos de video en formatos populares (`.mp4`, `.mov`, `.avi`, `.mkv`) ajustando el factor de calidad constante (CRF) mediante el códec H.264 / AAC.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /compress` con el video adjunto y el parámetro `crf` (valor sugerido `28` para compresión óptima).
2. **Ejecución de FFmpeg**: Invocación en subproceso del binario `ffmpeg`:
   `ffmpeg -i <input_video> -vcodec libx264 -crf <crf> -acodec aac <output_video.mp4>`
3. **Optimización Web**: Asegura que el contenedor `.mp4` resultante tenga la cabecera `moov atom` al inicio para rápida reproducción streaming.
4. **Respuesta y Limpieza**: Devuelve el video comprimido y borra de inmediato los videos temporales de disco.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para subir videos y ajustar compresión.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "video-compressor"}`

### 3. Comprimir Video
- **URL**: `POST /compress`
- **Parámetros**:
  - `file`: Archivo de video.
  - `crf`: Factor de calidad (ej. `28`).
- **Respuesta**: Archivo de video `.mp4`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7018/compress" \
  -F "file=@grabacion.mov" \
  -F "crf=28" \
  -o "grabacion_comprimida.mp4"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7018/compress"
data = {"crf": "26"}

with open("clip_pesado.mp4", "rb") as f:
    files = {"file": ("clip.mp4", f, "video/mp4")}
    response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("clip_ligero.mp4", "wb") as f_out:
        f_out.write(response.content)
    print("¡Video comprimido exitosamente!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t video-compressor-service .

# Ejecutar el contenedor en el puerto 7018
docker run -d -p 7018:7018 --name video-compressor-container video-compressor-service
```
