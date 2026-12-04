import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pdf2docx import Converter

app = FastAPI(title="PDF to Word Microservice", version="1.0.0")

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
    return {"status": "active", "service": "pdf-to-word-service"}

@app.post("/convert")
async def convert_pdf_to_word(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="El archivo debe ser un PDF")

    temp_input = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    content = await file.read()
    temp_input.write(content)
    temp_input.close()

    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
    temp_output.close()

    try:
        cv = Converter(temp_input.name)
        cv.convert(temp_output.name, start=0, end=None)
        cv.close()
    except Exception as e:
        cleanup_file(temp_input.name)
        cleanup_file(temp_output.name)
        raise HTTPException(status_code=500, detail=f"Error al convertir PDF a Word: {str(e)}")

    background_tasks.add_task(cleanup_file, temp_input.name)
    background_tasks.add_task(cleanup_file, temp_output.name)

    base_name = os.path.splitext(file.filename)[0]
    return FileResponse(temp_output.name, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename=f"{base_name}.docx")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>PDF to Word Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-blue-100 p-3 rounded-xl text-blue-600">
                    <i class="fa-solid fa-file-word text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">PDF to Word Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8008 &bull; Conversión de PDF a Word</p>
                </div>
            </div>

            <form onsubmit="submitConvert(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-blue-200 bg-blue-50/30 hover:bg-blue-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-blue-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tu archivo PDF, o <span class="text-blue-600 underline">busca</span></p>
                    <input type="file" id="pdf-file" accept=".pdf" class="hidden" onchange="handleFile(this.files[0])">
                </div>
                <div id="preview"></div>
                <button type="submit" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 rounded-xl shadow transition">Convertir a Word y Guardar...</button>
            </form>
            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>
        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('pdf-file');
            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-blue-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-blue-100'));
            dropzone.addEventListener('drop', (e) => { e.preventDefault(); dropzone.classList.remove('bg-blue-100'); if(e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]); });
            function handleFile(file) {
                selectedFile = file;
                document.getElementById('preview').innerHTML = `<div class="bg-white border p-3 rounded-xl text-xs flex justify-between"><span>${file.name}</span><button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML=''"><i class="fa-solid fa-xmark"></i></button></div>`;
            }
            async function submitConvert(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }
                let suggested = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '.docx';
                let handle = null;
                if('showSaveFilePicker' in window) {
                    try { handle = await window.showSaveFilePicker({ suggestedName: suggested, types: [{ description: 'Documento Word', accept: { 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'] } }] }); }
                    catch(err) { if(err.name === 'AbortError') return; }
                } else {
                    const c = prompt('Nombre para el archivo Word:', suggested); if(!c) return; suggested = c;
                }
                const fd = new FormData(); fd.append('file', selectedFile);
                try {
                    const res = await fetch('/convert', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al convertir PDF a Word');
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
