# Image Converter Microservice (Puerto 7017)

Microservicio de **conversión multiformato entre formatos de imagen (PNG, JPG, WEBP, GIF, TIFF)**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite transformar formatos de imagen para optimizar la compatibilidad en sistemas web, aplicaciones móviles y almacenamiento (ejemplo: convertir pesados archivos TIFF o PNG a ligero WEBP).

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /convert` con las imágenes en `files` y el formato de destino en `target_format` (ej. `WEBP`).
2. **Transformación con Pillow**: Carga cada imagen con `PIL.Image`, adapta canales de color (convert de RGBA a RGB si el destino no admite canal alfa como JPEG) y reexporta al nuevo formato.
3. **Empaquetado**: Entrega la imagen o un paquete `.zip` en caso de lotes múltiples.
4. **Respuesta y Limpieza**: Retorna los archivos y programa su eliminación inmediata.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para convertir formatos de imagen.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "img-convert"}`

### 3. Convertir Formato de Imagen
- **URL**: `POST /convert`
- **Parámetros**:
  - `files`: Archivos de imagen.
  - `target_format`: Formato destino (`PNG`, `JPEG`, `WEBP`, `GIF`, `TIFF`).
- **Respuesta**: Archivo de imagen o `.zip`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Convertir JPG a WEBP)
```bash
curl -X POST "http://localhost:7017/convert" \
  -F "files=@foto.jpg" \
  -F "target_format=WEBP" \
  -o "foto.webp"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7017/convert"
data = {"target_format": "PNG"}
files = [("files", ("grafico.jpg", open("grafico.jpg", "rb"), "image/jpeg"))]

response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("grafico.png", "wb") as f:
        f.write(response.content)
    print("¡Imagen convertida a PNG!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t img-convert-service .

# Ejecutar el contenedor en el puerto 7017
docker run -d -p 7017:7017 --name img-convert-container img-convert-service
```
