import os
import tempfile
import subprocess
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Document Converter Microservice", version="1.0.0")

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
        <title>Doc Converter Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-blue-100 p-3 rounded-xl text-blue-600">
                    <i class="fa-solid fa-file-word text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">Doc Converter Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8002 &bull; Listo para Iframe o Modal</p>
                </div>
            </div>

            <form onsubmit="submitDoc(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-blue-200 bg-blue-50/30 hover:bg-blue-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-blue-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tu Word o PPT aquí, o <span class="text-blue-600 underline">busca en tu equipo</span></p>
                    <p class="text-xs text-gray-400">Archivos .doc, .docx, .ppt, .pptx (Haz clic para ver detalles)</p>
                    <input type="file" id="doc-file" accept=".doc,.docx,.ppt,.pptx" class="hidden" onchange="handleFile(this.files[0])">
                </div>

                <div id="preview"></div>

                <button type="submit" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-file-arrow-down"></i>
                    <span>Convertir a PDF y Guardar...</span>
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
                    <div class="bg-blue-50 p-3 rounded-lg text-xs text-blue-700 mt-4">
                        <i class="fa-solid fa-info-circle mr-1"></i> Este documento Office se convertirá automáticamente a PDF.
                    </div>
                </div>
            </div>
        </div>

        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('doc-file');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-blue-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-blue-100'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-blue-100');
                if(e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
            });

            function handleFile(file) {
                selectedFile = file;
                const prev = document.getElementById('preview');
                const isWord = file.name.endsWith('.doc') || file.name.endsWith('.docx');
                const icon = isWord ? 'fa-file-word text-blue-500' : 'fa-file-powerpoint text-orange-500';

                prev.innerHTML = `
                    <div class="flex items-center justify-between bg-white border p-3 rounded-xl shadow-xs text-xs cursor-pointer hover:border-blue-400 transition" onclick="openModal()">
                        <div class="flex items-center space-x-2 truncate mr-2">
                            <i class="fa-solid ${icon} text-xl flex-shrink-0"></i>
                            <span class="truncate font-medium text-gray-700">${file.name}</span>
                        </div>
                        <button type="button" onclick="event.stopPropagation(); selectedFile=null; document.getElementById('preview').innerHTML='';" class="text-gray-400 hover:text-red-600 p-1">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>`;
            }

            function openModal() {
                if(!selectedFile) return;
                document.getElementById('modalFileName').textContent = selectedFile.name;
                document.getElementById('modalFileType').textContent = selectedFile.type || 'Documento Office';
                document.getElementById('modalFileSize').textContent = (selectedFile.size / 1024).toFixed(2) + ' KB';
                document.getElementById('fileModal').classList.remove('hidden');
            }

            function closeModal() {
                document.getElementById('fileModal').classList.add('hidden');
            }

            async function submitDoc(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo'); return; }

                let suggestedName = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_convertido.pdf';
                let handle = null;

                // 1. Preguntar DÓNDE GUARDAR y QUÉ NOMBRE poner antes de procesar
                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'Archivos PDF', accept: { 'application/pdf': ['.pdf'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return; // Cancelado por el usuario
                    }
                } else {
                    const customName = prompt('¿Qué nombre deseas darle al PDF convertido?', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.pdf') ? customName : customName + '.pdf';
                }

                const fd = new FormData();
                fd.append('file', selectedFile);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-50 text-blue-700';
                notif.textContent = 'Convirtiendo documento a PDF...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/convert', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error en conversión');
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡Archivo convertido y guardado con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡Conversión completada y guardada!';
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
    return {"status": "active", "service": "doc-converter"}

@app.post("/convert")
async def convert_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    allowed_extensions = (".doc", ".docx", ".ppt", ".pptx")
    ext = os.path.splitext(file.filename)[1].lower()

    if ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"Formato no soportado '{ext}'.")

    temp_dir = tempfile.mkdtemp()
    input_path = os.path.join(temp_dir, file.filename)

    try:
        contents = await file.read()
        with open(input_path, "wb") as f:
            f.write(contents)

        process = subprocess.run(
            ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", temp_dir, input_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        if process.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Error en conversión: {process.stderr}")

        base_name = os.path.splitext(file.filename)[0]
        output_pdf_path = os.path.join(temp_dir, f"{base_name}.pdf")

        if not os.path.exists(output_pdf_path):
            raise HTTPException(status_code=500, detail="No se pudo generar el PDF.")

        background_tasks.add_task(cleanup_files, temp_dir)

        return FileResponse(
            output_pdf_path,
            media_type="application/pdf",
            filename=f"{base_name}_convertido.pdf"
        )

    except Exception as e:
        cleanup_files(temp_dir)
        raise HTTPException(status_code=500, detail=str(e))
