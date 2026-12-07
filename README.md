# Plataforma de Microservicios Documentales y Multimedia

Una solución integral basada en **22 microservicios independientes + 1 Dashboard principal** orquestados con **Docker Compose**, diseñada para procesar, transformar y unificar documentos y archivos multimedia sin dejar rastro en el servidor (arquitectura *stateless* con limpieza automática).

---

## 📁 Estructura del Proyecto

```text
microservicios/
│
├── docker-compose.yml                     # Orquestador general de contenedores
├── README.md                              # Documentación general del proyecto
│
├── dashboard/                             # Dashboard Principal (Puerto 7000)
│   ├── Dockerfile
│   ├── nginx.conf
│   └── index.html                         # Panel visual de control y monitoreo
│
├── documentos/                            # Módulo de Documentos y PDFs
│   ├── doc_pdf_merger/                    # Puerto 7001 - Unión de PDFs
│   ├── doc_office_converter/              # Puerto 7002 - Conversor Word/PPT a PDF
│   ├── doc_universal_merger/              # Puerto 7003 - Unión Universal (Word+PPT+PDF)
│   ├── doc_pdf_compressor/                # Puerto 7004 - Compresor y Optimizador PDF
│   ├── doc_img_to_pdf/                    # Puerto 7005 - Conversor Imágenes a PDF
│   ├── doc_pdf_splitter/                  # Puerto 7006 - Divisor/Extractor de PDFs
│   ├── doc_ocr/                           # Puerto 7007 - Reconocimiento de Texto (OCR)
│   ├── doc_pdf_to_word/                   # Puerto 7008 - Conversor PDF a Word (.docx)
│   ├── doc_excel_to_pdf/                  # Puerto 7009 - Conversor Excel a PDF
│   ├── doc_pdf_to_img/                    # Puerto 7010 - Conversor PDF a Imágenes (ZIP)
│   ├── doc_comparator/                    # Puerto 7011 - Comparador de Documentos (HTML)
│   ├── doc_watermark/                     # Puerto 7012 - Marcas de Agua en PDFs
│   ├── doc_page_numberer/                 # Puerto 7013 - Numeración de Páginas en PDFs
│   ├── doc_organizer/                     # Puerto 7014 - Organizador y Renombrador en Lote
│   ├── doc_tabular_to_json/               # Puerto 7021 - Conversor CSV/Excel a JSON
│   └── doc_json_to_tabular/               # Puerto 7022 - Conversor JSON a Excel/CSV
│
└── multimedia/                            # Módulo Multimedia e Imágenes
    ├── media_bg_remove/                   # Puerto 7015 - Eliminador de Fondo con IA (Rembg)
    ├── media_img_resize/                  # Puerto 7016 - Redimensionador de Imágenes en Lote
    ├── media_img_convert/                 # Puerto 7017 - Conversor Multiformato de Imagen
    ├── media_video_compressor/            # Puerto 7018 - Compresor de Video (FFmpeg)
    ├── media_thumbnail_generator/         # Puerto 7019 - Extractor de Miniaturas de Video
    └── media_audio_transcriber/           # Puerto 7020 - Transcriptor de Audio a Texto
```

---

## 🚀 Tabla General de Microservicios y Puertos

