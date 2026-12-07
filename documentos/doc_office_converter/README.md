# Doc Converter Microservice (Puerto 7002)

Microservicio especializado en la **conversión fidedigna de documentos de Microsoft Office (Word y PowerPoint) a PDF**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Convierte archivos Word (`.doc`, `.docx`) y PowerPoint (`.ppt`, `.pptx`) a formato PDF estandarizado garantizando la preservación de estilos, fuentes y maquetación. Utiliza el motor oficial LibreOffice en modo Headless dentro del contenedor.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe el archivo de Office en el endpoint `POST /convert` (`multipart/form-data`).
2. **Validación de Extensión**: Verifica que la extensión pertenezca a un tipo de documento permitido (`.doc`, `.docx`, `.ppt`, `.pptx`).
3. **Invocación de LibreOffice Headless**: Ejecuta un subproceso del sistema:
   `soffice --headless --convert-to pdf <archivo_entrada> --outdir <dir_temporal>`
4. **Generación de Salida**: Obtiene el archivo `.pdf` resultante generado en el directorio temporal.
5. **Streaming y Destrucción**: Entrega el archivo mediante `FileResponse` y programa la eliminación inmediata de los temporales con `BackgroundTasks`.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web Interactiva
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web interactiva para arrastrar archivos Office.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "doc-converter"}`

### 3. Convertir Documento
- **URL**: `POST /convert`
- **Parámetros**: `file` (Archivo `.doc`, `.docx`, `.ppt`, `.pptx`).
- **Respuesta**: Archivo binario `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7002/convert" \
  -F "file=@informe.docx" \
  -o "informe_convertido.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7002/convert"
with open("presentacion.pptx", "rb") as f:
    files = {"file": ("presentacion.pptx", f, "application/vnd.openxmlformats-officedocument.presentationml.presentation")}
    response = requests.post(url, files=files)

if response.status_code == 200:
    with open("presentacion.pdf", "wb") as f_out:
        f_out.write(response.content)
    print("¡Documento convertido a PDF!")
else:
    print("Error:", response.text)
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t doc-converter-service .

# Ejecutar el contenedor en el puerto 7002
docker run -d -p 7002:7002 --name doc-converter-container doc-converter-service
```
