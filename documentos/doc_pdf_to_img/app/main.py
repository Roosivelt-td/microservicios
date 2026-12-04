import os
import tempfile
import zipfile
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pdf2image import convert_from_path

app = FastAPI(title="PDF to Images Microservice", version="1.0.0")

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
    return {"status": "active", "service": "pdf-to-img-service"}

@app.post("/convert")
async def convert_pdf_to_images(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="El archivo debe ser un PDF")

    temp_dir = tempfile.mkdtemp()
    temp_pdf_path = os.path.join(temp_dir, file.filename)

    content = await file.read()
    with open(temp_pdf_path, "wb") as f:
        f.write(content)

    zip_path = os.path.join(temp_dir, "paginas_imagenes.zip")

    try:
        images = convert_from_path(temp_pdf_path)
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for i, image in enumerate(images):
                img_name = f"pagina_{i+1}.jpg"
                img_path = os.path.join(temp_dir, img_name)
                image.save(img_path, "JPEG")
                zipf.write(img_path, arcname=img_name)
    except Exception as e:
        cleanup_all(temp_dir)
        raise HTTPException(status_code=500, detail=f"Error convirtiendo PDF a imágenes: {str(e)}")

    background_tasks.add_task(cleanup_all, temp_dir)

    base_name = os.path.splitext(file.filename)[0]
    return FileResponse(zip_path, media_type="application/zip", filename=f"{base_name}_imagenes.zip")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>PDF to Images Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-purple-100 p-3 rounded-xl text-purple-600">
                    <i class="fa-solid fa-file-image text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">PDF to Images Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8010 &bull; Páginas de PDF a Imágenes ZIP</p>
                </div>
            </div>

            <form onsubmit="submitConvert(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-purple-200 bg-purple-50/30 hover:bg-purple-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-purple-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tu archivo PDF, o <span class="text-purple-600 underline">busca</span></p>
                    <input type="file" id="pdf-file" accept=".pdf" class="hidden" onchange="handleFile(this.files[0])">
                </div>
                <div id="preview"></div>
                <button type="submit" class="w-full bg-purple-600 hover:bg-purple-700 text-white font-medium py-3 rounded-xl shadow transition">Convertir a Imágenes (ZIP)...</button>
            </form>
            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>
        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('pdf-file');
            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-purple-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-purple-100'));
            dropzone.addEventListener('drop', (e) => { e.preventDefault(); dropzone.classList.remove('bg-purple-100'); if(e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]); });
            function handleFile(file) {
                selectedFile = file;
                document.getElementById('preview').innerHTML = `<div class="bg-white border p-3 rounded-xl text-xs flex justify-between"><span>${file.name}</span><button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML=''"><i class="fa-solid fa-xmark"></i></button></div>`;
            }
            async function submitConvert(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }
                let suggested = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_imagenes.zip';
                let handle = null;
                if('showSaveFilePicker' in window) {
                    try { handle = await window.showSaveFilePicker({ suggestedName: suggested, types: [{ description: 'Archivo ZIP', accept: { 'application/zip': ['.zip'] } }] }); }
                    catch(err) { if(err.name === 'AbortError') return; }
                } else {
                    const c = prompt('Nombre para el archivo ZIP:', suggested); if(!c) return; suggested = c;
                }
                const fd = new FormData(); fd.append('file', selectedFile);
                try {
                    const res = await fetch('/convert', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al convertir PDF a imágenes');
                    const blob = await res.blob();
                    if(handle) { const w = await handle.createWritable(); await w.write(blob); await w.close(); }
                    else { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = suggested; a.click(); }
                    alert('¡Conversión completada con éxito!');
                } catch(err) { alert(err.message); }
            }
        </script>
    </body>
    </html>
    """
