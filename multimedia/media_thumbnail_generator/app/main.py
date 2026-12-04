import os
import tempfile
import subprocess
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Thumbnail Generator Microservice", version="1.0.0")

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
    return {"status": "active", "service": "thumbnail-generator-service"}

@app.post("/thumbnail")
async def generate_thumbnail(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    timestamp: str = Form("00:00:01")
):
    if not file.filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv")):
        raise HTTPException(status_code=400, detail="Formato de video no soportado.")

    temp_in = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
    temp_out = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
    temp_in.close()
    temp_out.close()

    try:
        content = await file.read()
        with open(temp_in.name, "wb") as f:
            f.write(content)

        cmd = [
            "ffmpeg",
            "-y",
            "-ss", timestamp,
            "-i", temp_in.name,
            "-vframes", "1",
            "-q:v", "2",
            temp_out.name
        ]

        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if process.returncode != 0 or not os.path.exists(temp_out.name) or os.path.getsize(temp_out.name) == 0:
            raise HTTPException(status_code=500, detail=f"Error en ffmpeg generando miniatura: {process.stderr}")

        background_tasks.add_task(cleanup_files, temp_in.name, temp_out.name)

        base_name = os.path.splitext(file.filename)[0]
        return FileResponse(temp_out.name, media_type="image/jpeg", filename=f"{base_name}_thumb.jpg")

    except Exception as e:
        cleanup_files(temp_in.name, temp_out.name)
        raise HTTPException(status_code=500, detail=f"Error generando miniatura: {str(e)}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Thumbnail Generator Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-950 font-sans text-gray-100 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-gray-900 rounded-2xl shadow-xl border border-gray-800 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-indigo-600 p-3 rounded-xl text-white">
                    <i class="fa-solid fa-image text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-white">Thumbnail Generator</h1>
                    <p class="text-xs text-gray-400">Puerto 8019 &bull; Extracción de miniaturas con FFmpeg</p>
                </div>
            </div>

            <form onsubmit="submitThumbnail(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-indigo-500/40 bg-indigo-950/20 hover:bg-indigo-950/40 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-indigo-400 mb-2"></i>
                    <p class="text-sm font-medium text-gray-200 mb-1">Arrastra tu video, o <span class="text-indigo-400 underline">busca</span></p>
                    <p class="text-xs text-gray-500">MP4, AVI, MOV, MKV, etc.</p>
                    <input type="file" id="video-file" accept="video/*" class="hidden" onchange="handleFile(this.files[0])">
                </div>

                <div id="preview"></div>

                <div>
                    <label class="block text-xs font-semibold text-gray-400 mb-1">Timestamp (HH:MM:SS o segundos):</label>
                    <input type="text" id="timestamp" value="00:00:01" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-2.5 text-xs text-white">
                </div>

                <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-camera"></i>
                    <span>Generar Miniatura y Guardar...</span>
                </button>
            </form>

            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>

        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('video-file');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-indigo-900/40'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-indigo-900/40'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-indigo-900/40');
                if(e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
            });

            function handleFile(file) {
                selectedFile = file;
                const prev = document.getElementById('preview');
                prev.innerHTML = `
                    <div class="flex items-center justify-between bg-gray-800 border border-gray-700 p-3 rounded-xl text-xs">
                        <span class="text-gray-300">${file.name} (${(file.size/1024/1024).toFixed(2)} MB)</span>
                        <button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML='';" class="text-gray-400 hover:text-red-400">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>`;
            }

            async function submitThumbnail(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un video'); return; }

                let suggestedName = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_thumb.jpg';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'JPEG Image', accept: { 'image/jpeg': ['.jpg'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('Nombre para la miniatura:', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.jpg') ? customName : customName + '.jpg';
                }

                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('timestamp', document.getElementById('timestamp').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-900/50 text-blue-200';
                notif.textContent = 'Generando miniatura...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/thumbnail', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al generar miniatura');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = '¡Miniatura generada y guardada con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                        notif.textContent = '¡Miniatura generada con éxito!';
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
