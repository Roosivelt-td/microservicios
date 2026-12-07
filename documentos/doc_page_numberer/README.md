# Page Numberer Microservice (Puerto 7013)

Microservicio para **estampillar numeración de páginas automática en documentos PDF**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Inserta folios o pies de página dinámicos (ejemplo: "Página X de Y") centrados o en las esquinas inferiores de documentos PDF que carecen de numeración previa.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /number` con el PDF en `file` y la posición opcional (`position="bottom_center"`).
2. **Conteo de Páginas**: Lee el número total de páginas ($N$) con `pypdf.PdfReader`.
3. **Dibujo de Capas con ReportLab**: Para cada página $i$, crea un PDF transparente con el texto de numeración en las coordenadas exactas.
4. **Fusión de Capas**: Superpone el número dibujado sobre cada página del PDF original.
5. **Respuesta y Limpieza**: Retorna el PDF numerado y elimina los datos temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica para numerar PDFs.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "page-numberer"}`

### 3. Numerar PDF
- **URL**: `POST /number`
- **Parámetros**:
  - `file`: Archivo PDF.
  - `position`: Posición del número (`bottom_center`, `bottom_right`, `bottom_left`).
- **Respuesta**: Archivo binario `.pdf`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7013/number" \
  -F "file=@expediente.pdf" \
  -F "position=bottom_right" \
  -o "expediente_numerado.pdf"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7013/number"
data = {"position": "bottom_center"}

with open("tesis.pdf", "rb") as f:
    files = {"file": ("tesis.pdf", f, "application/pdf")}
    response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("tesis_numerada.pdf", "wb") as f_out:
        f_out.write(response.content)
    print("¡Números de página insertados con éxito!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t page-numberer-service .

# Ejecutar el contenedor en el puerto 7013
docker run -d -p 7013:7013 --name page-numberer-container page-numberer-service
```
