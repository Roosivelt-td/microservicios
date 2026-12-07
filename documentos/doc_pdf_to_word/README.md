# PDF to Word Microservice (Puerto 7008)

Microservicio de **conversión de documentos PDF a Microsoft Word (.docx)** editables.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite recuperar documentos editables a partir de archivos PDF estáticos. Extrae párrafos, tablas, formatos de texto y gráficos manteniendo la estructura original para su modificación en Microsoft Word.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /convert` con el archivo PDF en `file`.
2. **Procesamiento con `pdf2docx`**: Instancia `pdf2docx.Converter` sobre el archivo temporal.
3. **Reconstrucción de Layout**: Analiza las tablas, párrafos, bloques de código e imágenes y las reconstruye en formato Office Open XML (`.docx`).
4. **Respuesta y Limpieza**: Devuelve el archivo `.docx` resultante y elimina de inmediato los archivos fuente y destino mediante `BackgroundTasks`.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para convertir PDFs a Word.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "pdf-to-word"}`

### 3. Convertir PDF a Word
- **URL**: `POST /convert`
- **Parámetros**: `file` (Archivo PDF).
- **Respuesta**: Archivo binario `.docx`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7008/convert" \
  -F "file=@contrato.pdf" \
  -o "contrato_editable.docx"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7008/convert"
with open("reporte.pdf", "rb") as f:
    files = {"file": ("reporte.pdf", f, "application/pdf")}
    response = requests.post(url, files=files)

if response.status_code == 200:
    with open("reporte.docx", "wb") as f_out:
        f_out.write(response.content)
    print("¡PDF convertido a Word con éxito!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t pdf-to-word-service .

# Ejecutar el contenedor en el puerto 7008
docker run -d -p 7008:7008 --name pdf-to-word-container pdf-to-word-service
```
