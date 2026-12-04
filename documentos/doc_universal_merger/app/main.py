import os
import tempfile
import subprocess
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfMerger

app = FastAPI(title="Universal Merger Microservice", version="1.0.0")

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

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Universal Merger - BentoPDF</title>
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
                        Puerto 8003
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-layer-group text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Universal Merger</h1>
                        <p class="text-xs text-gray-400">Combina archivos mixtos (PDF, Word, PowerPoint) en un único documento PDF.</p>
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

                <form onsubmit="submitUniv(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tus archivos mixtos, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Formatos: PDF, Word, PowerPoint (Haz clic para ver detalles)</p>
                        <input type="file" id="univ-files" accept=".pdf,.doc,.docx,.ppt,.pptx" multiple class="hidden" onchange="handleFiles(this.files)">
                    </div>

                    <div id="preview" class="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-48 overflow-y-auto"></div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-circle-nodes"></i>
                        <span>Unir Todo y Guardar...</span>
                    </button>
                </form>

                <div id="notification" class="hidden p-4 rounded-xl text-xs font-medium"></div>
            </div>
        </main>

        <!-- Modal de Previsualización -->
        <div id="fileModal" class="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">
            <div class="bg-[#111827] border border-gray-800 rounded-3xl shadow-2xl max-w-lg w-full p-6 space-y-4">
                <div class="flex justify-between items-center border-b border-gray-800 pb-3">
                    <h3 id="modalTitle" class="font-bold text-white text-base">Detalles del Archivo</h3>
                    <button onclick="closeModal()" class="text-gray-400 hover:text-white"><i class="fa-solid fa-xmark text-lg"></i></button>
                </div>
                <div class="space-y-3 text-xs text-gray-300">
                    <p><strong>Nombre:</strong> <span id="modalFileName"></span></p>
                    <p><strong>Tipo:</strong> <span id="modalFileType"></span></p>
                    <p><strong>Tamaño:</strong> <span id="modalFileSize"></span></p>
                    <div class="bg-indigo-950/50 border border-indigo-500/30 p-3 rounded-xl text-indigo-300 mt-4">
                        <i class="fa-solid fa-info-circle mr-1"></i> Este archivo se procesará y unificará en el PDF final.
                    </div>
                </div>
            </div>
        </div>

        <script>
            let filesList = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('univ-files');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('border-indigo-500', 'bg-gray-900'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('border-indigo-500', 'bg-gray-900'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('border-indigo-500', 'bg-gray-900');
                handleFiles(e.dataTransfer.files);
            });

            function handleFiles(files) {
                for(let f of files) filesList.push(f);
                renderPreview();
            }

            function renderPreview() {
                const prev = document.getElementById('preview');
                prev.innerHTML = '';
                filesList.forEach((file, idx) => {
                    let icon = 'fa-file-pdf text-indigo-400';
                    if(file.name.endsWith('.doc') || file.name.endsWith('.docx')) icon = 'fa-file-word text-indigo-400';
                    if(file.name.endsWith('.ppt') || file.name.endsWith('.pptx')) icon = 'fa-file-powerpoint text-indigo-400';

                    const card = document.createElement('div');
                    card.className = 'flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3 rounded-xl text-xs cursor-pointer hover:border-indigo-500 transition';
                    card.innerHTML = `
                        <div class="flex items-center space-x-2.5 truncate mr-2" onclick="openModal(${idx})">
                            <i class="fa-solid ${icon} text-lg flex-shrink-0"></i>
                            <span class="truncate font-medium text-gray-200" title="${file.name}">${file.name}</span>
                        </div>
                        <button type="button" onclick="event.stopPropagation(); filesList.splice(${idx},1); renderPreview();" class="text-gray-400 hover:text-red-400 p-1">
                            <i class="fa-solid fa-xmark"></i>
                        </button>`;
                    prev.appendChild(card);
                });
            }

            function openModal(idx) {
                const file = filesList[idx];
                document.getElementById('modalFileName').textContent = file.name;
                document.getElementById('modalFileType').textContent = file.type || 'Documento';
                document.getElementById('modalFileSize').textContent = (file.size / 1024).toFixed(2) + ' KB';
                document.getElementById('fileModal').classList.remove('hidden');
            }

            function closeModal() {
                document.getElementById('fileModal').classList.add('hidden');
            }

            async function submitUniv(e) {
                e.preventDefault();
                if(filesList.length === 0) { alert('Selecciona al menos un archivo'); return; }

                let handle = null;
                let suggested = 'documento_universal_unido.pdf';

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggested,
                            types: [{ description: 'Archivos PDF', accept: { 'application/pdf': ['.pdf'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('¿Qué nombre deseas darle al PDF unificado?', suggested);
                    if (!customName) return;
                    suggested = customName.endsWith('.pdf') ? customName : customName + '.pdf';
                }

                const fd = new FormData();
                filesList.forEach(f => fd.append('files', f));

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Procesando unión universal...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/merge-universal', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error en unión universal');
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Archivo guardado con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggested;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Unión universal completada y guardada!';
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

                document.getElementById('modalFileType').textContent = file.type || 'Documento';
                document.getElementById('modalFileSize').textContent = (file.size / 1024).toFixed(2) + ' KB';
                document.getElementById('fileModal').classList.remove('hidden');
            }

            function closeModal() {
                document.getElementById('fileModal').classList.add('hidden');
            }

            async function submitUniv(e) {
                e.preventDefault();
                if(filesList.length === 0) { alert('Selecciona al menos un archivo'); return; }

                let handle = null;
                let suggested = 'documento_universal_unido.pdf';

                // 1. Preguntar DÓNDE GUARDAR y QUÉ NOMBRE poner antes de procesar
                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggested,
                            types: [{ description: 'Archivos PDF', accept: { 'application/pdf': ['.pdf'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return; // Cancelado por el usuario
                    }
                } else {
                    const customName = prompt('¿Qué nombre deseas darle al PDF unificado?', suggested);
                    if (!customName) return;
                    suggested = customName.endsWith('.pdf') ? customName : customName + '.pdf';
                }

                const fd = new FormData();
                filesList.forEach(f => fd.append('files', f));

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-50 text-blue-700';
                notif.textContent = 'Procesando unión universal...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/merge-universal', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error en unión universal');
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡Archivo guardado con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggested;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡Unión universal completada y guardada!';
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

@app.get("health")
def health_check():
    return {"status": "active", "service": "universal-merger"}

@app.post("/merge-universal")
async def merge_universal(background_tasks: BackgroundTasks, files: list[UploadFile] = File(...)):
    if not files or len(files) < 1:
        raise HTTPException(status_code=400, detail="Se requiere al menos un archivo.")

    temp_dir = tempfile.mkdtemp()
    merger = PdfMerger()

    supported_pdf = (".pdf",)
    supported_office = (".doc", ".docx", ".ppt", ".pptx")

    try:
        for idx, file in enumerate(files):
            ext = os.path.splitext(file.filename)[1].lower()
            file_path = os.path.join(temp_dir, f"file_{idx}{ext}")

            contents = await file.read()
            with open(file_path, "wb") as f:
                f.write(contents)

            pdf_to_merge = None

            if ext in supported_pdf:
                pdf_to_merge = file_path
            elif ext in supported_office:
                process = subprocess.run(
                    ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", temp_dir, file_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                if process.returncode != 0:
                    raise HTTPException(status_code=500, detail=f"Error convirtiendo '{file.filename}'")

                base_name = os.path.splitext(os.path.basename(file_path))[0]
                converted_pdf = os.path.join(temp_dir, f"{base_name}.pdf")
                if os.path.exists(converted_pdf):
                    pdf_to_merge = converted_pdf
                else:
                    raise HTTPException(status_code=500, detail=f"No se pudo generar PDF para '{file.filename}'.")
            else:
                raise HTTPException(status_code=400, detail=f"Formato no soportado: {ext}")

            merger.append(pdf_to_merge)

        output_pdf = os.path.join(temp_dir, "resultado_universal.pdf")
        merger.write(output_pdf)
        merger.close()

        background_tasks.add_task(cleanup_files, temp_dir)

        return FileResponse(
            output_pdf,
            media_type="application/pdf",
            filename="documento_universal_unido.pdf"
        )

    except Exception as e:
        cleanup_files(temp_dir)
        raise HTTPException(status_code=500, detail=str(e))
