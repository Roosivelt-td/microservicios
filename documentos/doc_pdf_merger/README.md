# PDF Merger Microservice (Puerto 7001)

Microservicio de alto rendimiento diseñado para **unir múltiples documentos PDF** en un único archivo PDF final.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite consolidar múltiples archivos PDF en uno solo respetando el orden exacto de subida. Funciona de manera 100% **stateless** (sin estado): procesa los documentos en carpetas temporales aisladas y destruye los archivos fuente e intermedios automáticamente inmediatamente después de entregar la respuesta al cliente.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: El cliente realiza una petición `POST /merge` enviando la lista de archivos en el parámetro `files` (`multipart/form-data`).
2. **Almacenamiento Temporal**: Se crea un directorio temporal aislado (`tempfile.mkdtemp`) donde se guardan los archivos subidos.
3. **Unión con PyPDF**: Se utiliza la librería Python `pypdf` (`PdfMerger`) para iterar y acoplar las páginas de cada documento secuencialmente.
4. **Respuesta en Streaming**: Se retorna el documento final combinando como `FileResponse` (`application/pdf`).
5. **Limpieza Automática (Stateless)**: Mediante `BackgroundTasks` de FastAPI, se invoca una función de limpieza que elimina el directorio temporal y todo su contenido.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web Interactiva
- **URL**: `GET /`
- **Descripción**: Carga la interfaz de usuario moderna con vista previa de archivos y arrastrar/soltar.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "pdf-merger"}`

### 3. Unir PDFs
- **URL**: `POST /merge`
- **Parámetros**: `files` (Lista de archivos PDF via `multipart/form-data`).
- **Respuesta**: Archivo binario `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7001/merge" \
  -F "files=@documento1.pdf" \
  -F "files=@documento2.pdf" \
  -o "pdf_unificado.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7001/merge"
files = [
    ("files", ("doc1.pdf", open("doc1.pdf", "rb"), "application/pdf")),
    ("files", ("doc2.pdf", open("doc2.pdf", "rb"), "application/pdf")),
]

response = requests.post(url, files=files)

if response.status_code == 200:
    with open("pdf_combinado.pdf", "wb") as f:
        f.write(response.content)
    print("¡PDFs unidos con éxito!")
else:
    print("Error:", response.text)
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t pdf-merger-service .

# Ejecutar el contenedor en el puerto 7001
docker run -d -p 7001:7001 --name pdf-merger-container pdf-merger-service
```
