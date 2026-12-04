import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import pytesseract
from pdf2image import convert_from_path
from PIL import Image

app = FastAPI(title="OCR Microservice", version="1.0.0")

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

@app.get("/health")
def health():
    return {"status": "active", "service": "ocr-service"}

@app.post("/ocr")
async def extract_ocr(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename)[1].lower()
    temp_input = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    content = await file.read()
    temp_input.write(content)
    temp_input.close()

    extracted_text = ""
    try:
        if suffix == ".pdf":
            images = convert_from_path(temp_input.name)
            for i, img in enumerate(images):
                text = pytesseract.image_to_string(img, lang="spa+eng")
                extracted_text += f"--- Página {i+1} ---\n{text}\n\n"
        else:
            img = Image.open(temp_input.name)
            extracted_text = pytesseract.image_to_string(img, lang="spa+eng")
    except Exception as e:
        cleanup_file(temp_input.name)
        raise HTTPException(status_code=500, detail=f"Error en OCR: {str(e)}")

    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8")
    temp_output.write(extracted_text)
    temp_output.close()

    background_tasks.add_task(cleanup_file, temp_input.name)
    background_tasks.add_task(cleanup_file, temp_output.name)

    return FileResponse(temp_output.name, media_type="text/plain", filename="texto_extraido.txt")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>OCR Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-amber-100 p-3 rounded-xl text-amber-600">
                    <i class="fa-solid fa-eye text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">OCR Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8007 &bull; Extracción de Texto por OCR</p>
                </div>
            </div>

            <form onsubmit="submitOcr(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-amber-200 bg-amber-50/30 hover:bg-amber-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-amber-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra imagen o PDF escaneado, o <span class="text-amber-600 underline">busca</span></p>
                    <input type="file" id="ocr-file" accept=".pdf,image/*" class="hidden" onchange="handleFile(this.files[0])">
                </div>
                <div id="preview"></div>
                <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-medium py-3 rounded-xl shadow transition">Extraer Texto y Guardar .txt...</button>
            </form>
            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>
        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('ocr-file');
            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-amber-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-amber-100'));
            dropzone.addEventListener('drop', (e) => { e.preventDefault(); dropzone.classList.remove('bg-amber-100'); if(e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]); });
            function handleFile(file) {
                selectedFile = file;
                document.getElementById('preview').innerHTML = `<div class="bg-white border p-3 rounded-xl text-xs flex justify-between"><span>${file.name}</span><button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML=''"><i class="fa-solid fa-xmark"></i></button></div>`;
            }
            async function submitOcr(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo'); return; }
                let suggested = 'texto_ocr.txt';
                let handle = null;
                if('showSaveFilePicker' in window) {
                    try { handle = await window.showSaveFilePicker({ suggestedName: suggested, types: [{ description: 'Texto', accept: { 'text/plain': ['.txt'] } }] }); }
                    catch(err) { if(err.name === 'AbortError') return; }
                } else {
                    const c = prompt('Nombre para el archivo .txt:', suggested); if(!c) return; suggested = c;
                }
                const fd = new FormData(); fd.append('file', selectedFile);
                try {
                    const res = await fetch('/ocr', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error en OCR');
                    const blob = await res.blob();
                    if(handle) { const w = await handle.createWritable(); await w.write(blob); await w.close(); }
                    else { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = suggested; a.click(); }
                    alert('¡OCR completado con éxito!');
                } catch(err) { alert(err.message); }
            }
        </script>
    </body>
    </html>
    """
