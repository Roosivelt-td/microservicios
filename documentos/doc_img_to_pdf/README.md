# Image to PDF Microservice (Puerto 7005)

Microservicio para la **conversión y empaquetado de imágenes (PNG, JPG, WEBP) a formato PDF**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite transformar imágenes individuales o conjuntos de fotos/escaneos en un único archivo PDF ordenado. Es ideal para la digitalización de trámites, recibos y documentos fotografiados.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe las imágenes en `POST /convert` (`multipart/form-data`).
2. **Procesamiento con Pillow**: Carga cada imagen usando `PIL.Image`, convirtiendo el espacio de color a `RGB`.
3. **Agrupación en PDF**: Guarda la primera imagen especificando `save_all=True` y añadiendo las demás mediante `append_images`.
4. **Respuesta y Limpieza**: Retorna el PDF resultante y elimina todas las imágenes temporales de disco.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web con vista previa de imágenes.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "img-to-pdf"}`

### 3. Convertir Imágenes
- **URL**: `POST /convert`
- **Parámetros**: `files` (Lista de imágenes JPG, PNG, WEBP).
- **Respuesta**: Archivo binario `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7005/convert" \
  -F "files=@pagina1.jpg" \
  -F "files=@pagina2.png" \
  -o "documento_imagenes.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7005/convert"
files = [
    ("files", ("foto1.jpg", open("foto1.jpg", "rb"), "image/jpeg")),
    ("files", ("foto2.jpg", open("foto2.jpg", "rb"), "image/jpeg")),
]

response = requests.post(url, files=files)

if response.status_code == 200:
    with open("album.pdf", "wb") as f:
        f.write(response.content)
    print("¡Imágenes convertidas a PDF!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t img-to-pdf-service .

# Ejecutar el contenedor en el puerto 7005
docker run -d -p 7005:7005 --name img-to-pdf-container img-to-pdf-service
```
