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
        <title>Image Converter - BentoPDF</title>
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
                    <a href="http://localhost:7000" class="hover:text-indigo-400 transition flex items-center space-x-2">
                        <i class="fa-solid fa-arrow-left"></i>
                        <span>Dashboard Principal</span>
                    </a>
                    <span class="bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 px-3 py-1 rounded-full text-xs font-semibold">
                        Puerto 7017
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-file-arrow-down text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Image Converter</h1>
                        <p class="text-xs text-gray-400">Conversión avanzada entre formatos de imagen (PNG, JPG, WEBP, GIF, TIFF).</p>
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

                <form onsubmit="submitConvert(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tus imágenes, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Múltiples archivos permitidos (Haz clic para ver detalles)</p>
                        <input type="file" id="img-files" accept="image/*" multiple class="hidden" onchange="handleFiles(this.files)">
                    </div>

                    <div id="preview" class="space-y-2 max-h-40 overflow-y-auto"></div>

                    <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-4">
                        <label class="block text-xs font-semibold text-gray-300 mb-2">Formato de Destino:</label>
                        <select id="targetFormat" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-3 text-xs text-white focus:outline-none focus:border-indigo-500">
                            <option value="PNG">PNG</option>
                            <option value="JPG">JPG / JPEG</option>
                            <option value="WEBP">WEBP</option>
                            <option value="GIF">GIF</option>
                            <option value="TIFF">TIFF</option>
                        </select>
                    </div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-exchange-alt"></i>
                        <span>Convertir y Guardar...</span>
                    </button>
                </form>

                <div id="notification" class="hidden p-4 rounded-xl text-xs font-medium"></div>
            </div>
        </main>

        <script>
            let selectedFiles = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('img-files');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('border-indigo-500', 'bg-gray-900'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('border-indigo-500', 'bg-gray-900'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('border-indigo-500', 'bg-gray-900');
                if(e.dataTransfer.files.length > 0) handleFiles(e.dataTransfer.files);
            });

            function handleFiles(files) {
                selectedFiles = Array.from(files);
                const prev = document.getElementById('preview');
                prev.innerHTML = selectedFiles.map((f, idx) => `
                    <div class="flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3 rounded-xl text-xs">
                        <div class="flex items-center space-x-2 truncate mr-2">
                            <i class="fa-solid fa-image text-indigo-400"></i>
                            <span class="truncate font-medium text-gray-200">${f.name}</span>
                        </div>
                        <span class="text-gray-400 flex-shrink-0">${(f.size/1024/1024).toFixed(2)} MB</span>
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
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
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
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Imágenes convertidas y guardadas con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Imágenes convertidas con éxito!';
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

