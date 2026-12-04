import os
import tempfile
import zipfile
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfReader, PdfWriter

app = FastAPI(title="PDF Splitter Microservice", version="1.0.0")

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

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>PDF Splitter - BentoPDF</title>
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
                        Puerto 8006
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-scissors text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">PDF Splitter</h1>
                        <p class="text-xs text-gray-400">Extrae páginas, rangos o divide un documento PDF en múltiples partes.</p>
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

                <form onsubmit="submitSplit(event)" class="space-y-5">
                    <div id="dropzone" class="border-2 border-dashed border-gray-700 bg-gray-900/40 hover:bg-gray-900 hover:border-indigo-500 rounded-2xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center group">
                        <div class="bg-indigo-600/10 p-4 rounded-2xl text-indigo-400 mb-3 group-hover:scale-110 transition">
                            <i class="fa-solid fa-cloud-arrow-up text-3xl"></i>
                        </div>
                        <p class="text-sm font-semibold text-white mb-1">Arrastra tu PDF aquí, o <span class="text-indigo-400 underline">busca en tu equipo</span></p>
                        <p class="text-xs text-gray-400">Archivo .pdf (Haz clic para ver detalles)</p>
                        <input type="file" id="pdf-file" accept=".pdf" class="hidden" onchange="handleFile(this.files[0])">
                    </div>

                    <div id="preview" onclick="openModal()" class="cursor-pointer"></div>

                    <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-4 space-y-3">
                        <label class="block text-xs font-semibold text-gray-300">Modo de División:</label>
                        <select id="splitMode" onchange="toggleMode()" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-3 text-xs text-white focus:outline-none focus:border-indigo-500">
                            <option value="every">Cada N páginas (ej. cada 1 página)</option>
                            <option value="range">Rango específico (ej. 1-3, 5-8)</option>
                        </select>

                        <div id="divEvery">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Páginas por cada archivo:</label>
                            <input type="number" id="pagesPerFile" value="1" min="1" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>

                        <div id="divRange" class="hidden">
                            <label class="block text-xs font-semibold text-gray-300 mb-1">Rangos (ej: 1-3, 4-6):</label>
                            <input type="text" id="pageRanges" placeholder="1-3, 4-6" class="w-full bg-[#1f2937] border border-gray-700 rounded-xl p-2.5 text-xs text-white focus:outline-none focus:border-indigo-500">
                        </div>
                    </div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-scissors"></i>
                        <span>Dividir PDF y Guardar...</span>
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
                if(e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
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

            function toggleMode() {
                const mode = document.getElementById('splitMode').value;
                if(mode === 'every') {
                    document.getElementById('divEvery').classList.remove('hidden');
                    document.getElementById('divRange').classList.add('hidden');
                } else {
                    document.getElementById('divEvery').classList.add('hidden');
                    document.getElementById('divRange').classList.remove('hidden');
                }
            }

            async function submitSplit(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }

                let suggestedName = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_dividido.zip';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'Archivo ZIP', accept: { 'application/zip': ['.zip'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('¿Qué nombre deseas darle al archivo resultado (.zip)?', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.zip') ? customName : customName + '.zip';
                }

                const mode = document.getElementById('splitMode').value;
                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('mode', mode);
                fd.append('pages_per_file', document.getElementById('pagesPerFile').value);
                fd.append('ranges', document.getElementById('pageRanges').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Dividiendo PDF...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/split', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al dividir PDF');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Archivos divididos guardados con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡División completada y descargada!';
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


            function toggleMode() {
                const mode = document.getElementById('splitMode').value;
                if(mode === 'every') {
                    document.getElementById('divEvery').classList.remove('hidden');
                    document.getElementById('divRange').classList.add('hidden');
                } else {
                    document.getElementById('divEvery').classList.add('hidden');
                    document.getElementById('divRange').classList.remove('hidden');
                }
            }

            async function submitSplit(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo PDF'); return; }

                let suggestedName = selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_dividido.zip';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'Archivo ZIP', accept: { 'application/zip': ['.zip'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('¿Qué nombre deseas darle al archivo resultado (.zip)?', suggestedName);
                    if (!customName) return;
                    suggestedName = customName.endsWith('.zip') ? customName : customName + '.zip';
                }

                const mode = document.getElementById('splitMode').value;
                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('mode', mode);
                fd.append('pages_per_file', document.getElementById('pagesPerFile').value);
                fd.append('ranges', document.getElementById('pageRanges').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-50 text-blue-700';
                notif.textContent = 'Dividiendo PDF...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/split', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al dividir PDF');
                    }
                    const blob = await res.blob();

                    if (handle) {
                        const writable = await handle.createWritable();
                        await writable.write(blob);
                        await writable.close();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡Archivos divididos guardados con éxito!';
                    } else {
                        const url = window.URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url; a.download = suggestedName;
                        a.click();
                        notif.className = 'mt-4 p-3 rounded-lg text-xs bg-green-50 text-green-700';
                        notif.textContent = '¡División completada y descargada!';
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
    return {"status": "active", "service": "pdf-splitter"}

@app.post("/split")
async def split_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    mode: str = Form("every"),
    pages_per_file: int = Form(1),
    ranges: str = Form("")
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="El archivo no es un PDF válido.")

    temp_dir = tempfile.mkdtemp()
    input_path = os.path.join(temp_dir, file.filename)
    zip_path = os.path.join(temp_dir, "pdf_dividido.zip")

    try:
        contents = await file.read()
        with open(input_path, "wb") as f:
            f.write(contents)

        reader = PdfReader(input_path)
        total_pages = len(reader.pages)
        split_files = []

        if mode == "every":
            if pages_per_file < 1:
                pages_per_file = 1

            for i in range(0, total_pages, pages_per_file):
                writer = PdfWriter()
                end_page = min(i + pages_per_file, total_pages)
                for p in range(i, end_page):
                    writer.add_page(reader.pages[p])

                out_filename = os.path.join(temp_dir, f"part_{i+1}_a_{end_page}.pdf")
                with open(out_filename, "wb") as f_out:
                    writer.write(f_out)
                split_files.append(out_filename)

        elif mode == "range":
            # Formato esperado: 1-3, 4-6 o similar
            range_groups = [r.strip() for r in ranges.split(",") if r.strip()]
            if not range_groups:
                raise HTTPException(status_code=400, detail="Debe especificar al menos un rango válido (ej. 1-3).")

            for idx, r_str in enumerate(range_groups):
                writer = PdfWriter()
                if "-" in r_str:
                    parts = r_str.split("-")
                    start = int(parts[0].strip()) - 1
                    end = int(parts[1].strip())
                else:
                    start = int(r_str.strip()) - 1
                    end = start + 1

                start = max(0, start)
                end = min(total_pages, end)

                for p in range(start, end):
                    writer.add_page(reader.pages[p])

                out_filename = os.path.join(temp_dir, f"rango_{idx+1}_pag_{start+1}_a_{end}.pdf")
                with open(out_filename, "wb") as f_out:
                    writer.write(f_out)
                split_files.append(out_filename)

        # Comprimir todos los PDFs divididos en un archivo ZIP
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in split_files:
                zipf.write(file_path, os.path.basename(file_path))

        background_tasks.add_task(cleanup_files, temp_dir)

        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename="pdf_dividido.zip"
        )

    except Exception as e:
        cleanup_files(temp_dir)
        raise HTTPException(status_code=500, detail=f"Error al dividir el PDF: {str(e)}")
