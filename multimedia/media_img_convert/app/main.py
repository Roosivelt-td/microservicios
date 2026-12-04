import os
import tempfile
import zipfile
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image

app = FastAPI(title="Image Converter Microservice", version="1.0.0")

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

FORMAT_MAP = {
    "PNG": ("png", "image/png"),
    "JPG": ("jpg", "image/jpeg"),
    "JPEG": ("jpg", "image/jpeg"),
    "WEBP": ("webp", "image/webp"),
    "GIF": ("gif", "image/gif"),
    "TIFF": ("tiff", "image/tiff")
}

@app.get("/health")
def health():
    return {"status": "active", "service": "img-convert-service"}

@app.post("/convert")
async def convert_images(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    target_format: str = Form("PNG")
):
    if not files:
        raise HTTPException(status_code=400, detail="No se han proporcionado archivos.")

    target_format = target_format.upper()
    if target_format not in FORMAT_MAP:
        raise HTTPException(status_code=400, detail="Formato de destino no soportado.")

    ext, mime_type = FORMAT_MAP[target_format]
    temp_files = []

    try:
        if len(files) == 1:
            file = files[0]
            t_in = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
            t_in.close()
            temp_files.append(t_in.name)

            content = await file.read()
            with open(t_in.name, "wb") as f:
                f.write(content)

            img = Image.open(t_in.name)
            if target_format in ["JPG", "JPEG", "TIFF"] and img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGB")

            t_out = tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}")
            t_out.close()
            temp_files.append(t_out.name)

            img.save(t_out.name, format=target_format if target_format != "JPG" else "JPEG")
            background_tasks.add_task(cleanup_files, *temp_files)

            base_name = os.path.splitext(file.filename)[0]
            return FileResponse(t_out.name, media_type=mime_type, filename=f"{base_name}_converted.{ext}")

        else:
            temp_zip = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
            temp_zip.close()
            temp_files.append(temp_zip.name)

            with zipfile.ZipFile(temp_zip.name, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file in files:
                    t_in = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
                    t_in.close()
                    temp_files.append(t_in.name)

                    content = await file.read()
                    with open(t_in.name, "wb") as f:
                        f.write(content)

                    img = Image.open(t_in.name)
                    if target_format in ["JPG", "JPEG", "TIFF"] and img.mode in ("RGBA", "LA", "P"):
                        img = img.convert("RGB")

                    t_out = tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}")
                    t_out.close()
                    temp_files.append(t_out.name)

                    img.save(t_out.name, format=target_format if target_format != "JPG" else "JPEG")
                    base_name = os.path.splitext(file.filename)[0]
                    zipf.write(t_out.name, arcname=f"{base_name}_converted.{ext}")

            background_tasks.add_task(cleanup_files, *temp_files)
            return FileResponse(temp_zip.name, media_type="application/zip", filename="imagenes_convertidas.zip")

    except Exception as e:
        cleanup_files(*temp_files)
        raise HTTPException(status_code=500, detail=f"Error convirtiendo imágenes: {str(e)}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Image Converter Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-950 font-sans text-gray-100 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-gray-900 rounded-2xl shadow-xl border border-gray-800 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-indigo-600 p-3 rounded-xl text-white">
                    <i class="fa-solid fa-file-arrow-down text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-white">Image Converter</h1>
                    <p class="text-xs text-gray-400">Puerto 8017 &bull; Conversión entre PNG, JPG, WEBP, GIF, TIFF</p>
                </div>
            </div>

            <form onsubmit="submitConvert(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-indigo-500/40 bg-indigo-950/20 hover:bg-indigo-950/40 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-indigo-400 mb-2"></i>
                    <p class="text-sm font-medium text-gray-200 mb-1">Arrastra tus imágenes, o <span class="text-indigo-400 underline">busca</span></p>
                    <p class="text-xs text-gray-500">Múltiples archivos permitidos</p>
                    <input type="file" id="img-files" accept="image/*" multiple class="hidden" onchange="handleFiles(this.files)">
                </div>

                <div id="preview" class="space-y-2 max-h-40 overflow-y-auto"></div>

                <div>
                    <label class="block text-xs font-semibold text-gray-400 mb-1">Formato de Destino:</label>
                    <select id="targetFormat" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-2.5 text-xs text-white">
                        <option value="PNG">PNG</option>
                        <option value="JPG">JPG / JPEG</option>
                        <option value="WEBP">WEBP</option>
                        <option value="GIF">GIF</option>
                        <option value="TIFF">TIFF</option>
                    </select>
                </div>

                <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-exchange-alt"></i>
                    <span>Convertir y Guardar...</span>
                </button>
            </form>

            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>

        <script>
            let selectedFiles = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('img-files');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-indigo-900/40'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-indigo-900/40'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-indigo-900/40');
                if(e.dataTransfer.files.length > 0) handleFiles(e.dataTransfer.files);
            });

            function handleFiles(files) {
                selectedFiles = Array.from(files);
                const prev = document.getElementById('preview');
                prev.innerHTML = selectedFiles.map(f => `
                    <div class="flex items-center justify-between bg-gray-800 border border-gray-700 p-2.5 rounded-xl text-xs">
                        <span class="text-gray-300">${f.name}</span>
                        <span class="text-gray-500">${(f.size/1024/1024).toFixed(2)} MB</span>
                    </div>`).join('');
            }

            async function submitConvert(e) {
                e.preventDefault();
                if(selectedFiles.length === 0) { alert('Selecciona al menos una imagen'); return; }

                const format = document.getElementById('targetFormat').value;
                let suggestedName = selectedFiles.length === 1 ? selectedFiles[0].name.substring(0, selectedFiles[0].name.lastIndexOf('.')) + `_converted.${format.toLowerCase()}` : 'imagenes_convertidas.zip';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: selectedFiles.length === 1 ? format : 'ZIP Archive', accept: selectedFiles.length === 1 ? { [`image/${format.toLowerCase()}`]: [`.${format.toLowerCase()}`] } : { 'application/zip': ['.zip'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('Nombre para el archivo:', suggestedName);
                    if (!customName) return;
                    suggestedName = customName;
                }

                const fd = new FormData();
                selectedFiles.forEach(f => fd.append('files', f));
                fd.append('target_format', format);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-900/50 text-blue-200';
                notif.textContent = 'Convirtiendo imágenes...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/convert', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al convertir imágenes');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = '¡Imágenes convertidas y guardadas con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = '¡Imágenes convertidas con éxito!';
                    }
                } catch(err) {
                    notif.className = 'mt-4 p-3 rounded-lg text-xs bg-red-900/50 text-red-200';
                    notif.textContent = err.message;
                }
            }
        </script>
    </body>
    </html>
    """
