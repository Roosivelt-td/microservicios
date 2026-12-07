# PDF Splitter Microservice (Puerto 7006)

Microservicio para **dividir y extraer páginas de documentos PDF** por bloques o rangos personalizados.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite fragmentar documentos extensos en archivos individuales o subconjuntos (ejemplo: extraer páginas 1-3 y 5). Si el resultado de la división produce múltiples archivos PDF, se empaquetan y devuelven automáticamente en un único archivo comprimido `.zip`.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe el PDF en `POST /split` junto con el modo de división (`mode="every"` o `mode="range"`).
2. **Procesamiento de Páginas (`pypdf`)**:
   - Modo `every`: Lee el PDF con `PdfReader` y genera un nuevo PDF cada $N$ páginas con `PdfWriter`.
   - Modo `range`: Parsea los rangos indicados (ej. `1-3, 5, 8-10`) y extrae únicamente esas páginas.
3. **Empaquetado ZIP**: Si se genera más de un archivo, se crea un paquete ZIP en disco con la librería `zipfile`.
4. **Respuesta y Limpieza**: Devuelve el `.zip` o `.pdf` final y borra los archivos temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web interactiva para dividir PDFs.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "pdf-splitter"}`

### 3. Dividir PDF
- **URL**: `POST /split`
- **Parámetros**:
  - `file`: Archivo PDF.
  - `mode`: Modo de división (`every` o `range`).
  - `pages_per_file`: Cantidad de páginas por archivo (si `mode="every"`).
  - `ranges`: Rangos de páginas (ej. `1-3,5` si `mode="range"`).
- **Respuesta**: Archivo `.zip` o `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Dividir cada 2 páginas)
```bash
curl -X POST "http://localhost:7006/split" \
  -F "file=@libro.pdf" \
  -F "mode=every" \
  -F "pages_per_file=2" \
  -o "pdf_dividido.zip"
```

### Ejemplo 2: Mediante Python (Extraer páginas específicas)
```python
import requests

url = "http://localhost:7006/split"
data = {"mode": "range", "ranges": "1-3,7"}

with open("manual.pdf", "rb") as f:
    files = {"file": ("manual.pdf", f, "application/pdf")}
    response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("paginas_extraidas.zip", "wb") as f_out:
        f_out.write(response.content)
    print("¡Páginas extraídas y guardadas en ZIP!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t pdf-splitter-service .

# Ejecutar el contenedor en el puerto 7006
docker run -d -p 7006:7006 --name pdf-splitter-container pdf-splitter-service
```
