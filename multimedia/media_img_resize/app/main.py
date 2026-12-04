import os
import tempfile
import zipfile
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image

app = FastAPI(title="Image Resizer Microservice", version="1.0.0")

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

@app.get("/health")
def health():
    return {"status": "active", "service": "img-resize-service"}

@app.post("/resize")
async def resize_images(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    width: int = Form(None),
    height: int = Form(None),
    percentage: int = Form(None)
):
    if not files:
        raise HTTPException(status_code=400, detail="No se han proporcionado archivos.")

    temp_files = []
    temp_zip = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
    temp_zip.close()
    temp_files.append(temp_zip.name)

    try:
        with zipfile.ZipFile(temp_zip.name, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file in files:
                ext = os.path.splitext(file.filename)[1]
                t_in = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                t_in.close()
                temp_files.append(t_in.name)

                content = await file.read()
                with open(t_in.name, "wb") as f:
                    f.write(content)

                img = Image.open(t_in.name)
                orig_w, orig_h = img.size

                new_w, new_h = orig_w, orig_h
                if percentage:
                    new_w = int(orig_w * percentage / 100)
                    new_h = int(orig_h * percentage / 100)
                elif width and height:
                    new_w, new_h = width, height
                elif width:
                    new_h = int(orig_h * (width / orig_w))
                    new_w = width
                elif height:
                    new_w = int(orig_w * (height / orig_h))
                    new_h = height

                new_w = max(1, new_w)
                new_h = max(1, new_h)

                img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

                t_out = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                t_out.close()
                temp_files.append(t_out.name)

                # Mantener formato original o convertir a RGB si JPEG
                if ext.lower() in [".jpg", ".jpeg"] and img_resized.mode in ("RGBA", "LA", "P"):
                    img_resized = img_resized.convert("RGB")

                img_resized.save(t_out.name)
                base_name = os.path.splitext(file.filename)[0]
                zipf.write(t_out.name, arcname=f"{base_name}_resized{ext}")

        background_tasks.add_task(cleanup_files, *temp_files)
        return FileResponse(temp_zip.name, media_type="application/zip", filename="imagenes_redimensionadas.zip")

    except Exception as e:
        cleanup_files(*temp_files)
        raise HTTPException(status_code=500, detail=f"Error redimensionando imágenes: {str(e)}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Image Resizer Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-950 font-sans text-gray-100 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-gray-900 rounded-2xl shadow-xl border border-gray-800 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-indigo-600 p-3 rounded-xl text-white">
                    <i class="fa-solid fa-expand text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-white">Image Resizer</h1>
                    <p class="text-xs text-gray-400">Puerto 8016 &bull; Redimensionamiento masivo con Pillow</p>
                </div>
            </div>

            <form onsubmit="submitResize(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-indigo-500/40 bg-indigo-950/20 hover:bg-indigo-950/40 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-indigo-400 mb-2"></i>
                    <p class="text-sm font-medium text-gray-200 mb-1">Arrastra tus imágenes, o <span class="text-indigo-400 underline">busca</span></p>
                    <p class="text-xs text-gray-500">Múltiples formatos soportados</p>
                    <input type="file" id="img-files" accept="image/*" multiple class="hidden" onchange="handleFiles(this.files)">
                </div>

                <div id="preview" class="space-y-2 max-h-40 overflow-y-auto"></div>

                <div class="grid grid-cols-3 gap-3">
                    <div>
                        <label class="block text-xs font-semibold text-gray-400 mb-1">Ancho (px)</label>
                        <input type="number" id="width" placeholder="Ej. 800" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-2.5 text-xs text-white">
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-gray-400 mb-1">Alto (px)</label>
                        <input type="number" id="height" placeholder="Ej. 600" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-2.5 text-xs text-white">
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-gray-400 mb-1">Porcentaje (%)</label>
                        <input type="number" id="percentage" placeholder="Ej. 50" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-2.5 text-xs text-white">
                    </div>
                </div>

                <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-compress"></i>
                    <span>Redimensionar y Guardar (ZIP)...</span>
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

            async function submitResize(e) {
                e.preventDefault();
                if(selectedFiles.length === 0) { alert('Selecciona al menos una imagen'); return; }

                const width = document.getElementById('width').value;
                const height = document.getElementById('height').value;
                const percentage = document.getElementById('percentage').value;

                if(!width && !height && !percentage) {
                    alert('Especifica ancho, alto o porcentaje.');
                    return;
                }

                let suggestedName = 'imagenes_redimensionadas.zip';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'ZIP Archive', accept: { 'application/zip': ['.zip'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('Nombre para el archivo ZIP:', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.zip') ? customName : customName + '.zip';
                }

                const fd = new FormData();
                selectedFiles.forEach(f => fd.append('files', f));
                if(width) fd.append('width', width);
                if(height) fd.append('height', height);
                if(percentage) fd.append('percentage', percentage);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-900/50 text-blue-200';
                notif.textContent = 'Redimensionando imágenes...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/resize', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al redimensionar imágenes');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = '¡Imágenes redimensionadas y guardadas con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = '¡Imágenes redimensionadas con éxito!';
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
