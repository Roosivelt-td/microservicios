import os
import tempfile
import json
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Tabular to JSON Microservice", version="1.0.0")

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
    <title>Tabular a JSON - Microservicio</title>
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
                        <i class="fa-solid fa-file-code text-lg"></i>
                    </div>
                    <span class="font-bold text-lg text-white">Tabular &rarr; JSON</span>
                </a>
            </div>
            <span class="bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 px-3 py-1 rounded-full text-xs font-mono">
                Puerto 7021
            </span>
        </header>

        <main class="bento-card p-6 rounded-2xl space-y-5">
            <div>
                <h2 class="text-base font-bold text-white mb-1">Convertir CSV o Excel a JSON</h2>
                <p class="text-xs text-gray-400">Sube un archivo de hoja de cálculo (.csv, .xlsx, .xls) para extraer su contenido en formato JSON estructurado.</p>
            </div>

            <form id="convertForm" onsubmit="submitConvert(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-gray-700 hover:border-indigo-500 rounded-2xl p-6 text-center cursor-pointer transition bg-gray-900/50">
                    <i class="fa-solid fa-file-csv text-3xl text-indigo-400 mb-2"></i>
                    <p class="text-sm font-medium text-gray-200 mb-1">Arrastra tu archivo CSV o Excel aquí, o <span class="text-indigo-400 underline">busca</span></p>
                    <p class="text-xs text-gray-500">Soporta .csv, .xlsx, .xls</p>
                    <input type="file" id="file-input" accept=".csv, .xlsx, .xls" class="hidden" onchange="handleFile(this.files[0])">
                </div>

                <div id="file-preview"></div>

                <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-code"></i>
                    <span>Convertir a JSON</span>
                </button>
            </form>

            <div id="resultSection" class="hidden space-y-3 pt-2 border-t border-gray-800">
                <div class="flex items-center justify-between">
                    <label class="block text-xs font-semibold text-gray-300">Resultado JSON:</label>
                    <div class="flex space-x-2">
                        <button onclick="copyJson()" class="bg-gray-800 hover:bg-gray-700 text-gray-200 px-3 py-1.5 rounded-lg text-xs border border-gray-700 transition">
                            <i class="fa-regular fa-copy mr-1"></i> Copiar
                        </button>
                        <button onclick="downloadJson()" class="bg-indigo-600 hover:bg-indigo-700 text-white px-3 py-1.5 rounded-lg text-xs font-medium transition">
                            <i class="fa-solid fa-download mr-1"></i> Guardar .json
                        </button>
                    </div>
                </div>
                <textarea id="jsonOutput" rows="8" class="w-full bg-gray-900 border border-gray-700 rounded-xl p-3 text-xs font-mono text-emerald-400" readonly></textarea>
            </div>

            <div id="notification" class="hidden p-3 rounded-xl text-xs"></div>
        </main>
    </div>

    <script>
        let selectedFile = null;
        let lastJsonResult = null;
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
            if(!selectedFile) { alert('Selecciona un archivo CSV o Excel'); return; }

            const fd = new FormData();
            fd.append('file', selectedFile);

            const notif = document.getElementById('notification');
            notif.className = 'p-3 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
            notif.textContent = 'Procesando y convirtiendo a JSON...';
            notif.classList.remove('hidden');

            try {
                const res = await fetch('/convert', { method: 'POST', body: fd });
                if(!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || 'Error al procesar archivo');
                }
                const data = await res.json();
                lastJsonResult = data;
                document.getElementById('jsonOutput').value = JSON.stringify(data, null, 2);
                document.getElementById('resultSection').classList.remove('hidden');

                notif.className = 'p-3 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                notif.textContent = '¡Conversión a JSON completada con éxito!';
            } catch(err) {
                notif.className = 'p-3 rounded-xl text-xs bg-red-950/50 border border-red-500/30 text-red-300';
                notif.textContent = err.message;
            }
        }

        function copyJson() {
            if(!lastJsonResult) return;
            navigator.clipboard.writeText(JSON.stringify(lastJsonResult, null, 2));
            alert('¡JSON copiado al portapapeles!');
        }

        async function downloadJson() {
            if(!lastJsonResult) return;
            let suggestedName = selectedFile ? selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '.json' : 'datos.json';
            const str = JSON.stringify(lastJsonResult, null, 2);
            const blob = new Blob([str], { type: 'application/json' });

            if ('showSaveFilePicker' in window) {
                try {
                    const handle = await window.showSaveFilePicker({
                        suggestedName: suggestedName,
                        types: [{ description: 'JSON File', accept: { 'application/json': ['.json'] } }]
                    });
                    const writable = await handle.createWritable();
                    await writable.write(blob);
                    await writable.close();
                    return;
                } catch(err) {
                    if (err.name === 'AbortError') return;
                }
            }

            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url; a.download = suggestedName;
            a.click();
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
    return {"status": "active", "service": "tabular-to-json"}

@app.post("/convert")
async def convert_tabular_to_json(file: UploadFile = File(...)):
    filename = file.filename.lower()
    if not (filename.endswith(".csv") or filename.endswith(".xlsx") or filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="Formato no soportado. Sube un archivo .csv, .xlsx o .xls.")

    suffix = os.path.splitext(filename)[1]
    temp_in = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_in.close()

    try:
        content = await file.read()
        with open(temp_in.name, "wb") as f:
            f.write(content)

        if filename.endswith(".csv"):
            df = pd.read_csv(temp_in.name)
            df = df.where(pd.notnull(df), None)
            result = df.to_dict(orient="records")
        else:
            excel_file = pd.ExcelFile(temp_in.name)
            if len(excel_file.sheet_names) == 1:
                df = pd.read_excel(temp_in.name, sheet_name=0)
                df = df.where(pd.notnull(df), None)
                result = df.to_dict(orient="records")
            else:
                result = {}
                for sheet in excel_file.sheet_names:
                    df = pd.read_excel(temp_in.name, sheet_name=sheet)
                    df = df.where(pd.notnull(df), None)
                    result[sheet] = df.to_dict(orient="records")

        cleanup_file(temp_in.name)
        return result

    except Exception as e:
        cleanup_file(temp_in.name)
        raise HTTPException(status_code=500, detail=f"Error al procesar el archivo: {str(e)}")
