# Document Comparator Microservice (Puerto 7011)

Microservicio de **comparación de documentos de texto y PDF con reporte de diferencias en HTML**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Compara dos documentos diferentes (`file1` y `file2`) y genera una auditoría visual resaltando adiciones, eliminaciones y modificaciones línea por línea en una interfaz gráfica interactiva en formato HTML.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /compare` con `file1` (versión original) y `file2` (versión modificada).
2. **Extracción de Texto**:
   - Si los archivos son PDF, extrae el texto plano mediante `pypdf`.
   - Si son archivos `.txt` o `.docx`, lee su contenido de texto plano.
3. **Diff con `difflib`**: Utiliza `difflib.HtmlDiff` para calcular las diferencias y generar una tabla HTML comparativa con resaltado de sintaxis y colores.
4. **Respuesta y Limpieza**: Devuelve el archivo `.html` interactivo y elimina los temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para subir 2 archivos y ver la comparación.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "doc-comparator"}`

### 3. Comparar Documentos
- **URL**: `POST /compare`
- **Parámetros**: `file1`, `file2` (Archivos PDF o de texto).
- **Respuesta**: Archivo `.html` interactivo.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7011/compare" \
  -F "file1=@contrato_v1.pdf" \
  -F "file2=@contrato_v2.pdf" \
  -o "comparativa.html"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7011/compare"
files = {
    "file1": ("v1.pdf", open("v1.pdf", "rb"), "application/pdf"),
    "file2": ("v2.pdf", open("v2.pdf", "rb"), "application/pdf")
}

response = requests.post(url, files=files)

if response.status_code == 200:
    with open("resultado_diff.html", "wb") as f:
        f.write(response.content)
    print("¡Reporte de diferencias generado!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t doc-comparator-service .

# Ejecutar el contenedor en el puerto 7011
docker run -d -p 7011:7011 --name doc-comparator-container doc-comparator-service
```