| # | Microservicio | Carpeta / Módulo | Puerto | Descripción y Función Principal |
|---|---|---|---|---|
| **0** | **Dashboard Principal** | `dashboard/` | `7000` | Panel visual interactivo con acceso a todos los servicios y chequeo de salud en tiempo real. |
| **1** | **PDF Merger** | `documentos/doc_pdf_merger/` | `7001` | Une múltiples archivos PDF seleccionados en un único archivo PDF ordenado. |
| **2** | **Doc Converter** | `documentos/doc_office_converter/` | `7002` | Convierte documentos Word (`.doc`, `.docx`) y PowerPoint (`.ppt`, `.pptx`) a PDF usando LibreOffice. |
| **3** | **Universal Merger** | `documentos/doc_universal_merger/` | `7003` | Une simultáneamente archivos mixtos Word + PowerPoint + PDF en un único PDF estandarizado. |
| **4** | **PDF Compressor** | `documentos/doc_pdf_compressor/` | `7004` | Reduce significativamente el peso en MB de archivos PDF mediante la optimización de flujos con QPDF. |
| **5** | **Images to PDF** | `documentos/doc_img_to_pdf/` | `7005` | Agrupa fotografías y escaneos (`.jpg`, `.png`, `.webp`) en un único documento PDF con Pillow. |
| **6** | **PDF Splitter** | `documentos/doc_pdf_splitter/` | `7006` | Divide documentos PDF por bloques de páginas o extrae rangos específicos empaquetando en ZIP. |
| **7** | **OCR Recognition** | `documentos/doc_ocr/` | `7007` | Extrae el texto editable de imágenes y PDFs escaneados usando Tesseract OCR (`.txt`). |
| **8** | **PDF to Word** | `documentos/doc_pdf_to_word/` | `7008` | Convierte archivos PDF en documentos de Microsoft Word (`.docx`) totalmente editables con `pdf2docx`. |
| **9** | **Excel to PDF** | `documentos/doc_excel_to_pdf/` | `7009` | Convierte planillas de cálculo de Microsoft Excel (`.xlsx`, `.xls`) a PDF utilizando LibreOffice. |
| **10** | **PDF to Images** | `documentos/doc_pdf_to_img/` | `7010` | Convierte cada página de un documento PDF en imágenes independientes comprimidas en un ZIP. |
| **11** | **Doc Comparator** | `documentos/doc_comparator/` | `7011` | Compara el texto de dos documentos y genera un reporte HTML visual resaltando las diferencias. |
| **12** | **Mass Watermark** | `documentos/doc_watermark/` | `7012` | Estampa marcas de agua diagonales personalizadas (ej. CONFIDENCIAL) en todas las páginas de un PDF. |
| **13** | **Page Numberer** | `documentos/doc_page_numberer/` | `7013` | Inserta números de página y folios automáticos (ej. "Página X de Y") en documentos PDF. |
| **14** | **Doc Organizer** | `documentos/doc_organizer/` | `7014` | Renombra y organiza masivamente lotes de archivos según prefijos y secuencia en un paquete ZIP. |
| **15** | **Background Remover** | `multimedia/media_bg_remove/` | `7015` | Elimina el fondo de imágenes automáticamente mediante Inteligencia Artificial (`rembg` / `u2net`). |
| **16** | **Image Resizer** | `multimedia/media_img_resize/` | `7016` | Redimensiona lotes de imágenes especificando ancho/alto en píxeles o porcentaje de escala. |
| **17** | **Image Converter** | `multimedia/media_img_convert/` | `7017` | Convierte imágenes entre múltiples formatos (`PNG`, `JPG`, `WEBP`, `GIF`, `TIFF`). |
| **18** | **Video Compressor** | `multimedia/media_video_compressor/` | `7018` | Comprime archivos de video mediante FFmpeg ajustando el factor de calidad constante (CRF H.264). |
| **19** | **Thumbnail Generator**| `multimedia/media_thumbnail_generator/` | `7019` | Extrae fotogramas clave y miniaturas de archivos de video en un tiempo exacto (JPEG). |
| **20** | **Audio Transcriber** | `multimedia/media_audio_transcriber/` | `7020` | Transcribe archivos de audio (`.mp3`, `.wav`, `.m4a`) a texto estructurado en múltiples idiomas. |
| **21** | **Tabular to JSON** | `documentos/doc_tabular_to_json/` | `7021` | Extrae y convierte tablas CSV y planillas Excel (`.xlsx`, `.xls`) a JSON estructurado. |
| **22** | **JSON to Tabular** | `documentos/doc_json_to_tabular/` | `7022` | Convierte datos y listas JSON a planillas de Microsoft Excel (`.xlsx`) o archivos CSV (`.csv`). |

---

## 🛠️ Requisitos Previos

- [Docker](https://www.docker.com/) instalado y en ejecución.
- [Docker Compose](https://docs.docker.com/compose/) instalado.

---

## ⚙️ Cómo Ejecutar la Plataforma

1. Abre una terminal en la carpeta raíz del proyecto:
   ```bash
   cd /ruta/a/microservicios
   ```

2. Construye y levanta los 21 contenedores de la plataforma:
   ```bash
   docker-compose up -d --build
   ```

3. Abre tu navegador web y accede al Dashboard general:
   👉 **[http://localhost:7000](http://localhost:7000)**

---

## ✨ Características Claves de la Arquitectura

- **Despliegue Independiente y Modular**: Cada microservicio corre en su propio contenedor aislado y escucha en su puerto dedicado (rango 7000 - 7020).
- **Monitoreo Centralizado**: El Dashboard verifica dinámicamente el estado activo o inactivo de cada puerto/servicio consultando el endpoint `/health`.
- **Cero Persistencia (Stateless)**: Todos los archivos subidos se procesan en carpetas temporales seguras y son destruidos automáticamente de inmediato tras la descarga del cliente.
