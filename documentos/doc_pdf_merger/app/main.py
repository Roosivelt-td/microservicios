import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfMerger

app = FastAPI(title="PDF Merger Microservice", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def cleanup_file(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception as e:
        print(f"Error limpiando archivo {path}: {e}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    """Interfaz gráfica dedicada para este microservicio sin referencias al dashboard principal."""
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>PDF Merger Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-red-100 p-3 rounded-xl text-red-600">
                    <i class="fa-solid fa-file-pdf text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">PDF Merger Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8001 &bull; Listo para Iframe o Modal</p>
                </div>
            </div>

            <form onsubmit="submitPdf(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-red-200 bg-red-50/30 hover:bg-red-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-red-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tus PDFs aquí, o <span class="text-red-600 underline">busca en tu equipo</span></p>
                    <p class="text-xs text-gray-400">Selecciona múltiples archivos PDF (Haz clic en cualquiera para previsualizar)</p>
                    <input type="file" id="pdf-files" accept=".pdf" multiple class="hidden" onchange="handleFiles(this.files)">
                </div>

                <div id="preview" class="grid grid-cols-2 gap-3 max-h-44 overflow-y-auto"></div>

                <button type="submit" class="w-full bg-red-600 hover:bg-red-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-object-ungroup"></i>
                    <span>Unir PDFs y Guardar...</span>
                </button>
            </form>

            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>

        <!-- Modal de Previsualización -->
        <div id="fileModal" class="fixed inset-0 bg-black/50 z-50 hidden flex items-center justify-center p-4">
            <div class="bg-white rounded-2xl shadow-xl max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden">
                <div class="flex justify-between items-center px-6 py-4 border-b">
                    <h3 id="modalTitle" class="font-bold text-gray-800 text-base truncate">Vista Previa</h3>
                    <button onclick="closeModal()" class="text-gray-400 hover:text-gray-600 p-2"><i class="fa-solid fa-xmark text-lg"></i></button>
                </div>
                <div class="p-6 flex-grow overflow-auto flex items-center justify-center bg-gray-100">
                    <iframe id="modalIframe" class="w-full h-[60vh] rounded-lg border bg-white" src=""></iframe>
                </div>
            </div>
        </div>

        <script>
            let filesList = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('pdf-files');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-red-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-red-100'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-red-100');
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
                    const card = document.createElement('div');
                    card.className = 'flex items-center justify-between bg-white border p-2.5 rounded-xl shadow-xs text-xs cursor-pointer hover:border-red-400 transition';
                    card.innerHTML = `
                        <div class="flex items-center space-x-2 truncate mr-2" onclick="openModal(${idx})">
                            <i class="fa-solid fa-file-pdf text-red-500 text-lg flex-shrink-0"></i>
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
                document.getElementById('modalTitle').textContent = file.name;
                const url = URL.createObjectURL(file);
                document.getElementById('modalIframe').src = url;
                document.getElementById('fileModal').classList.remove('hidden');
            }

            function closeModal() {
                document.getElementById('fileModal').classList.add('hidden');
                document.getElementById('modalIframe').src = '';
            }

            async function submitPdf(e) {
                e.preventDefault();
                if(filesList.length === 0) { alert('Selecciona al menos un PDF'); return; }

                let handle = null;
                let suggested = 'documento_unido.pdf';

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
                    const customName = prompt('¿Qué nombre deseas darle al archivo PDF?', suggested);
                    if (!customName) return;
                    suggested = customName.endsWith('.pdf') ? customName : customName + '.pdf';
                }

                const fd = new FormData();
                filesList.forEach(f => fd.append('files', f));

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-50 text-blue-700';
                notif.textContent = 'Procesando unión de PDFs...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/merge', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al unir PDFs');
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
                        notif.textContent = '¡Unión completada y guardada!';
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
    return {"status": "active", "service": "pdf-merger"}

@app.post("/merge")
async def merge_pdfs(background_tasks: BackgroundTasks, files: list[UploadFile] = File(...)):
    if not files or len(files) < 1:
        raise HTTPException(status_code=400, detail="Se requiere al menos un archivo PDF.")

    merger = PdfMerger()
    temp_files = []

    try:
        for file in files:
            if not file.filename.lower().endswith(".pdf"):
                raise HTTPException(status_code=400, detail=f"El archivo '{file.filename}' no es un PDF válido.")

            suffix = os.path.splitext(file.filename)[1]
            temp_in = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            contents = await file.read()
            temp_in.write(contents)
            temp_in.close()
            temp_files.append(temp_in.name)

            merger.append(temp_in.name)

        temp_out = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        temp_out.close()
        temp_files.append(temp_out.name)

        merger.write(temp_out.name)
        merger.close()

        for path in temp_files:
            background_tasks.add_task(cleanup_file, path)

        return FileResponse(
            temp_out.name,
            media_type="application/pdf",
            filename="documento_unido.pdf"
        )

    except Exception as e:
        for path in temp_files:
            cleanup_file(path)
        raise HTTPException(status_code=500, detail=f"Error al unir los PDFs: {str(e)}")
