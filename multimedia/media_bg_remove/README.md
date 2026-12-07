# Background Remover Microservice (Puerto 7015)

Microservicio impulsado por IA para la **eliminación automática del fondo en imágenes**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Aísla y remueve el fondo de fotografías de productos, retratos o imágenes publicitarias generando un archivo PNG con canal alfa de transparencia pura sin requerir intervención manual.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /remove` con la imagen original en `file` (`multipart/form-data`).
2. **Inferencia con Rembg / ONNX**: Carga el modelo de red neuronal segmentadora `u2net` mediante `rembg.remove()`.
3. **Generación de Máscara y Transparencia**: Procesa la matriz de píxeles calculando el canal alfa para descartar el fondo.
4. **Respuesta en PNG**: Retorna la imagen resultante comprimida como `image/png`.
5. **Destrucción de Temporales**: Elimina la imagen fuente de disco mediante `BackgroundTasks`.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para arrastrar imágenes y remover su fondo.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "bg-remove"}`

### 3. Eliminar Fondo
- **URL**: `POST /remove`
- **Parámetros**: `file` (Archivo de imagen JPG, PNG, WEBP).
- **Respuesta**: Imagen transparente `.png`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7015/remove" \
  -F "file=@producto.jpg" \
  -o "producto_sin_fondo.png"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7015/remove"
with open("retrato.jpg", "rb") as f:
    files = {"file": ("retrato.jpg", f, "image/jpeg")}
    response = requests.post(url, files=files)

if response.status_code == 200:
    with open("retrato_transparente.png", "wb") as f_out:
        f_out.write(response.content)
    print("¡Fondo removido con éxito!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t bg-remove-service .

# Ejecutar el contenedor en el puerto 7015
docker run -d -p 7015:7015 --name bg-remove-container bg-remove-service
```
