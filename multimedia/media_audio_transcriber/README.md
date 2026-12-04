# Audio Transcriber Microservice (Puerto 8020)

## ¿Para qué sirve?
Este microservicio transcribe archivos de audio (`mp3`, `wav`, `m4a`, `ogg`) a texto utilizando `SpeechRecognition` y `pydub` (con soporte de `ffmpeg`). Funciona de forma *stateless*.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web con arrastrar y soltar.
- `GET /health`: Verificación de estado.
- `POST /transcribe`: Recibe un audio y devuelve la transcripción de texto.

---

## Cómo Ejecutar en Docker
```bash
docker build -t audio-transcriber-service .
docker run -d -p 8020:8020 --name audio-transcriber-container audio-transcriber-service
```
