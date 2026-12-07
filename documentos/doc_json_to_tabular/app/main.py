import os
import tempfile
import json
import pandas as pd
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="JSON to Tabular Microservice", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def cleanup_file(filepath: str):
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
        except Exception:
            pass

HTML_RESPONSE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>JSON a Tabular - Microservicio</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        body { background-color: #0b0f19; color: #f8fafc; }
        .bento-card { background-color: #111827; border: 1px solid #1f2937; }
    </style>
</head>
<body class="font-sans min-h-screen flex flex-col justify-between p-6">

    <div class="max-w-2xl mx-auto w-full space-y-6">
        <header class="flex items-center justify-between border-b border-gray-800 pb-4">
            <div class="flex items-center space-x-3">
                <a href="http://localhost:7000" class="hover:text-indigo-400 transition flex items-center space-x-2">
                    <div class="bg-indigo-600 p-2 rounded-xl text-white">
                        <i class="fa-solid fa-table text-lg"></i>
                    </div>
                    <span class="font-bold text-lg text-white">JSON &rarr; Tabular</span>
                </a>
            </div>
            <span class="bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 px-3 py-1 rounded-full text-xs font-mono">
                Puerto 7022
            </span>
        </header>

        <main class="bento-card p-6 rounded-2xl space-y-5">
            <div>
                <h2 class="text-base font-bold text-white mb-1">Convertir JSON a Excel o CSV</h2>
                <p class="text-xs text-gray-400">Sube un archivo .json o pega una estructura de datos JSON para generar una planilla Excel (.xlsx) o archivo .csv.</p>
            </div>

            <form id="convertForm" onsubmit="submitConvert(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-gray-700 hover:border-indigo-500 rounded-2xl p-6 text-center cursor-pointer transition bg-gray-900/50">
                    <i class="fa-solid fa-file-code text-3xl text-indigo-400 mb-2"></i>
                    <p class="text-sm font-medium text-gray-200 mb-1">Arrastra tu archivo JSON aquí, o <span class="text-indigo-400 underline">busca</span></p>
                    <p class="text-xs text-gray-500">Soporta archivos .json</p>
                    <input type="file" id="file-input" accept=".json" class="hidden" onchange="handleFile(this.files[0])">
                </div>

                <div id="file-preview"></div>

                <div>
                    <label class="block text-xs font-semibold text-gray-400 mb-1">O pega tu JSON directamente aquí:</label>
                    <textarea id="jsonText" rows="4" placeholder='[{"nombre": "Ana", "edad": 28}, {"nombre": "Carlos", "edad": 34}]' class="w-full bg-gray-900 border border-gray-700 rounded-xl p-3 text-xs font-mono text-gray-200 focus:border-indigo-500 outline-none"></textarea>
                </div>

                <div>
                    <label class="block text-xs font-semibold text-gray-400 mb-1">Formato de Salida Deseado:</label>
                    <select id="outputFormat" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-2.5 text-xs text-white">
                        <option value="excel">Excel (.xlsx)</option>
                        <option value="csv">CSV (.csv)</option>
                    </select>
                </div>

                <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-file-excel"></i>
                    <span>Generar Planilla</span>
                </button>
            </form>

            <div id="notification" class="hidden p-3 rounded-xl text-xs"></div>
        </main>
    </div>

    <script>
        let selectedFile = null;
        const dropzone = document.getElementById('dropzone');
        const fileInput = document.getElementById('file-input');

        dropzone.addEventListener('click', () => fileInput.click());
        dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-indigo-900/40'); });
        dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-indigo-900/40'));
        dropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropzone.classList.remove('bg-indigo-900/40');
            if(e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
        });

        function handleFile(file) {
            selectedFile = file;
            const prev = document.getElementById('file-preview');
            prev.innerHTML = `
                <div class="flex items-center justify-between bg-gray-800 border border-gray-700 p-3 rounded-xl text-xs">
                    <span class="text-gray-300 font-medium">${file.name} (${(file.size/1024).toFixed(2)} KB)</span>
                    <button type="button" onclick="selectedFile=null;document.getElementById('file-preview').innerHTML='';" class="text-gray-400 hover:text-red-400">
                        <i class="fa-solid fa-xmark"></i>
                    </button>
                </div>`;
        }

        async function submitConvert(e) {
            e.preventDefault();
            const jsonText = document.getElementById('jsonText').value.trim();
            if(!selectedFile && !jsonText) { alert('Sube un archivo .json o pega una estructura de texto JSON.'); return; }

            const format = document.getElementById('outputFormat').value;
            let ext = format === 'excel' ? '.xlsx' : '.csv';
            let suggestedName = selectedFile ? selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + ext : 'datos_convertidos' + ext;

            let handle = null;
            if ('showSaveFilePicker' in window) {
                try {
                    const typeDesc = format === 'excel' ? 'Excel Spreadsheet' : 'CSV File';
                    const mime = format === 'excel' ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' : 'text/csv';
                    handle = await window.showSaveFilePicker({
                        suggestedName: suggestedName,
                        types: [{ description: typeDesc, accept: { [mime]: [ext] } }]
                    });
                } catch(err) {
                    if (err.name === 'AbortError') return;
                }
            }

            const fd = new FormData();
            if(selectedFile) fd.append('file', selectedFile);
            if(jsonText) fd.append('json_text', jsonText);
            fd.append('format', format);

            const notif = document.getElementById('notification');
            notif.className = 'p-3 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
            notif.textContent = 'Procesando JSON y generando planilla...';
            notif.classList.remove('hidden');

            try {
                const res = await fetch('/convert', { method: 'POST', body: fd });
                if(!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || 'Error al procesar JSON');
                }
                const blob = await res.blob();

                if (handle) {
                    const writable = await handle.createWritable();
                    await writable.write(blob);
                    await writable.close();
                } else {
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url; a.download = suggestedName;
                    a.click();
                }

                notif.className = 'p-3 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                notif.textContent = '¡Planilla generada y descargada con éxito!';
            } catch(err) {
                notif.className = 'p-3 rounded-xl text-xs bg-red-950/50 border border-red-500/30 text-red-300';
                notif.textContent = err.message;
            }
        }
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_RESPONSE

