# PDF Compressor Microservice (Puerto 7004)

Microservicio de optimización y **compresión real de archivos PDF** mediante limpieza de flujos y reestructuración interna.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Reduce significativamente el peso en megabytes de archivos PDF sin comprometer la legibilidad del texto ni la calidad visible de las imágenes. Utiliza la herramienta del sistema `qpdf` (con linealización y optimización de objetos).

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /compress` con el archivo PDF adjunto.
2. **Guarda Temporal**: Guarda el PDF subido en una ruta aislada en `/tmp`.
3. **Ejecución de QPDF**: Ejecuta la instrucción de optimización binaria:
   `qpdf --linearize --optimize-images <input.pdf> <output.pdf>`
4. **Retorno y Limpieza**: Devuelve el PDF comprimido al cliente y programa la eliminación inmediata de los archivos de entrada y salida mediante `BackgroundTasks`.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web para comprimir PDFs.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "pdf-compressor"}`

### 3. Comprimir PDF
- **URL**: `POST /compress`
- **Parámetros**: `file` (Archivo PDF).
- **Respuesta**: Archivo binario `.pdf` optimizado.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7004/compress" \
  -F "file=@documento_pesado.pdf" \
  -o "documento_comprimido.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7004/compress"
with open("manual.pdf", "rb") as f:
    files = {"file": ("manual.pdf", f, "application/pdf")}
    response = requests.post(url, files=files)

if response.status_code == 200:
    with open("manual_comprimido.pdf", "wb") as f_out:
        f_out.write(response.content)
    print("¡PDF comprimido exitosamente!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t pdf-compressor-service .

# Ejecutar el contenedor en el puerto 7004
docker run -d -p 7004:7004 --name pdf-compressor-container pdf-compressor-service
```
