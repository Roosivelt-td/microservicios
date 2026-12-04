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
        <title>Document Comparator Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-50 font-sans text-gray-800 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-white rounded-2xl shadow-lg border border-gray-200 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-teal-100 p-3 rounded-xl text-teal-600">
                    <i class="fa-solid fa-code-compare text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-gray-800">Document Comparator</h1>
                    <p class="text-xs text-gray-500">Puerto 8011 &bull; Comparativa de Documentos</p>
                </div>
            </div>

            <form onsubmit="submitCompare(event)" class="space-y-4">
                <div>
                    <label class="block text-xs font-semibold text-gray-700 mb-1">Documento Original (1):</label>
                    <input type="file" id="file1" accept=".pdf,.docx,.doc,.txt" class="w-full border border-gray-300 rounded-xl p-2.5 text-xs bg-white">
                </div>
                <div>
                    <label class="block text-xs font-semibold text-gray-700 mb-1">Documento Modificado (2):</label>
                    <input type="file" id="file2" accept=".pdf,.docx,.doc,.txt" class="w-full border border-gray-300 rounded-xl p-2.5 text-xs bg-white">
                </div>
                <button type="submit" class="w-full bg-teal-600 hover:bg-teal-700 text-white font-medium py-3 rounded-xl shadow transition">Comparar y Guardar HTML...</button>
            </form>
            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>
        <script>
            async function submitCompare(e) {
                e.preventDefault();
                const f1 = document.getElementById('file1').files[0];
                const f2 = document.getElementById('file2').files[0];
                if(!f1 || !f2) { alert('Selecciona ambos documentos para comparar'); return; }

                let suggested = 'comparativa.html';
                let handle = null;
                if('showSaveFilePicker' in window) {
                    try { handle = await window.showSaveFilePicker({ suggestedName: suggested, types: [{ description: 'HTML', accept: { 'text/html': ['.html'] } }] }); }
                    catch(err) { if(err.name === 'AbortError') return; }
                } else {
                    const c = prompt('Nombre para el informe HTML:', suggested); if(!c) return; suggested = c;
                }

                const fd = new FormData();
                fd.append('file1', f1);
                fd.append('file2', f2);

                try {
                    const res = await fetch('/compare', { method: 'POST', body: fd });
                    if(!res.ok) throw new Error('Error al comparar documentos');
                    const blob = await res.blob();
                    if(handle) { const w = await handle.createWritable(); await w.write(blob); await w.close(); }
                    else { const u = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = u; a.download = suggested; a.click(); }
                    alert('¡Comparativa generada con éxito!');
                } catch(err) { alert(err.message); }
            }
        </script>
    </body>
    </html>
    """
