import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

app = FastAPI(title="Page Numberer Microservice", version="1.0.0")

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
    return {"status": "active", "service": "page-numberer-service"}

@app.post("/number")
async def add_page_numbers(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="El archivo debe ser un PDF")

    temp_input = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    content = await file.read()
    temp_input.write(content)
    temp_input.close()

    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    temp_output.close()

    try:
        reader = PdfReader(temp_input.name)
        total_pages = len(reader.pages)
        writer = PdfWriter()

        temp_dir = tempfile.mkdtemp()

        for i, page in enumerate(reader.pages):
            mediabox = page.mediabox
            width = float(mediabox.width)
            height = float(mediabox.height)

            num_pdf_path = os.path.join(temp_dir, f"num_{i}.pdf")
            c = canvas.Canvas(num_pdf_path, pagesize=(width, height))
            c.setFont("Helvetica", 9)
            text = f"Página {i+1} de {total_pages}"
            c.drawRightString(width - 40, 30, text)
            c.save()

            num_reader = PdfReader(num_pdf_path)
            num_page = num_reader.pages[0]
            page.merge_page(num_page)
            writer.add_page(page)

        with open(temp_output.name, "wb") as f:
            writer.write(f)

        # Cleanup temp_dir files
        for root, dirs, files in os.walk(temp_dir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(temp_dir)

    except Exception as e:
        cleanup_file(temp_input.name)
        cleanup_file(temp_output.name)
        raise HTTPException(status_code=500, detail=f"Error agregando números de página: {str(e)}")

    background_tasks.add_task(cleanup_file, temp_input.name)
    background_tasks.add_task(cleanup_file, temp_output.name)

    base_name = os.path.splitext(file.filename)[0]
    return FileResponse(temp_output.name, media_type="application/pdf", filename=f"{base_name}_numbered.pdf")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Page Numberer Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-violet-100 p-3 rounded-xl text-violet-600">
                    <i class="fa-solid fa-list-ol text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">Page Numberer</h1>
                    <p class="text-xs text-gray-500">Puerto 8013 &bull; Numeración Automática en PDF</p>
                </div>
            </div>

            <form onsubmit="submitNumberer(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-violet-200 bg-violet-50/30 hover:bg-violet-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-violet-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tu PDF, o <span class="text-violet-600 underline">busca</span></p>
                    <input type="file" id="pdf-file" accept=".pdf" class="hidden" onchange="handleFile(this.files[0])">
                </div>
                <div id="preview"></div>
                <button type="submit" class="w-full bg-violet-600 hover:bg-violet-700 text-white font-medium py-3 rounded-xl shadow transition">Numerar Páginas y Guardar...</button>
            </form>
            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>
        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('pdf-file');
            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-violet-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-violet-100'));
            dropzone.addEventListener('drop', (e) => { e.preventDefault(); dropzone.classList.remove('bg-violet-100'); if(e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]); });
            function handleFile(file) {
                selectedFile = file;
                document.getElementById('preview').innerHTML = `<div class="bg-white border p-3 rounded-xl text-xs flex justify-between"><span>${file.name}</span><button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML=''"><i class="fa-solid fa-xmark"></i></button></div>`;
            }
            async function submitNumberer(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }
                let suggested = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_numbered.pdf';
                let handle = null;
                if('showSaveFilePicker' in window) {
                    try { handle = await window.showSaveFilePicker({ suggestedName: suggested, types: [{ description: 'PDF', accept: { 'application/pdf': ['.pdf'] } }] }); }
                    catch(err) { if(err.name === 'AbortError') return; }
                } else {
                    const c = prompt('Nombre para el PDF numerado:', suggested); if(!c) return; suggested = c;
                }
                const fd = new FormData();
                fd.append('file', selectedFile);
                try {
                    const res = await fetch('/number', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al numerar páginas');
                    const blob = await res.blob();
                    if(handle) { const w = await handle.createWritable(); await w.write(blob); await w.close(); }
                    else { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = suggested; a.click(); }
                    alert('¡Numeración aplicada con éxito!');
                } catch(err) { alert(err.message); }
            }
        </script>
    </body>
    </html>
    """
