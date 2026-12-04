import os
import tempfile
import zipfile
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Document Organizer Microservice", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def cleanup_all(path: str):
    try:
        if os.path.exists(path):
            if os.path.isdir(path):
                for root, dirs, files in os.walk(path, topdown=False):
                    for name in files:
                        os.remove(os.path.join(root, name))
                    for name in dirs:
                        os.rmdir(os.path.join(root, name))
                os.rmdir(path)
            else:
                os.remove(path)
    except Exception as e:
        print(f"Error limpiando {path}: {e}")

@app.get("/health")
def health():
    return {"status": "active", "service": "doc-organizer-service"}

@app.post("/organize")
async def organize_documents(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    prefix: str = Form(""),
    suffix: str = Form(""),
    start_number: int = Form(1)
):
    if not files:
        raise HTTPException(status_code=400, detail="No se proporcionaron archivos")

    temp_dir = tempfile.mkdtemp()
    zip_path = os.path.join(temp_dir, "documentos_organizados.zip")

    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for idx, file in enumerate(files):
                ext = os.path.splitext(file.filename)[1]
                num = start_number + idx
                new_name = f"{prefix}{num}{suffix}{ext}"

                temp_file_path = os.path.join(temp_dir, file.filename)
                content = await file.read()
                with open(temp_file_path, "wb") as f:
                    f.write(content)

                zipf.write(temp_file_path, arcname=new_name)
    except Exception as e:
        cleanup_all(temp_dir)
        raise HTTPException(status_code=500, detail=f"Error organizando documentos: {str(e)}")

    background_tasks.add_task(cleanup_all, temp_dir)

    return FileResponse(zip_path, media_type="application/zip", filename="documentos_organizados.zip")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Document Organizer - BentoPDF</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            body { background-color: #0b0f19; color: #f8fafc; }
            .bento-card {
                background-color: #111827;
                border: 1px solid #1f2937;
            }
        </style>
    </head>
    <body class="font-sans min-h-screen flex flex-col">

        <!-- Top Header -->
        <header class="border-b border-gray-800 bg-[#0b0f19]/80 backdrop-blur sticky top-0 z-50">
            <div class="container mx-auto px-6 h-16 flex justify-between items-center">
                <div class="flex items-center space-x-3">
                    <div class="bg-indigo-600 p-2 rounded-xl text-white shadow-lg shadow-indigo-500/30">
                        <i class="fa-solid fa-cubes text-lg"></i>
                    </div>
                    <span class="font-bold text-xl tracking-wide text-white">Bento<span class="text-indigo-400">PDF</span></span>
                </div>
                <nav class="flex items-center space-x-6 text-sm text-gray-300 font-medium">
                    <a href="http://localhost:8000" class="hover:text-indigo-400 transition flex items-center space-x-2">
                        <i class="fa-solid fa-arrow-left"></i>
                        <span>Dashboard Principal</span>
                    </a>
                    <span class="bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 px-3 py-1 rounded-full text-xs font-semibold">
                        Puerto 8014
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-folder-tree text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Document Organizer</h1>
                        <p class="text-xs text-gray-400">Organización y renombrado masivo de archivos con prefijos y numeración.</p>
                    </div>
                </div>

                <!-- Step-by-Step Header -->
                <div class="grid grid-cols-3 gap-2 bg-[#1f2937]/50 border border-gray-800 rounded-2xl p-3 text-xs font-medium text-gray-300 text-center">
                    <div class="flex items-center justify-center space-x-2 text-indigo-400">
                        <span class="w-5 h-5 rounded-full bg-indigo-500/20 flex items-center justify-center text-[10px] font-bold">1</span>
                        <span>Cargar</span>
                    </div>
                    <div class="flex items-center justify-center space-x-2 text-gray-400">
                        <span class="w-5 h-5 rounded-full bg-gray-800 flex items-center justify-center text-[10px] font-bold">2</span>
                        <span>Procesar</span>
                    </div>
                    <div class="flex items-center justify-center space-x-2 text-gray-400">
                        <span class="w-5 h-5 rounded-full bg-gray-800 flex items-center justify-center text-[10px] font-bold">3</span>
                        <span>Guardar (Save As)</span>
                    </div>
                </div>

                <form onsubmit="submitOrganizer(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tus archivos aquí, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Selecciona múltiples archivos para organizar</p>
                        <input type="file" id="files-input" multiple class="hidden" onchange="handleFiles(this.files)">
                    </div>

                    <div id="preview" class="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-40 overflow-y-auto"></div>

                    <div class="grid grid-cols-3 gap-3">
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-3">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Prefijo:</label>
                            <input type="text" id="prefix" value="doc_" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-3">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Sufijo:</label>
                            <input type="text" id="suffix" value="" placeholder="opcional" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-3">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Núm. Inicio:</label>
                            <input type="number" id="startNumber" value="1" min="0" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>
                    </div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-folder-tree"></i>
                        <span>Organizar y Descargar ZIP...</span>
                    </button>
                </form>

                <div id="notification" class="hidden p-4 rounded-xl text-xs font-medium"></div>
            </div>
        </main>

        <script>
            let selectedFiles = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('files-input');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('border-indigo-500', 'bg-gray-900'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('border-indigo-500', 'bg-gray-900'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('border-indigo-500', 'bg-gray-900');
                handleFiles(e.dataTransfer.files);
            });

            function handleFiles(files) {
                for(let f of files) selectedFiles.push(f);
                renderPreview();
            }

            function renderPreview() {
                const prev = document.getElementById('preview');
                prev.innerHTML = '';
                selectedFiles.forEach((file, idx) => {
                    prev.innerHTML += `
                        <div class="flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3 rounded-xl text-xs">
                            <div class="flex items-center space-x-2 truncate mr-2">
                                <i class="fa-solid fa-file text-indigo-400"></i>
                                <span class="truncate font-medium text-gray-200">${file.name}</span>
                            </div>
                            <button type="button" onclick="selectedFiles.splice(${idx},1); renderPreview();" class="text-gray-400 hover:text-red-400 p-1">
                                <i class="fa-solid fa-xmark"></i>
                            </button>
                        </div>`;
                });
            }

            async function submitOrganizer(e) {
                e.preventDefault();
                if(selectedFiles.length === 0) { alert('Selecciona al menos un archivo'); return; }

                let suggested = 'documentos_organizados.zip';
                let handle = null;

                if('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggested,
                            types: [{ description: 'Archivo ZIP', accept: { 'application/zip': ['.zip'] } }]
                        });
                    } catch(err) {
                        if(err.name === 'AbortError') return;
                    }
                } else {
                    const c = prompt('Nombre para el archivo ZIP:', suggested);
                    if(!c) return;
                    suggested = c.endsWith('.zip') ? c : c + '.zip';
                }

                const fd = new FormData();
                selectedFiles.forEach(f => fd.append('files', f));
                fd.append('prefix', document.getElementById('prefix').value);
                fd.append('suffix', document.getElementById('suffix').value);
                fd.append('start_number', document.getElementById('startNumber').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Organizando y empaquetando documentos...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/organize', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error organizando documentos');
                    const blob = await res.blob();

                    if(handle) {
                        const w = await handle.createWritable();
                        await w.write(blob);
                        await w.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡ZIP organizado y guardado con éxito!';
                    } else {
                        const u = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = u; a.download = suggested;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Organización completada y descargada!';
                    }
                } catch(err) {
                    notif.className = 'mt-4 p-4 rounded-xl text-xs bg-red-950/50 border border-red-500/30 text-red-300';
                    notif.textContent = err.message;
                }
            }
        </script>
    </body>
    </html>
    """

