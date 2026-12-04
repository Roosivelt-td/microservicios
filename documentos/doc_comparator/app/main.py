import os
import tempfile
import difflib
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfReader
from docx import Document

app = FastAPI(title="Document Comparator Microservice", version="1.0.0")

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

def extract_text_from_file(file_path: str, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    text = ""
    if ext == ".pdf":
        reader = PdfReader(file_path)
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text += t + "\n"
    elif ext in [".docx", ".doc"]:
        doc = Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    return text

@app.get("/health")
def health():
    return {"status": "active", "service": "doc-comparator-service"}

@app.post("/compare")
async def compare_documents(background_tasks: BackgroundTasks, file1: UploadFile = File(...), file2: UploadFile = File(...)):
    t1_path = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file1.filename)[1]).name
    t2_path = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file2.filename)[1]).name

    try:
        with open(t1_path, "wb") as f:
            f.write(await file1.read())
        with open(t2_path, "wb") as f:
            f.write(await file2.read())

        text1 = extract_text_from_file(t1_path, file1.filename)
        text2 = extract_text_from_file(t2_path, file2.filename)

        lines1 = text1.splitlines()
        lines2 = text2.splitlines()

        html_diff = difflib.HtmlDiff().make_file(
            lines1, lines2,
            fromdesc=file1.filename,
            todesc=file2.filename,
            charset="utf-8"
        )

        out_html = tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8")
        out_html.write(html_diff)
        out_html.close()

    except Exception as e:
        cleanup_file(t1_path)
        cleanup_file(t2_path)
        raise HTTPException(status_code=500, detail=f"Error comparando documentos: {str(e)}")

    background_tasks.add_task(cleanup_file, t1_path)
    background_tasks.add_task(cleanup_file, t2_path)
    background_tasks.add_task(cleanup_file, out_html.name)

    return FileResponse(out_html.name, media_type="text/html", filename="comparativa_documentos.html")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Document Comparator - BentoPDF</title>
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
                        Puerto 8011
                    </span>
                </nav>
            </div>
        </header>

        <!-- Main Content -->
        <main class="container mx-auto px-6 py-10 flex-grow flex items-center justify-center">
            <div class="max-w-2xl w-full bento-card rounded-3xl p-8 shadow-2xl space-y-6">

                <div class="flex items-center space-x-4">
                    <div class="bg-indigo-600/20 border border-indigo-500/30 p-3.5 rounded-2xl text-indigo-400">
                        <i class="fa-solid fa-code-compare text-2xl"></i>
                    </div>
                    <div>
                        <h1 class="text-xl font-bold text-white">Document Comparator</h1>
                        <p class="text-xs text-gray-400">Compara diferencias entre dos documentos con informe detallado.</p>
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

                <form onsubmit="submitCompare(event)" class="space-y-5">
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-4">
                            <label class="block text-xs font-semibold text-gray-300 mb-2"><i class="fa-solid fa-file-lines text-indigo-400 mr-1"></i> Documento Original (1):</label>
                            <input type="file" id="file1" accept=".pdf,.docx,.doc,.txt" onchange="previewFile(1)" class="w-full text-xs text-gray-400 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-indigo-600 file:text-white hover:file:bg-indigo-500 cursor-pointer">
                            <div id="prev1" class="mt-2 text-xs text-gray-400 truncate"></div>
                        </div>
                        <div class="bg-gray-900/40 border border-gray-800 rounded-2xl p-4">
                            <label class="block text-xs font-semibold text-gray-300 mb-2"><i class="fa-solid fa-file-pen text-indigo-400 mr-1"></i> Documento Modificado (2):</label>
                            <input type="file" id="file2" accept=".pdf,.docx,.doc,.txt" onchange="previewFile(2)" class="w-full text-xs text-gray-400 file:mr-3 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-indigo-600 file:text-white hover:file:bg-indigo-500 cursor-pointer">
                            <div id="prev2" class="mt-2 text-xs text-gray-400 truncate"></div>
                        </div>
                    </div>

                    <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-3.5 rounded-xl shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2">
                        <i class="fa-solid fa-code-compare"></i>
                        <span>Comparar y Guardar HTML...</span>
                    </button>
                </form>

                <div id="notification" class="hidden p-4 rounded-xl text-xs font-medium"></div>
            </div>
        </main>

        <script>
            function previewFile(num) {
                const f = document.getElementById('file' + num).files[0];
                const p = document.getElementById('prev' + num);
                if(f) {
                    p.innerHTML = `<span class="text-indigo-300 font-medium">${f.name}</span> (${(f.size/1024).toFixed(1)} KB)`;
                } else {
                    p.innerHTML = '';
                }
            }

            async function submitCompare(e) {
                e.preventDefault();
                const f1 = document.getElementById('file1').files[0];
                const f2 = document.getElementById('file2').files[0];
                if(!f1 || !f2) { alert('Selecciona ambos documentos para comparar'); return; }

                let suggested = 'comparativa_documentos.html';
                let handle = null;

                if('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggested,
                            types: [{ description: 'Informe HTML', accept: { 'text/html': ['.html'] } }]
                        });
                    } catch(err) {
                        if(err.name === 'AbortError') return;
                    }
                } else {
                    const c = prompt('Nombre para el informe HTML:', suggested);
                    if(!c) return;
                    suggested = c.endsWith('.html') ? c : c + '.html';
                }

                const fd = new FormData();
                fd.append('file1', f1);
                fd.append('file2', f2);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-4 rounded-xl text-xs bg-indigo-950/50 border border-indigo-500/30 text-indigo-300';
                notif.textContent = 'Comparando documentos...';
                notif.classList.remove('hidden');

                try {
                    const res = await fetch('/compare', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al comparar documentos');
                    const blob = await res.blob();

                    if(handle) {
                        const w = await handle.createWritable();
                        await w.write(blob);
                        await w.close();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Informe comparativo guardado con éxito!';
                    } else {
                        const u = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = u; a.download = suggested;
                        a.click();
                        notif.className = 'mt-4 p-4 rounded-xl text-xs bg-emerald-950/50 border border-emerald-500/30 text-emerald-300';
                        notif.textContent = '¡Comparativa generada y descargada!';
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

