# Watermark Microservice (Puerto 7012)

Microservicio para la **aplicación masiva de marcas de agua diagonales en documentos PDF**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite estampillar leyendas de confidencialidad o propiedad intelectual (ejemplos: "CONFIDENCIAL", "COPIA NO VALIDA", "SOLO PARA USO INTERNO") de forma transparente y en diagonal a lo largo de todas las páginas de un archivo PDF.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe el PDF y el texto de la marca de agua (`watermark_text`) en `POST /watermark`.
2. **Generación de Marca con ReportLab**: Crea en memoria un PDF transparente con el texto rotado en diagonal (a 45 grados) mediante `reportlab.pdfgen.canvas`.
3. **Superposición de Capas con PyPDF**: Itera sobre las páginas del PDF original y las combina (`merge_page`) con la capa de la marca de agua.
4. **Respuesta y Limpieza**: Devuelve el PDF resultante estampillado y borra los archivos temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para ingresar texto y personalizar marca de agua.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "watermark"}`

### 3. Aplicar Marca de Agua
- **URL**: `POST /watermark`
- **Parámetros**:
  - `file`: Archivo PDF.
  - `text`: Texto de la marca de agua (ej. "CONFIDENCIAL").
- **Respuesta**: Archivo binario `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7012/watermark" \
  -F "file=@documento.pdf" \
  -F "text=CONFIDENCIAL" \
  -o "documento_marcado.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7012/watermark"
data = {"text": "PROPIEDAD PRIVADA"}

with open("informe.pdf", "rb") as f:
    files = {"file": ("informe.pdf", f, "application/pdf")}
    response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("informe_marcado.pdf", "wb") as f_out:
        f_out.write(response.content)
    print("¡Marca de agua estampada exitosamente!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t watermark-service .

# Ejecutar el contenedor en el puerto 7012
docker run -d -p 7012:7012 --name watermark-container watermark-service
```
