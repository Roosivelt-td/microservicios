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
        <title>Document Organizer Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-orange-100 p-3 rounded-xl text-orange-600">
                    <i class="fa-solid fa-folder-tree text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">Document Organizer</h1>
                    <p class="text-xs text-gray-500">Puerto 8014 &bull; Renombrado y Organización Masiva</p>
                </div>
            </div>

            <form onsubmit="submitOrganizer(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-orange-200 bg-orange-50/30 hover:bg-orange-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-orange-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tus archivos aquí, o <span class="text-orange-600 underline">busca</span></p>
                    <input type="file" id="files-input" multiple class="hidden" onchange="handleFiles(this.files)">
                </div>
                <div id="preview" class="grid grid-cols-2 gap-2 max-h-32 overflow-y-auto"></div>

                <div class="grid grid-cols-3 gap-2">
                    <div>
                        <label class="block text-xs font-semibold text-gray-700 mb-1">Prefijo:</label>
                        <input type="text" id="prefix" value="doc_" class="w-full border border-gray-300 rounded-xl p-2.5 text-xs">
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-gray-700 mb-1">Sufijo:</label>
                        <input type="text" id="suffix" value="" class="w-full border border-gray-300 rounded-xl p-2.5 text-xs">
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-gray-700 mb-1">Núm. Inicio:</label>
                        <input type="number" id="startNumber" value="1" min="0" class="w-full border border-gray-300 rounded-xl p-2.5 text-xs">
                    </div>
                </div>

                <button type="submit" class="w-full bg-orange-600 hover:bg-orange-700 text-white font-medium py-3 rounded-xl shadow transition">Organizar y Descargar ZIP...</button>
            </form>
            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>
        <script>
            let selectedFiles = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('files-input');
            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-orange-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-orange-100'));
            dropzone.addEventListener('drop', (e) => { e.preventDefault(); dropzone.classList.remove('bg-orange-100'); handleFiles(e.dataTransfer.files); });
            function handleFiles(files) {
                for(let f of files) selectedFiles.push(f);
                renderPreview();
            }
            function renderPreview() {
                const prev = document.getElementById('preview');
                prev.innerHTML = '';
                selectedFiles.forEach((file, idx) => {
                    prev.innerHTML += `<div class="bg-white border p-2 rounded-lg text-xs flex justify-between items-center"><span class="truncate">${file.name}</span><button type="button" onclick="selectedFiles.splice(${idx},1);renderPreview()"><i class="fa-solid fa-xmark text-red-500"></i></button></div>`;
                });
            }
            async function submitOrganizer(e) {
                e.preventDefault();
                if(selectedFiles.length === 0) { alert('Selecciona al menos un archivo'); return; }
                let suggested = 'documentos_organizados.zip';
                let handle = null;
                if('showSaveFilePicker' in window) {
                    try { handle = await window.showSaveFilePicker({ suggestedName: suggested, types: [{ description: 'ZIP', accept: { 'application/zip': ['.zip'] } }] }); }
                    catch(err) { if(err.name === 'AbortError') return; }
                } else {
                    const c = prompt('Nombre para el archivo ZIP:', suggested); if(!c) return; suggested = c;
                }
                const fd = new FormData();
                selectedFiles.forEach(f => fd.append('files', f));
                fd.append('prefix', document.getElementById('prefix').value);
                fd.append('suffix', document.getElementById('suffix').value);
                fd.append('start_number', document.getElementById('startNumber').value);
                try {
                    const res = await fetch('/organize', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error organizando documentos');
                    const blob = await res.blob();
                    if(handle) { const w = await handle.createWritable(); await w.write(blob); await w.close(); }
                    else { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = suggested; a.click(); }
                    alert('¡Organización completada con éxito!');
                } catch(err) { alert(err.message); }
            }
        </script>
    </body>
    </html>
    """
