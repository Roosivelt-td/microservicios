# Image Resizer Microservice (Puerto 7016)

Microservicio para **redimensionar imágenes individualmente o en lote** ajustando dimensiones (ancho/alto) o porcentaje.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite optimizar las dimensiones de fotografías o gráficos para sitios web y redes sociales. Si se envían múltiples imágenes, devuelve un archivo comprimido `.zip` con los elementos redimensionados.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe las imágenes en `POST /resize` junto con los parámetros opcionales `width`, `height` o `percentage`.
2. **Redimensionamiento con Pillow**: Procesa cada imagen mediante `PIL.Image.resize()` empleando resampling de alta fidelidad `Resampling.LANCZOS`.
3. **Empaquetado**: Guarda la imagen redimensionada o las empaqueta en un `.zip` si se subieron múltiples imágenes.
4. **Respuesta y Limpieza**: Retorna el resultado y borra de inmediato los temporales de disco.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web con vista previa y opciones de redimensionamiento.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "img-resize"}`

### 3. Redimensionar Imágenes
- **URL**: `POST /resize`
- **Parámetros**:
  - `files`: Lista de imágenes.
  - `width`: Ancho en píxeles (opcional).
  - `height`: Alto en píxeles (opcional).
  - `percentage`: Porcentaje de escala (ej. `50` para reducir al 50%).
- **Respuesta**: Archivo de imagen o `.zip`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Redimensionar al 50%)
```bash
curl -X POST "http://localhost:7016/resize" \
  -F "files=@foto.jpg" \
  -F "percentage=50" \
  -o "foto_pequena.jpg"
```

### Ejemplo 2: Mediante Python (Ancho fijo 800px)
```python
import requests

url = "http://localhost:7016/resize"
data = {"width": 800}
files = [("files", ("banner.png", open("banner.png", "rb"), "image/png"))]

response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("banner_800px.png", "wb") as f:
        f.write(response.content)
    print("¡Imagen redimensionada con éxito!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t img-resize-service .

# Ejecutar el contenedor en el puerto 7016
docker run -d -p 7016:7016 --name img-resize-container img-resize-service
```
