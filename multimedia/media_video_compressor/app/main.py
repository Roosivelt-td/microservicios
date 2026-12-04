import os
import tempfile
import subprocess
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Video Compressor Microservice", version="1.0.0")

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
    return {"status": "active", "service": "video-compressor-service"}

@app.post("/compress")
async def compress_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    crf: int = Form(28)
):
    if not file.filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv")):
        raise HTTPException(status_code=400, detail="Formato de video no soportado.")

    temp_in = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
    temp_out = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
    temp_in.close()
    temp_out.close()

    try:
        content = await file.read()
        with open(temp_in.name, "wb") as f:
            f.write(content)

        cmd = [
            "ffmpeg",
            "-y",
            "-i", temp_in.name,
            "-vcodec", "libx264",
            "-crf", str(crf),
            "-preset", "fast",
            "-acodec", "aac",
            temp_out.name
        ]

        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if process.returncode != 0 or not os.path.exists(temp_out.name) or os.path.getsize(temp_out.name) == 0:
            raise HTTPException(status_code=500, detail=f"Error en ffmpeg: {process.stderr}")

        background_tasks.add_task(cleanup_files, temp_in.name, temp_out.name)

        base_name = os.path.splitext(file.filename)[0]
        return FileResponse(temp_out.name, media_type="video/mp4", filename=f"{base_name}_compressed.mp4")

    except Exception as e:
        cleanup_files(temp_in.name, temp_out.name)
        raise HTTPException(status_code=500, detail=f"Error comprimiendo video: {str(e)}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Video Compressor - BentoPDF</title>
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
                        Puerto 8018
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-video text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Video Compressor</h1>
                        <p class="text-xs text-gray-400">Compresión avanzada de videos con FFmpeg y control de tasa de compresión CRF.</p>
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

                <form onsubmit="submitCompress(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tu video, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">MP4, AVI, MOV, MKV (Haz clic para ver detalles)</p>
                        <input type="file" id="video-file" accept="video/*" class="hidden" onchange="handleFile(this.files[0])">
                    </div>

                    <div id="preview"></div>

                    <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-4">
                        <label class="block text-xs font-semibold text-gray-300 mb-2">Nivel de Compresión (CRF 20-35, mayor = más comprimido):</label>
                        <input type="number" id="crf" value="28" min="18" max="40" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-3 text-xs text-white focus:outline-none focus:border-indigo-500">
                    </div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-compress"></i>
                        <span>Comprimir Video y Guardar...</span>
                    </button>
                </form>

                <div id="notification" class="hidden p-4 rounded-xl text-xs font-medium"></div>
            </div>
        </main>

        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('video-file');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('border-indigo-500', 'bg-gray-900'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('border-indigo-500', 'bg-gray-900'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('border-indigo-500', 'bg-gray-900');
                if(e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
            });

            function handleFile(file) {
                selectedFile = file;
                const prev = document.getElementById('preview');
                prev.innerHTML = `
                    <div class="flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3.5 rounded-xl text-xs">
                        <div class="flex items-center space-x-2.5 truncate mr-2">
                            <i class="fa-solid fa-file-video text-indigo-400 text-lg flex-shrink-0"></i>
                            <span class="truncate font-medium text-gray-200">${file.name} (${(file.size/1024/1024).toFixed(2)} MB)</span>
                        </div>
                        <button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML='';" class="text-gray-400 hover:text-red-400 p-1">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>`;
            }

            async function submitCompress(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un video'); return; }

                let suggestedName = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_compressed.mp4';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'MP4 Video', accept: { 'video/mp4': ['.mp4'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('Nombre para el video comprimido:', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.mp4') ? customName : customName + '.mp4';
                }

                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('crf', document.getElementById('crf').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Comprimiendo video con FFmpeg... esto puede tomar un momento.';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/compress', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al comprimir video');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = `¡Video comprimido y guardado con éxito! (${(blob.size/1024/1024).toFixed(2)} MB)`;
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = `¡Video comprimido con éxito! (${(blob.size/1024/1024).toFixed(2)} MB)`;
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


            async function submitCompress(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un video'); return; }

                let suggestedName = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_compressed.mp4';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'MP4 Video', accept: { 'video/mp4': ['.mp4'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('Nombre para el video comprimido:', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.mp4') ? customName : customName + '.mp4';
                }

                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('crf', document.getElementById('crf').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-900/50 text-blue-200';
                notif.textContent = 'Comprimiendo video con FFmpeg... esto puede tomar un momento.';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/compress', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al comprimir video');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = `¡Video comprimido y guardado con éxito! (${(blob.size/1024/1024).toFixed(2)} MB)`;
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = `¡Video comprimido con éxito! (${(blob.size/1024/1024).toFixed(2)} MB)`;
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
