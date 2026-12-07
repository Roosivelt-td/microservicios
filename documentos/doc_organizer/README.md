# Document Organizer Microservice (Puerto 7014)

Microservicio para **renombrar y organizar masivamente lotes de archivos en un paquete ZIP**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Simplifica la estandarización y ordenamiento de archivos. Recibe una lista de archivos y aplica prefijos, sufijos y números secuenciales asignados por el usuario (ejemplo: `Factura_001_2026.pdf`, `Factura_002_2026.pdf`), empaquetando todo en un archivo `.zip`.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Recibe múltiples archivos en `POST /organize` junto con los parámetros `prefix` y `suffix`.
2. **Renombrado Secuencial**: Itera sobre la lista de archivos preservando la extensión original y construyendo el nuevo nombre estandarizado:
   `<prefix>_<index>_<suffix>.<ext>`
3. **Empaquetado ZIP**: Añade cada archivo con su nuevo nombre dentro de una estructura `zipfile`.
4. **Respuesta y Limpieza**: Retorna el archivo `.zip` organizado y borra los archivos temporales.

---

## 肘 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web para renombrar lotes de archivos.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "doc-organizer"}`

### 3. Organizar Archivos
- **URL**: `POST /organize`
- **Parámetros**:
  - `files`: Lista de archivos.
  - `prefix`: Prefijo para los nombres (ej. `Factura`).
  - `suffix`: Sufijo para los nombres (ej. `2026`).
- **Respuesta**: Archivo `.zip`.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7014/organize" \
  -F "files=@doc_a.pdf" \
  -F "files=@doc_b.pdf" \
  -F "prefix=Documento" \
  -F "suffix=Oficial" \
  -o "archivos_organizados.zip"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7014/organize"
data = {"prefix": "Informe", "suffix": "Q1"}
files = [
    ("files", ("raw1.pdf", open("raw1.pdf", "rb"), "application/pdf")),
    ("files", ("raw2.pdf", open("raw2.pdf", "rb"), "application/pdf")),
]

response = requests.post(url, data=data, files=files)

if response.status_code == 200:
    with open("lote_organizado.zip", "wb") as f:
        f.write(response.content)
    print("¡Lote de archivos renombrado y comprimido en ZIP!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t doc-organizer-service .

# Ejecutar el contenedor en el puerto 7014
docker run -d -p 7014:7014 --name doc-organizer-container doc-organizer-service
```
