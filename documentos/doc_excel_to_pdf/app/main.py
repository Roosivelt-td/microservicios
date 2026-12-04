import os
import tempfile
import subprocess
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Excel to PDF Microservice", version="1.0.0")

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
    return {"status": "active", "service": "excel-to-pdf-service"}

@app.post("/convert")
async def convert_excel_to_pdf(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    suffix = os.path.splitext(file.filename)[1].lower()
    if suffix not in [".xlsx", ".xls", ".csv", ".ods"]:
        raise HTTPException(status_code=400, detail="Formato de Excel no soportado")

    temp_dir = tempfile.mkdtemp()
    temp_input_path = os.path.join(temp_dir, file.filename)

    content = await file.read()
    with open(temp_input_path, "wb") as f:
        f.write(content)

    try:
        cmd = ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", temp_dir, temp_input_path]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if result.returncode != 0:
            raise Exception(result.stderr.decode("utf-8", errors="ignore"))

        base_name = os.path.splitext(file.filename)[0]
        pdf_name = base_name + ".pdf"
        temp_output_path = os.path.join(temp_dir, pdf_name)

        if not os.path.exists(temp_output_path):
            # Buscar cualquier pdf generado en temp_dir
            pdfs = [p for p in os.listdir(temp_dir) if p.endswith(".pdf")]
            if not pdfs:
                raise Exception("LibreOffice no generó el archivo PDF")
            temp_output_path = os.path.join(temp_dir, pdfs[0])
            pdf_name = pdfs[0]

    except Exception as e:
        for root, dirs, files in os.walk(temp_dir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(temp_dir)
        raise HTTPException(status_code=500, detail=f"Error en conversión Excel a PDF: {str(e)}")

    def cleanup_all():
        try:
            for root, dirs, files in os.walk(temp_dir, topdown=False):
                for name in files:
                    os.remove(os.path.join(root, name))
                for name in dirs:
                    os.rmdir(os.path.join(root, name))
            os.rmdir(temp_dir)
        except Exception as ex:
            print(f"Error limpiando directorio {temp_dir}: {ex}")

    background_tasks.add_task(cleanup_all)

    return FileResponse(temp_output_path, media_type="application/pdf", filename=pdf_name)

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Excel to PDF - BentoPDF</title>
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
                        Puerto 8009
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-file-excel text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Excel to PDF</h1>
                        <p class="text-xs text-gray-400">Convierte hojas de cálculo XLSX, XLS, CSV y ODS a formato PDF.</p>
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

                <form onsubmit="submitConvert(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tu archivo Excel, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Formatos soportados: .xlsx, .xls, .csv, .ods</p>
                        <input type="file" id="excel-file" accept=".xlsx,.xls,.csv,.ods" class="hidden" onchange="handleFile(this.files[0])">
                    </div>

                    <div id="preview"></div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-file-pdf"></i>
                        <span>Convertir a PDF y Guardar...</span>
                    </button>
                </form>

                <div id="notification" class="hidden p-4 rounded-xl text-xs font-medium"></div>
            </div>
        </main>

        <script>
            let selectedFile = null;
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('excel-file');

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
                    <div class="flex items-center justify-between bg-[#1f2937]/60 border border-gray-800 p-3.5 rounded-xl text-xs">
                        <div class="flex items-center space-x-2.5 truncate mr-2">
                            <i class="fa-solid fa-file-excel text-emerald-400 text-lg flex-shrink-0"></i>
                            <span class="truncate font-medium text-gray-200">${file.name}</span>
                        </div>
                        <button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML='';" class="text-gray-400 hover:text-red-400 p-1">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>`;
            }

            async function submitConvert(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo Excel'); return; }

                let suggested = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '.pdf';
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
                    const c = prompt('Nombre para el archivo PDF:', suggested);
                    if(!c) return;
                    suggested = c.endsWith('.pdf') ? c : c + '.pdf';
                }

                const fd = new FormData();
                fd.append('file', selectedFile);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Convirtiendo Excel a PDF con LibreOffice...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/convert', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al convertir Excel a PDF');
                    const blob = await res.blob();

                    if(handle) {
                        const w = await handle.createWritable();
                        await w.write(blob);
                        await w.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡PDF generado y guardado con éxito!';
                    } else {
                        const u = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = u; a.download = suggested;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Conversión completada y guardada!';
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

