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
        <title>Image to PDF Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-amber-100 p-3 rounded-xl text-amber-600">
                    <i class="fa-solid fa-file-image text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">Image to PDF Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8005 &bull; Agrupa imágenes en un PDF</p>
                </div>
            </div>

            <form onsubmit="submitImgs(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-amber-200 bg-amber-50/30 hover:bg-amber-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-amber-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tus imágenes aquí, o <span class="text-amber-600 underline">busca en tu equipo</span></p>
                    <p class="text-xs text-gray-400">JPG, PNG, WEBP</p>
                    <input type="file" id="img-files" accept="image/*" multiple class="hidden" onchange="handleFiles(this.files)">
                </div>

                <div id="preview" class="grid grid-cols-2 gap-3 max-h-44 overflow-y-auto"></div>

                <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-file-pdf"></i>
                    <span>Convertir a PDF y Guardar...</span>
                </button>
            </form>

            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>

        <script>
            let filesList = [];
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('img-files');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-amber-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-amber-100'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-amber-100');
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
                    card.className = 'flex items-center justify-between bg-white border p-2.5 rounded-xl shadow-xs text-xs';
                    card.innerHTML = `
                        <div class="flex items-center space-x-2 truncate mr-2">
                            <i class="fa-solid fa-image text-amber-500 text-base"></i>
                            <span class="truncate font-medium text-gray-700">${file.name}</span>
                        </div>
                        <button type="button" onclick="filesList.splice(${idx},1); renderPreview();" class="text-gray-400 hover:text-red-600">
                            <i class="fa-solid fa-xmark"></i>
                        </button>`;
                    prev.appendChild(card);
                });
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
