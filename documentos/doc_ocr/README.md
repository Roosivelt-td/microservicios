# OCR Microservice (Puerto 7007)

Microservicio de **Reconocimiento Óptico de Caracteres (OCR)** para extraer texto de imágenes o PDFs escaneados.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Convierte imágenes (JPG, PNG) y documentos PDF escaneados sin capa de texto seleccionable en texto plano editable `.txt` utilizando el motor inteligente Tesseract OCR.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /ocr` con el archivo (imagen o PDF) y el idioma deseado (`lang="spa"` para español).
2. **Conversión a Imagen**: Si el archivo recibido es un PDF, utiliza `pdf2image` (Poppler) para renderizar cada página a una imagen de alta resolución en memoria.
3. **Ejecución de Tesseract**: Procesa cada imagen mediante `pytesseract.image_to_string` extrayendo caracteres y palabras.
4. **Generación de Archivo TXT**: Compila el texto reconocido en un archivo `.txt` utf-8.
5. **Respuesta y Limpieza**: Devuelve el `.txt` y elimina los archivos temporales generados.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web para arrastrar escaneos y hacer OCR.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "ocr"}`

### 3. Extraer Texto (OCR)
- **URL**: `POST /ocr`
- **Parámetros**:
  - `file`: Archivo de imagen o PDF escaneado.
  - `lang`: Idioma del OCR (ej. `spa` o `eng`).
- **Respuesta**: Archivo binario `.txt`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7007/ocr" \
  -F "file=@recibo_escaneado.jpg" \
  -F "lang=spa" \
  -o "texto_extraido.txt"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7007/ocr"
data = {"lang": "spa"}

with open("documento_escaneado.pdf", "rb") as f:
    files = {"file": ("documento.pdf", f, "application/pdf")}
    response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    print("--- Texto Reconocido ---")
    print(response.text)
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t ocr-service .

# Ejecutar el contenedor en el puerto 7007
docker run -d -p 7007:7007 --name ocr-container ocr-service
```
