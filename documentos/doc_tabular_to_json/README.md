# Tabular to JSON Microservice (Puerto 7021)

Microservicio para la **extracción y conversión de hojas de cálculo (CSV, Excel .xlsx, .xls) a formato JSON estructurado**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite transformar tablas de datos y planillas de cálculo en estructuras JSON normalizadas compuestas por listas de objetos o diccionarios multi-hoja. Es ideal para la integración de datos tabulares con APIs REST, bases de datos no relacionales y desarrollos frontend.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe el archivo de datos en `POST /convert` (`multipart/form-data`).
2. **Identificación de Formato**:
   - Si es `.csv`, se procesa directamente con `pandas.read_csv()`.
   - Si es Excel (`.xlsx` o `.xls`), se examina mediante `pandas.ExcelFile()`.
3. **Conversión Estructurada**:
   - Si contiene una sola hoja o es CSV, genera una lista de registros `[{"col1": "val1", ...}]`.
   - Si el libro de Excel tiene múltiples hojas, devuelve un objeto mapeando cada hoja a su lista de registros `{"Hoja1": [...], "Hoja2": [...]}`.
4. **Respuesta JSON**: Retorna el JSON estructurado utf-8 directamente al cliente.
5. **Limpieza Automática**: Borra los archivos temporales almacenados.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para arrastrar CSV/Excel, previsualizar y copiar/descargar el JSON.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "tabular-to-json"}`

### 3. Convertir Tabular a JSON
- **URL**: `POST /convert`
- **Parámetros**: `file` (Archivo `.csv`, `.xlsx` o `.xls`).
- **Respuesta**: Estructura de datos JSON.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7021/convert" \
  -F "file=@usuarios.csv" \
  -o "usuarios.json"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7021/convert"
with open("ventas.xlsx", "rb") as f:
    files = {"file": ("ventas.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    response = requests.post(url, files=files)

if response.status_code == 200:
    datos_json = response.json()
    print("--- Registros extraídos ---")
    print(datos_json)
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t doc-tabular-to-json-service .

# Ejecutar el contenedor en el puerto 7021
docker run -d -p 7021:7021 --name tabular-to-json-container doc-tabular-to-json-service
```
