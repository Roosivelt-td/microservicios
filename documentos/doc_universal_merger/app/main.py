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
    """Interfaz gráfica dedicada para este microservicio sin referencias al dashboard principal."""
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Universal Merger Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-purple-100 p-3 rounded-xl text-purple-600">
                    <i class="fa-solid fa-layer-group text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">Universal Merger Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8003 &bull; Listo para Iframe o Modal</p>
                </div>
            </div>

            <form onsubmit="submitUniv(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-purple-200 bg-purple-50/30 hover:bg-purple-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-purple-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tus archivos mixtos aquí, o <span class="text-purple-600 underline">busca en tu equipo</span></p>
                    <p class="text-xs text-gray-400">PDF, Word, PowerPoint (Haz clic en cualquiera para ver detalles)</p>
                    <input type="file" id="univ-files" accept=".pdf,.doc,.docx,.ppt,.pptx" multiple class="hidden" onchange="handleFiles(this.files)">
                </div>

                <div id="preview" class="grid grid-cols-2 gap-3 max-h-44 overflow-y-auto"></div>

                <button type="submit" class="w-full bg-purple-600 hover:bg-purple-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-circle-nodes"></i>
                    <span>Unir Todo y Guardar...</span>
                </button>
            </form>

            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>

        <!-- Modal de Previsualización -->
        <div id="fileModal" class="fixed inset-0 bg-black/50 z-50 hidden flex items-center justify-center p-4">
            <div class="bg-white rounded-2xl shadow-xl max-w-lg w-full p-6">
                <div class="flex justify-between items-center mb-4 border-b pb-2">
                    <h3 id="modalTitle" class="font-bold text-gray-800 text-base">Detalles del Archivo</h3>
                    <button onclick="closeModal()" class="text-gray-400 hover:text-gray-600"><i class="fa-solid fa-xmark text-lg"></i></button>
                </div>
                <div class="space-y-3 text-sm text-gray-600">
                    <p><strong>Nombre:</strong> <span id="modalFileName"></span></p>
                    <p><strong>Tipo:</strong> <span id="modalFileType"></span></p>
                    <p><strong>Tamaño:</strong> <span id="modalFileSize"></span></p>
                    <div class="bg-purple-50 p-3 rounded-lg text-xs text-purple-700 mt-4">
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
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-purple-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-purple-100'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-purple-100');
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
                    let icon = 'fa-file-pdf text-red-500';
                    if(file.name.endsWith('.doc') || file.name.endsWith('.docx')) icon = 'fa-file-word text-blue-500';
                    if(file.name.endsWith('.ppt') || file.name.endsWith('.pptx')) icon = 'fa-file-powerpoint text-orange-500';

                    const card = document.createElement('div');
                    card.className = 'flex items-center justify-between bg-white border p-2.5 rounded-xl shadow-xs text-xs cursor-pointer hover:border-purple-400 transition';
                    card.innerHTML = `
                        <div class="flex items-center space-x-2 truncate mr-2" onclick="openModal(${idx})">
                            <i class="fa-solid ${icon} text-lg flex-shrink-0"></i>
                            <span class="truncate font-medium text-gray-700" title="${file.name}">${file.name}</span>
                        </div>
                        <button type="button" onclick="event.stopPropagation(); filesList.splice(${idx},1); renderPreview();" class="text-gray-400 hover:text-red-600 p-1">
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
