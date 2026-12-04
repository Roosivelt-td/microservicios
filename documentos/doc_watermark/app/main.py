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
        <title>Watermark - BentoPDF</title>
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
                        Puerto 8012
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-stamp text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Watermark</h1>
                        <p class="text-xs text-gray-400">Añade marcas de agua personalizadas en diagonal sobre tus documentos PDF.</p>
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

                <form onsubmit="submitWatermark(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tu PDF, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Archivo .pdf (Haz clic para ver detalles)</p>
                        <input type="file" id="pdf-file" accept=".pdf" class="hidden" onchange="handleFile(this.files[0])">
                    </div>

                    <div id="preview" onclick="openModal()" class="cursor-pointer"></div>

                    <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-4">
                        <label class="block text-xs font-semibold text-gray-300 mb-2">Texto de Marca de Agua:</label>
                        <input type="text" id="watermarkText" value="CONFIDENCIAL" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-3 text-xs text-white focus:outline-none focus:border-indigo-500">
                    </div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-stamp"></i>
                        <span>Aplicar Marca de Agua y Guardar...</span>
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
                    <iframe id="modalIframe" class="w-full h-[60vh] rounded-xl border border-gray-800 bg-white" src=""></iframe>
                </div>
            </div>
        </div>

        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('pdf-file');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('border-indigo-500', 'bg-gray-900'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('border-indigo-500', 'bg-gray-900'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('border-indigo-500', 'bg-gray-900');
                if(e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
            });

            function handleFile(file) {
                selectedFile = file;
                const prev = document.getElementById('preview');
                prev.innerHTML = `
                    <div class="flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3.5 rounded-xl text-xs hover:border-indigo-500 transition">
                        <div class="flex items-center space-x-2.5 truncate mr-2">
                            <i class="fa-solid fa-file-pdf text-indigo-400 text-lg flex-shrink-0"></i>
                            <span class="truncate font-medium text-gray-200">${file.name}</span>
                        </div>
                        <button type="button" onclick="event.stopPropagation(); selectedFile=null; document.getElementById('preview').innerHTML='';" class="text-gray-400 hover:text-red-400 p-1">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>`;
            }

            function openModal() {
                if(!selectedFile) return;
                document.getElementById('modalTitle').textContent = selectedFile.name;
                const url = URL.createObjectURL(selectedFile);
                document.getElementById('modalIframe').src = url;
                document.getElementById('fileModal').classList.remove('hidden');
            }

            function closeModal() {
                document.getElementById('fileModal').classList.add('hidden');
                document.getElementById('modalIframe').src = '';
            }

            async function submitWatermark(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }

                let suggested = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_watermarked.pdf';
                let handle = null;

                if('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggested,
                            types: [{ description: 'Archivos PDF', accept: { 'application/pdf': ['.pdf'] } }]
                        });
                    } catch(err) {
                        if(err.name === 'AbortError') return;
                    }
                } else {
                    const c = prompt('Nombre para el PDF marcado:', suggested);
                    if(!c) return;
                    suggested = c.endsWith('.pdf') ? c : c + '.pdf';
                }

                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('watermark_text', document.getElementById('watermarkText').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Aplicando marca de agua...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/watermark', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al aplicar marca de agua');
                    const blob = await res.blob();

                    if(handle) {
                        const w = await handle.createWritable();
                        await w.write(blob);
                        await w.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡PDF con marca de agua guardado con éxito!';
                    } else {
                        const u = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = u; a.download = suggested;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Marca de agua aplicada y descargada!';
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

