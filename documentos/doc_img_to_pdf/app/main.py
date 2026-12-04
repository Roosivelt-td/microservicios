import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image

app = FastAPI(title="Image to PDF Microservice", version="1.0.0")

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
        print(f"Error limpiando {path}: {e}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Image to PDF - BentoPDF</title>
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
                        Puerto 8005
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-file-image text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Image to PDF</h1>
                        <p class="text-xs text-gray-400">Agrupa múltiples imágenes (JPG, PNG, WEBP) en un único documento PDF.</p>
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

                <form onsubmit="submitImgs(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tus imágenes aquí, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Formatos: JPG, PNG, WEBP (Haz clic para previsualizar)</p>
                        <input type="file" id="img-files" accept="image/*" multiple class="hidden" onchange="handleFiles(this.files)">
                    </div>

                    <div id="preview" class="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-48 overflow-y-auto"></div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-file-pdf"></i>
                        <span>Convertir a PDF y Guardar...</span>
                    </button>
                </form>

                <div id="notification" class="hidden p-4 rounded-xl text-xs font-medium"></div>
            </div>
        </main>

        <!-- Modal de Previsualización -->
        <div id="fileModal" class="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">
            <div class="bg-[#111827] border border-gray-800 rounded-3xl shadow-2xl max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden">
                <div class="flex justify-between items-center px-6 py-4 border-b border-gray-800">
                    <h3 id="modalTitle" class="font-bold text-white text-base truncate">Vista Previa</h3>
                    <button onclick="closeModal()" class="text-gray-400 hover:text-white p-2"><i class="fa-solid fa-xmark text-lg"></i></button>
                </div>
                <div class="p-6 flex-grow overflow-auto flex items-center justify-center bg-gray-950">
                    <img id="modalImg" class="max-w-full max-h-[60vh] rounded-xl border border-gray-800 object-contain" src="" alt="Vista previa">
                </div>
            </div>
        </div>

        <script>
            let filesList = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('img-files');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('border-indigo-500', 'bg-gray-900'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('border-indigo-500', 'bg-gray-900'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('border-indigo-500', 'bg-gray-900');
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
                    card.className = 'flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3 rounded-xl text-xs cursor-pointer hover:border-indigo-500 transition';
                    card.innerHTML = `
                        <div class="flex items-center space-x-2.5 truncate mr-2" onclick="openModal(${idx})">
                            <i class="fa-solid fa-image text-indigo-400 text-lg flex-shrink-0"></i>
                            <span class="truncate font-medium text-gray-200" title="${file.name}">${file.name}</span>
                        </div>
                        <button type="button" onclick="event.stopPropagation(); filesList.splice(${idx},1); renderPreview();" class="text-gray-400 hover:text-red-400 p-1">
                            <i class="fa-solid fa-xmark"></i>
                        </button>`;
                    prev.appendChild(card);
                });
            }

            function openModal(idx) {
                const file = filesList[idx];
                document.getElementById('modalTitle').textContent = file.name;
                const url = URL.createObjectURL(file);
                document.getElementById('modalImg').src = url;
                document.getElementById('fileModal').classList.remove('hidden');
            }

            function closeModal() {
                document.getElementById('fileModal').classList.add('hidden');
                document.getElementById('modalImg').src = '';
            }

            async function submitImgs(e) {
                e.preventDefault();
                if(filesList.length === 0) { alert('Selecciona al menos una imagen'); return; }

                let suggestedName = 'imagenes_convertidas.pdf';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'Archivos PDF', accept: { 'application/pdf': ['.pdf'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('¿Qué nombre deseas darle al PDF resultante?', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.pdf') ? customName : customName + '.pdf';
                }

                const fd = new FormData();
                filesList.forEach(f => fd.append('files', f));

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Convirtiendo imágenes a PDF...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/convert', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al convertir imágenes');
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡PDF guardado con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡PDF convertido y guardado!';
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

                } else {
                    const customName = prompt('¿Qué nombre deseas darle al PDF resultante?', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.pdf') ? customName : customName + '.pdf';
                }

                const fd = new FormData();
                filesList.forEach(f => fd.append('files', f));

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-50 text-blue-700';
                notif.textContent = 'Convirtiendo imágenes a PDF...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/convert', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al convertir imágenes');
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡PDF guardado con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡PDF convertido y guardado!';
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
    return {"status": "active", "service": "img-to-pdf"}

@app.post("/convert")
async def convert_images(background_tasks: BackgroundTasks, files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Se requiere al menos una imagen.")

    temp_images = []
    temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    temp_pdf.close()

    try:
        images = []
        for file in files:
            temp_img = tempfile.NamedTemporaryFile(delete=False, suffix=".img")
            temp_img.close()
            contents = await file.read()
            with open(temp_img.name, "wb") as f:
                f.write(contents)
            temp_images.append(temp_img.name)

            img = Image.open(temp_img.name).convert("RGB")
            images.append(img)

        if images:
            images[0].save(temp_pdf.name, save_all=True, append_images=images[1:])

        for path in temp_images:
            background_tasks.add_task(cleanup_file, path)
        background_tasks.add_task(cleanup_file, temp_pdf.name)

        return FileResponse(
            temp_pdf.name,
            media_type="application/pdf",
            filename="imagenes.pdf"
        )
    except Exception as e:
        for path in temp_images:
            cleanup_file(path)
        cleanup_file(temp_pdf.name)
        raise HTTPException(status_code=500, detail=str(e))
