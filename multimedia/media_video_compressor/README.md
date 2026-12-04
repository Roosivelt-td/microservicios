# Video Compressor Microservice (Puerto 8018)

## ¿Para qué sirve?
Este microservicio comprime archivos de video utilizando `ffmpeg` (instalado en el contenedor Docker) con niveles de compresión ajustables (CRF). Funciona de forma *stateless*.

---

## Endpoints Disponibles
- `GET /`: Interfaz gráfica web con arrastrar y soltar.
- `GET /health`: Verificación de estado.
- `POST /compress`: Recibe un video y parámetros de compresión y devuelve el video comprimido (MP4).

---

## Cómo Ejecutar en Docker
```bash
docker build -t video-compressor-service .
docker run -d -p 8018:8018 --name video-compressor-container video-compressor-service
```
