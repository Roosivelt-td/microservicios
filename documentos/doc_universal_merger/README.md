# Universal Merger Microservice (Puerto 7003)

Microservicio híbrido avanzado para la **conversión y unificación simultánea de archivos heterogéneos (Word + PowerPoint + PDF)**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Resuelve el problema de combinar diferentes formatos documentales sin requerir conversión manual previa por parte del usuario. Permite enviar una lista mixta de archivos (`.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`), convierte automáticamente los archivos de Office a PDF al vuelo y une todos los documentos en un único PDF ordenado.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción Mixta**: Recibe múltiples archivos en `POST /merge-universal` (`multipart/form-data`).
2. **Detección y Conversión Inteligente**:
   - Si el archivo ya es un PDF, se incluye directamente.
   - Si es Word o PowerPoint, se convierte a PDF en segundo plano usando LibreOffice Headless.
3. **Ensamble Secuencial**: Todos los PDFs resultantes se concatenan en orden de carga utilizando `pypdf` (`PdfMerger`).
4. **Retorno Stateless**: Devuelve el PDF consolidado final y elimina de inmediato los archivos fuente y temporales del servidor.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web Interactiva
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web con vista previa de archivos mixtos.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "universal-merger"}`

### 3. Unión Universal
- **URL**: `POST /merge-universal`
- **Parámetros**: `files` (Lista de archivos `.pdf`, `.docx`, `.pptx`).
- **Respuesta**: Archivo binario `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7003/merge-universal" \
  -F "files=@caratula.pdf" \
  -F "files=@contenido.docx" \
  -F "files=@diapositivas.pptx" \
  -o "documento_final_unificado.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7003/merge-universal"
files = [
    ("files", ("intro.docx", open("intro.docx", "rb"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
    ("files", ("anexo.pdf", open("anexo.pdf", "rb"), "application/pdf")),
]

response = requests.post(url, files=files)

if response.status_code == 200:
    with open("resultado_universal.pdf", "wb") as f:
        f.write(response.content)
    print("¡Archivos heterogéneos unidos con éxito!")
else:
    print("Error:", response.text)
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t universal-merger-service .

# Ejecutar el contenedor en el puerto 7003
docker run -d -p 7003:7003 --name universal-merger-container universal-merger-service
```
