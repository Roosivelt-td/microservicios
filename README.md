# Plataforma de Microservicios Documentales

Una solución basada en microservicios independientes orquestados con **Docker Compose**, diseñada para procesar y unificar documentos sin dejar rastro en el servidor (arquitectura *stateless* con limpieza automática).

---

## Estructura del Proyecto

```text
microservicios/
│
├── docker-compose.yml             # Orquestador general de contenedores
├── README.md                      # Documentación del proyecto
│
├── dashboard/                     # Dashboard principal (Puerto 7000)
│   ├── Dockerfile
│   ├── nginx.conf
│   └── index.html                 # Interfaz visual general con monitoreo de estado
│
├── pdf-merger-service/            # Microservicio 1: Unión de PDFs (Puerto 7001)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/main.py
│
├── doc-converter-service/         # Microservicio 2: Conversor Office a PDF (Puerto 7002)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/main.py
│
└── universal-merger-service/      # Microservicio 3: Unión Universal Word+PPT+PDF (Puerto 7003)
    ├── Dockerfile
    ├── requirements.txt
    └── app/main.py
```

---

## Microservicios y Puertos

| Microservicio | Carpeta | Puerto | Descripción |
| :--- | :--- | :--- | :--- |
| **Dashboard Principal** | `dashboard/` | `7000` | Interfaz gráfica general, monitoreo de salud (*health checks*) y herramientas de prueba. |
| **PDF Merger Service** | `pdf-merger-service/` | `7001` | Une múltiples archivos PDF seleccionados en un único archivo PDF. |
| **Doc Converter Service** | `doc-converter-service/` | `7002` | Convierte documentos Word (`.docx`, `.doc`) y PowerPoint (`.pptx`, `.ppt`) a PDF usando LibreOffice. |
| **Universal Merger Service** | `universal-merger-service/` | `7003` | Combina simultáneamente archivos Word, PPT y PDF en un único PDF (convierte Office a PDF al vuelo y une todo). |

---

## Requisitos Previos

- [Docker](https://www.docker.com/) instalado y en ejecución.
- [Docker Compose](https://docs.docker.com/compose/) instalado.

---

## Cómo Ejecutar la Plataforma

1. Abre una terminal en la carpeta raíz del proyecto (`D:/microservicios/microservicios`).
2. Ejecuta el siguiente comando para construir y levantar todos los microservicios:
   ```bash
   docker-compose up --build
   ```
3. Una vez iniciados los contenedores, abre tu navegador web y accede a:
   👉 **[http://localhost:7000](http://localhost:7000)**

---

## Características Clave

- **Despliegue Independiente**: Cada microservicio corre en su propio contenedor Docker y en un puerto dedicado.
- **Monitoreo en Tiempo Real**: El Dashboard verifica automáticamente el estado activo o inactivo de cada puerto/microservicio mediante llamadas periódicas a `/health`.
- **Cero Persistencia (Stateless)**: Todos los archivos procesados se manejan en directorios temporales seguros y son eliminados automáticamente tras completarse la descarga del cliente.
