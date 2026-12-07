# Excel to PDF Microservice (Puerto 7009)

Microservicio de **conversión de planillas de cálculo de Microsoft Excel (.xlsx, .xls) a PDF**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite congelar hojas de cálculo y tablas financieras en un formato no editable `.pdf` listo para imprimir o enviar formalmente, convirtiendo libros enteros de Excel con fórmulas y formatos preserved.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe el archivo de Excel en `POST /convert` (`multipart/form-data`).
2. **Validación**: Comprueba que el archivo sea `.xlsx` o `.xls`.
3. **Renderizado con LibreOffice**: Invocación en modo silencioso (`soffice --headless --convert-to pdf`) para renderizar las hojas de cálculo a paginado PDF.
4. **Retorno y Limpieza**: Entrega el archivo `.pdf` y elimina los archivos temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para convertir archivos de Excel.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "excel-to-pdf"}`

### 3. Convertir Excel a PDF
- **URL**: `POST /convert`
- **Parámetros**: `file` (Archivo `.xlsx` o `.xls`).
- **Respuesta**: Archivo binario `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7009/convert" \
  -F "file=@balance.xlsx" \
  -o "balance_oficial.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7009/convert"
with open("ventas.xlsx", "rb") as f:
    files = {"file": ("ventas.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    response = requests.post(url, files=files)

if response.status_code == 200:
    with open("ventas.pdf", "wb") as f_out:
        f_out.write(response.content)
    print("¡Planilla Excel convertida a PDF!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t excel-to-pdf-service .

# Ejecutar el contenedor en el puerto 7009
docker run -d -p 7009:7009 --name excel-to-pdf-container excel-to-pdf-service
```
