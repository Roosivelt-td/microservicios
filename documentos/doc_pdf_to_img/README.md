# PDF to Images Microservice (Puerto 7010)

Microservicio para **convertir cada página de un PDF en una imagen independiente (JPG/PNG) comprimida en un ZIP**.

---

## 🎯 ¿Para qué sirve y cuál es su objetivo?
Permite descomponer un PDF en un set de imágenes de alta resolución. Es ideal para extraer gráficos, diagramas o generar vistas previas de páginas.

---

## ⚙️ Flujo de Procesamiento Interno (Paso a Paso)
1. **Recepción HTTP**: Petición `POST /convert` recibiendo el PDF en `file` y opcionalmente el formato (`format="jpeg"` o `"png"`).
2. **Renderizado de Páginas**: Utiliza `pdf2image` (con binarios Poppler) para renderizar cada página como un objeto `PIL.Image`.
3. **Compresión ZIP**: Guarda cada página como `pagina_1.jpg`, `pagina_2.jpg`, etc., y las comprime en un paquete `.zip`.
4. **Respuesta y Limpieza**: Retorna el `.zip` y destruye los temporales.

---

## 🔌 Endpoints de la API REST

### 1. Interfaz Web
- **URL**: `GET /`
- **Descripción**: Interfaz gráfica web para extraer imágenes de PDFs.

### 2. Chequeo de Salud
- **URL**: `GET /health`
- **Respuesta**: `{"status": "active", "service": "pdf-to-img"}`

### 3. Convertir PDF a Imágenes
- **URL**: `POST /convert`
- **Parámetros**:
  - `file`: Archivo PDF.
  - `format`: Formato de imagen (`jpeg` o `png`).
- **Respuesta**: Archivo `.zip` con las imágenes.

---

## 💻 Ejemplos Prácticos de Consumo

### Ejemplo 1: Mediante `cURL` (Consola / Bash)
```bash
curl -X POST "http://localhost:7010/convert" \
  -F "file=@presentacion.pdf" \
  -F "format=jpeg" \
  -o "paginas_imagenes.zip"
```

### Ejemplo 2: Mediante Python (`requests`)
```python
import requests

url = "http://localhost:7010/convert"
with open("catalogo.pdf", "rb") as f:
    files = {"file": ("catalogo.pdf", f, "application/pdf")}
    response = requests.post(url, files=files)

if response.status_code == 200:
    with open("catalogo_imagenes.zip", "wb") as f_out:
        f_out.write(response.content)
    print("¡Imágenes extraídas y empaquetadas en ZIP!")
```

---

## 🐳 Despliegue con Docker
```bash
# Construir la imagen
docker build -t pdf-to-img-service .

# Ejecutar el contenedor en el puerto 7010
docker run -d -p 7010:7010 --name pdf-to-img-container pdf-to-img-service
```
