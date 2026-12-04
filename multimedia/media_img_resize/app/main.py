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
        <title>Image Resizer - BentoPDF</title>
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
                        Puerto 8016
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-expand text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Image Resizer</h1>
                        <p class="text-xs text-gray-400">Redimensionamiento masivo de imágenes por dimensiones exactas o porcentaje.</p>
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

                <form onsubmit="submitResize(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tus imágenes, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Múltiples formatos permitidos (Haz clic para ver detalles)</p>
                        <input type="file" id="img-files" accept="image/*" multiple class="hidden" onchange="handleFiles(this.files)">
                    </div>

                    <div id="preview" class="space-y-2 max-h-40 overflow-y-auto"></div>

                    <div class="grid grid-cols-3 gap-3">
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-3">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Ancho (px):</label>
                            <input type="number" id="width" placeholder="Ej. 800" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-3">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Alto (px):</label>
                            <input type="number" id="height" placeholder="Ej. 600" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-3">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Porcentaje (%):</label>
                            <input type="number" id="percentage" placeholder="Ej. 50" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>
                    </div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-compress"></i>
                        <span>Redimensionar y Guardar (ZIP)...</span>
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
                prev.innerHTML = selectedFiles.map(f => `
                    <div class="flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3 rounded-xl text-xs">
                        <div class="flex items-center space-x-2 truncate mr-2">
                            <i class="fa-solid fa-image text-indigo-400"></i>
                            <span class="truncate font-medium text-gray-200">${f.name}</span>
                        </div>
                        <span class="text-gray-400 flex-shrink-0">${(f.size/1024/1024).toFixed(2)} MB</span>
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
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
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
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Imágenes redimensionadas y guardadas con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Imágenes redimensionadas con éxito!';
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
