# Audio Transcriber Microservice (Puerto 7020)

Microservicio de **transcripción de archivos de audio a texto estructurado**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Convierte archivos de voz y grabaciones de audio (`.mp3`, `.wav`, `.m4a`, `.ogg`) en texto seleccionado en idioma configurable (español, inglés, francés, alemán, etc.) utilizando `SpeechRecognition` y procesamiento de audio con `pydub` / `FFmpeg`.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe el audio en `POST /transcribe` junto con el código de idioma `language` (ej. `es-ES`).
2. **Normalización con Pydub**: Convierte internamente el formato de audio a `WAV` mono de 16kHz optimizado para reconocimiento de voz.
3. **Inferencia con SpeechRecognition**: Procesa las ondas de sonido extrayendo la cadena de texto transcrita.
4. **Respuesta JSON**: Devuelve un JSON estructurado `{"transcription": "Texto reconocido..."}`.
5. **Limpieza de Temporales**: Destruye los archivos WAV e inputs temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para subir audios y copiar o descargar la transcripción.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "audio-transcriber"}`

### 3. Transcribir Audio
- **URL**: `POST /transcribe`
- **Parámetros**:
  - `file`: Archivo de audio.
  - `language`: Idioma (ej. `es-ES`, `en-US`).
- **Respuesta**: Objeto JSON `{"transcription": "..."}`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7020/transcribe" \
  -F "file=@nota_voz.mp3" \
  -F "language=es-ES"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7020/transcribe"
data = {"language": "es-ES"}

with open("entrevista.m4a", "rb") as f:
    files = {"file": ("entrevista.m4a", f, "audio/m4a")}
    response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    resultado = response.json()
    print("--- Transcripción de Audio ---")
    print(resultado["transcription"])
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t audio-transcriber-service .

# Ejecutar el contenedor en el puerto 7020
docker run -d -p 7020:7020 --name audio-transcriber-container audio-transcriber-service
```
