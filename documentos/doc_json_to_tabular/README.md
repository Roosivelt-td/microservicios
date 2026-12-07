# JSON to Tabular Microservice (Puerto 7022)

Microservicio para la **conversión de estructuras JSON a planillas de Excel (.xlsx) o archivos CSV (.csv)**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite transformar listas de objetos JSON o respuestas de APIs REST en hojas de cálculo formateadas para análisis financiero, reportería o manipulación en Microsoft Excel.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe un archivo `.json` o una cadena JSON en `POST /convert` (`multipart/form-data`) con la opción de formato (`format="excel"` o `"csv"`).
2. **Parsing e Inferencia con Pandas**: Convierte el objeto/lista JSON en un `pandas.DataFrame`.
   - Si el JSON es una lista de diccionarios, genera las columnas y filas automáticamente.
   - Si el JSON es un diccionario multi-clave con listas, crea múltiples pestañas (sheets) en el archivo de Excel.
3. **Generación de Archivo**: Exporta la planilla en un archivo temporal `.xlsx` (vía `openpyxl`) o `.csv`.
4. **Respuesta en Streaming**: Retorna el archivo binario generado y programa la eliminación inmediata de los temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para subir archivos `.json` o pegar texto JSON directamente.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "json-to-tabular"}`

### 3. Convertir JSON a Tabular
- **URL**: `POST /convert`
- **Parámetros**:
  - `file`: Archivo `.json` (opcional si se envía `json_text`).
  - `json_text`: Cadena de texto JSON (opcional si se envía `file`).
  - `format`: Formato de salida (`excel` o `csv`).
- **Respuesta**: Archivo `.xlsx` o `.csv`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Generar archivo Excel desde un archivo JSON)
```bash
curl -X POST "http://localhost:7022/convert" \
  -F "file=@usuarios.json" \
  -F "format=excel" \
  -o "reporte_usuarios.xlsx"
```

### Ejemplo 2: Mediante Python (Enviar texto JSON y recibir CSV)
```python
import requests
import json

url = "http://localhost:7022/convert"
data = {
    "json_text": json.dumps([{"id": 1, "nombre": "Juan"}, {"id": 2, "nombre": "Maria"}]),
    "format": "csv"
}

response = requests.post(url, data=data)

if response.status_code == 200:
    with open("tabla_usuarios.csv", "wb") as f:
        f.write(response.content)
    print("¡Archivo CSV generado con éxito desde JSON!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t doc-json-to-tabular-service .

# Ejecutar el contenedor en el puerto 7022
docker run -d -p 7022:7022 --name json-to-tabular-container doc-json-to-tabular-service
```
