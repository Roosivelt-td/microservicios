import os
import tempfile
import subprocess
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="PDF Compressor Microservice", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def cleanup_files(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception as e:
            print(f"Error limpiando {path}: {e}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>PDF Compressor Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-emerald-100 p-3 rounded-xl text-emerald-600">
                    <i class="fa-solid fa-compress text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">PDF Compressor Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8004 &bull; Optimización avanzada con QPDF</p>
                </div>
            </div>

            <form onsubmit="submitCompress(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-emerald-200 bg-emerald-50/30 hover:bg-emerald-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-emerald-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tu PDF aquí, o <span class="text-emerald-600 underline">busca en tu equipo</span></p>
                    <p class="text-xs text-gray-400">Archivo .pdf</p>
                    <input type="file" id="pdf-file" accept=".pdf" class="hidden" onchange="handleFile(this.files[0])">
                </div>

                <div id="preview"></div>

                <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-compress-arrows-alt"></i>
                    <span>Comprimir PDF y Guardar...</span>
                </button>
            </form>

            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>

        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('pdf-file');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-emerald-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-emerald-100'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-emerald-100');
                if(e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
            });

            function handleFile(file) {
                selectedFile = file;
                const prev = document.getElementById('preview');
                prev.innerHTML = `
                    <div class="flex items-center justify-between bg-white border p-3 rounded-xl shadow-xs text-xs">
                        <span class="font-medium text-gray-700">${file.name} (${(file.size/1024/1024).toFixed(2)} MB)</span>
                        <button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML='';" class="text-gray-400 hover:text-red-600">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>`;
            }

            async function submitCompress(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }

                let suggestedName = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_comprimido.pdf';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'Archivos PDF', accept: { 'application/pdf': ['.pdf'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('¿Qué nombre deseas darle al PDF comprimido?', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.pdf') ? customName : customName + '.pdf';
                }

                const fd = new FormData();
                fd.append('file', selectedFile);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-50 text-blue-700';
                notif.textContent = 'Comprimiendo PDF con QPDF...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/compress', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al comprimir PDF');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = `¡PDF comprimido con éxito! (Nuevo tamaño: ${(blob.size/1024/1024).toFixed(2)} MB)`;
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = `¡Comprimido con éxito! (${(blob.size/1024/1024).toFixed(2)} MB)`;
                    }
                } catch(err) {
                    notif.className = 'mt-4 p-3 rounded-lg text-xs bg-red-50 text-red-700';
                    notif.textContent = err.message;
                }
            }
        </script>
    </body>
    </html>
    """

@app.get("/health")
def health_check():
    return {"status": "active", "service": "pdf-compressor"}

@app.post("/compress")
async def compress_pdf(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="El archivo no es un PDF válido.")

    temp_in = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    temp_out = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    temp_in.close()
    temp_out.close()

    try:
        contents = await file.read()
        with open(temp_in.name, "wb") as f:
            f.write(contents)

        # Usar QPDF: herramienta experta en compresión de PDFs sin bloat
        # --compress-streams=y comprime los flujos de texto y objetos
        # --object-streams=generate agrupa objetos en flujos de objetos para reducir tamaño drásticamente
        # --linearize optimiza para descarga rápida
        cmd = [
            "qpdf",
            "--compress-streams=y",
            "--object-streams=generate",
            "--linearize",
            temp_in.name,
            temp_out.name
        ]

        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if process.returncode != 0 or not os.path.exists(temp_out.name) or os.path.getsize(temp_out.name) == 0:
            raise HTTPException(status_code=500, detail=f"Error en motor QPDF: {process.stderr}")

        background_tasks.add_task(cleanup_files, temp_in.name, temp_out.name)

        return FileResponse(
            temp_out.name,
            media_type="application/pdf",
            filename="comprimido.pdf"
        )
    except Exception as e:
        cleanup_files(temp_in.name, temp_out.name)
        raise HTTPException(status_code=500, detail=f"Error al comprimir PDF: {str(e)}")
