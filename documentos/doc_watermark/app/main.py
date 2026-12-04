import os
import tempfile
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors

app = FastAPI(title="Watermark Microservice", version="1.0.0")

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

def create_watermark_pdf(text: str, width: float, height: float, output_path: str):
    c = canvas.Canvas(output_path, pagesize=(width, height))
    c.saveState()
    c.setFont("Helvetica-Bold", 50)
    c.setFillColor(colors.Color(0.5, 0.5, 0.5, alpha=0.3))
    c.translate(width / 2.0, height / 2.0)
    c.rotate(45)
    c.drawCentredString(0, 0, text)
    c.restoreState()
    c.save()

@app.get("/health")
def health():
    return {"status": "active", "service": "watermark-service"}

@app.post("/watermark")
async def add_watermark(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    watermark_text: str = Form("CONFIDENCIAL")
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="El archivo debe ser un PDF")

    temp_input = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    content = await file.read()
    temp_input.write(content)
    temp_input.close()

    temp_wm = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    temp_wm.close()

    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    temp_output.close()

    try:
        reader = PdfReader(temp_input.name)
        writer = PdfWriter()

        if len(reader.pages) > 0:
            first_page = reader.pages[0]
            mediabox = first_page.mediabox
            width = float(mediabox.width)
            height = float(mediabox.height)
        else:
            width, height = letter

        create_watermark_pdf(watermark_text, width, height, temp_wm.name)
        wm_reader = PdfReader(temp_wm.name)
        wm_page = wm_reader.pages[0]

        for page in reader.pages:
            page.merge_page(wm_page)
            writer.add_page(page)

        with open(temp_output.name, "wb") as f:
            writer.write(f)

    except Exception as e:
        cleanup_file(temp_input.name)
        cleanup_file(temp_wm.name)
        cleanup_file(temp_output.name)
        raise HTTPException(status_code=500, detail=f"Error aplicando marca de agua: {str(e)}")

    background_tasks.add_task(cleanup_file, temp_input.name)
    background_tasks.add_task(cleanup_file, temp_wm.name)
    background_tasks.add_task(cleanup_file, temp_output.name)

    base_name = os.path.splitext(file.filename)[0]
    return FileResponse(temp_output.name, media_type="application/pdf", filename=f"{base_name}_watermarked.pdf")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Watermark Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-rose-100 p-3 rounded-xl text-rose-600">
                    <i class="fa-solid fa-stamp text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">Watermark Microservice</h1>
                    <p class="text-xs text-gray-500">Puerto 8012 &bull; Marca de Agua en PDF</p>
                </div>
            </div>

            <form onsubmit="submitWatermark(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-rose-200 bg-rose-50/30 hover:bg-rose-50 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-rose-500 mb-2"></i>
                    <p class="text-sm font-medium text-gray-700 mb-1">Arrastra tu PDF, o <span class="text-rose-600 underline">busca</span></p>
                    <input type="file" id="pdf-file" accept=".pdf" class="hidden" onchange="handleFile(this.files[0])">
                </div>
                <div id="preview"></div>
                <div>
                    <label class="block text-xs font-semibold text-gray-700 mb-1">Texto de Marca de Agua:</label>
                    <input type="text" id="watermarkText" value="CONFIDENCIAL" class="w-full border border-gray-300 rounded-xl p-2.5 text-xs">
                </div>
                <button type="submit" class="w-full bg-rose-600 hover:bg-rose-700 text-white font-medium py-3 rounded-xl shadow transition">Aplicar Marca de Agua y Guardar...</button>
            </form>
            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>
        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('pdf-file');
            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-rose-100'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-rose-100'));
            dropzone.addEventListener('drop', (e) => { e.preventDefault(); dropzone.classList.remove('bg-rose-100'); if(e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]); });
            function handleFile(file) {
                selectedFile = file;
                document.getElementById('preview').innerHTML = `<div class="bg-white border p-3 rounded-xl text-xs flex justify-between"><span>${file.name}</span><button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML=''"><i class="fa-solid fa-xmark"></i></button></div>`;
            }
            async function submitWatermark(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }
                let suggested = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_watermarked.pdf';
                let handle = null;
                if('showSaveFilePicker' in window) {
                    try { handle = await window.showSaveFilePicker({ suggestedName: suggested, types: [{ description: 'PDF', accept: { 'application/pdf': ['.pdf'] } }] }); }
                    catch(err) { if(err.name === 'AbortError') return; }
                } else {
                    const c = prompt('Nombre para el PDF marcado:', suggested); if(!c) return; suggested = c;
                }
                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('watermark_text', document.getElementById('watermarkText').value);
                try {
                    const res = await fetch('/watermark', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al aplicar marca de agua');
                    const blob = await res.blob();
                    if(handle) { const w = await handle.createWritable(); await w.write(blob); await w.close(); }
                    else { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = suggested; a.click(); }
                    alert('¡Marca de agua aplicada con éxito!');
                } catch(err) { alert(err.message); }
            }
        </script>
    </body>
    </html>
    """