@app.get("/health")
def health_check():
    return {"status": "active", "service": "json-to-tabular"}

@app.post("/convert")
async def convert_json_to_tabular(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    json_text: Optional[str] = Form(None),
    format: str = Form("excel")
):
    raw_data = None
    if file:
        content = await file.read()
        try:
            raw_data = json.loads(content.decode("utf-8"))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"El archivo subido no es un JSON válido: {str(e)}")
    elif json_text and json_text.strip():
        try:
            raw_data = json.loads(json_text)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"El texto ingresado no es un JSON válido: {str(e)}")

    if raw_data is None:
        raise HTTPException(status_code=400, detail="Debes proporcionar un archivo .json o una cadena de texto JSON.")

    ext = ".xlsx" if format == "excel" else ".csv"
    temp_out = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
    temp_out.close()

    try:
        if isinstance(raw_data, list):
            df = pd.DataFrame(raw_data)
            if format == "excel":
                df.to_excel(temp_out.name, index=False, engine="openpyxl")
            else:
                df.to_csv(temp_out.name, index=False, encoding="utf-8-sig")
        elif isinstance(raw_data, dict):
            # If dictionary of lists (sheets)
            if format == "excel":
                with pd.ExcelWriter(temp_out.name, engine="openpyxl") as writer:
                    has_sheets = False
                    for key, val in raw_data.items():
                        if isinstance(val, list):
                            df = pd.DataFrame(val)
                            df.to_excel(writer, sheet_name=str(key)[:31], index=False)
                            has_sheets = True
                    if not has_sheets:
                        df = pd.DataFrame([raw_data])
                        df.to_excel(writer, sheet_name="Datos", index=False)
            else:
                # CSV format
                if any(isinstance(v, list) for v in raw_data.values()):
                    # Take first list found or normalize
                    first_list = next((v for v in raw_data.values() if isinstance(v, list)), [raw_data])
                    df = pd.DataFrame(first_list)
                else:
                    df = pd.DataFrame([raw_data])
                df.to_csv(temp_out.name, index=False, encoding="utf-8-sig")
        else:
            raise HTTPException(status_code=400, detail="Estructura JSON no válida para conversión tabular.")

        background_tasks.add_task(cleanup_file, temp_out.name)

        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if format == "excel" else "text/csv"
        filename = f"datos{ext}"

        return FileResponse(temp_out.name, media_type=media_type, filename=filename)

    except Exception as e:
        cleanup_file(temp_out.name)
        raise HTTPException(status_code=500, detail=f"Error al generar archivo tabular: {str(e)}")
