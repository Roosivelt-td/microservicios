import os
import tempfile
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import speech_recognition as sr
from pydub import AudioSegment

app = FastAPI(title="Audio Transcriber Microservice", version="1.0.0")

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
                os.remove(path)
        except Exception as e:
            print(f"Error limpiando {path}: {e}")

@app.get("/health")
def health():
    return {"status": "active", "service": "audio-transcriber-service"}

@app.post("/transcribe")
async def transcribe_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    language: str = Form("es-ES")
):
    if not file.filename.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac")):
        raise HTTPException(status_code=400, detail="Formato de audio no soportado.")

    temp_in = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
    temp_wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    temp_in.close()
    temp_wav.close()

    try:
        content = await file.read()
        with open(temp_in.name, "wb") as f:
            f.write(content)

        # Convertir a WAV usando pydub + ffmpeg
        audio_segment = AudioSegment.from_file(temp_in.name)
        audio_segment.export(temp_wav.name, format="wav")

        r = sr.Recognizer()
        with sr.AudioFile(temp_wav.name) as source:
            audio_data = r.record(source)

        text = r.recognize_google(audio_data, language=language)

        background_tasks.add_task(cleanup_files, temp_in.name, temp_wav.name)

        return {"transcription": text}

    except sr.UnknownValueError:
        cleanup_files(temp_in.name, temp_wav.name)
        raise HTTPException(status_code=422, detail="No se pudo entender el audio (ninguna voz detectada claramente).")
    except sr.RequestError as e:
        cleanup_files(temp_in.name, temp_wav.name)
        raise HTTPException(status_code=500, detail=f"Error en el servicio de reconocimiento de voz: {str(e)}")
    except Exception as e:
        cleanup_files(temp_in.name, temp_wav.name)
        raise HTTPException(status_code=500, detail=f"Error transcribiendo audio: {str(e)}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Audio Transcriber Microservice</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-gray-950 font-sans text-gray-100 min-h-screen flex flex-col items-center justify-center p-4">
        <div class="max-w-xl w-full bg-gray-900 rounded-2xl shadow-xl border border-gray-800 p-6">
            <div class="flex items-center space-x-3 mb-5">
                <div class="bg-indigo-600 p-3 rounded-xl text-white">
                    <i class="fa-solid fa-microphone-lines text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-xl font-bold text-white">Audio Transcriber</h1>
                    <p class="text-xs text-gray-400">Puerto 8020 &bull; Transcripción con SpeechRecognition y Pydub</p>
                </div>
            </div>

            <form onsubmit="submitTranscribe(event)" class="space-y-4">
                <div id="dropzone" class="border-2 border-dashed border-indigo-500/40 bg-indigo-950/20 hover:bg-indigo-950/40 rounded-xl p-6 text-center cursor-pointer transition flex flex-col items-center justify-center">
                    <i class="fa-solid fa-cloud-arrow-up text-3xl text-indigo-400 mb-2"></i>
                    <p class="text-sm font-medium text-gray-200 mb-1">Arrastra tu audio, o <span class="text-indigo-400 underline">busca</span></p>
                    <p class="text-xs text-gray-500">MP3, WAV, M4A, OGG</p>
                    <input type="file" id="audio-file" accept="audio/*" class="hidden" onchange="handleFile(this.files[0])">
                </div>

                <div id="preview"></div>

                <div>
                    <label class="block text-xs font-semibold text-gray-400 mb-1">Idioma:</label>
                    <select id="language" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-2.5 text-xs text-white">
                        <option value="es-ES">Español (España/Latinoamérica)</option>
                        <option value="en-US">English (US)</option>
                        <option value="fr-FR">Français</option>
                        <option value="de-DE">Deutsch</option>
                    </select>
                </div>

                <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-3 rounded-xl shadow transition flex items-center justify-center space-x-2">
                    <i class="fa-solid fa-file-lines"></i>
                    <span>Transcribir Audio...</span>
                </button>
            </form>

            <div id="resultSection" class="mt-4 hidden space-y-2">
                <label class="block text-xs font-semibold text-gray-400">Resultado de la Transcripción:</label>
                <textarea id="transcriptionText" rows="4" class="w-full bg-gray-800 border border-gray-700 rounded-xl p-3 text-xs text-white" readonly></textarea>
                <div class="flex space-x-2">
                    <button onclick="copyText()" class="flex-1 bg-gray-800 hover:bg-gray-700 text-white text-xs py-2 rounded-xl border border-gray-700">Copiar Texto</button>
                    <button onclick="downloadTxt()" class="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white text-xs py-2 rounded-xl">Guardar como .txt...</button>
                </div>
            </div>

            <div id="notification" class="mt-4 hidden p-3 rounded-lg text-xs"></div>
        </div>

        <script>
            let selectedFile = null;
            let lastTranscription = "";
            const dropzone = document.getElementById('dropzone');
            const fileInput = document.getElementById('audio-file');

            dropzone.addEventListener('click', () => fileInput.click());
            dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('bg-indigo-900/40'); });
            dropzone.addEventListener('dragleave', () => dropzone.classList.remove('bg-indigo-900/40'));
            dropzone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropzone.classList.remove('bg-indigo-900/40');
                if(e.dataTransfer.files.length > 0) handleFile(e.dataTransfer.files[0]);
            });

            function handleFile(file) {
                selectedFile = file;
                const prev = document.getElementById('preview');
                prev.innerHTML = `
                    <div class="flex items-center justify-between bg-gray-800 border border-gray-700 p-3 rounded-xl text-xs">
                        <span class="text-gray-300">${file.name} (${(file.size/1024/1024).toFixed(2)} MB)</span>
                        <button type="button" onclick="selectedFile=null;document.getElementById('preview').innerHTML='';" class="text-gray-400 hover:text-red-400">
                            <i class="fa-solid fa-xmark"></i>
                        </button>
                    </div>`;
            }

            async function submitTranscribe(e) {
                e.preventDefault();
                if(!selectedFile) { alert('Selecciona un archivo de audio'); return; }

                const fd = new FormData();
                fd.append('file', selectedFile);
                fd.append('language', document.getElementById('language').value);

                const notif = document.getElementById('notification');
                notif.className = 'mt-4 p-3 rounded-lg text-xs bg-blue-900/50 text-blue-200';
                notif.textContent = 'Transcribiendo audio... esto puede tardar unos segundos.';
                notif.classList.remove('hidden');
                document.getElementById('resultSection').classList.add('hidden');

                try {
                    const res = await fetch('/transcribe', { method: 'POST', body: fd });
                    if(!res.ok) {
                        const errData = await res.json().catch(() => ({}));
                        throw new Error(errData.detail || 'Error al transcribir audio');
                    }
                    const data = await res.json();
                    lastTranscription = data.transcription;
                    document.getElementById('transcriptionText').value = lastTranscription;
                    document.getElementById('resultSection').classList.remove('hidden');
                    notif.className = 'mt-4 p-3 rounded-lg text-xs bg-emerald-900/50 text-emerald-200';
                    notif.textContent = '¡Transcripción completada con éxito!';
                } catch(err) {
                    notif.className = 'mt-4 p-3 rounded-lg text-xs bg-red-900/50 text-red-200';
                    notif.textContent = err.message;
                }
            }

            function copyText() {
                navigator.clipboard.writeText(lastTranscription);
                alert('¡Texto copiado al portapapeles!');
            }

            async function downloadTxt() {
                let suggestedName = selectedFile ? selectedFile.name.substring(0, selectedFile.name.lastIndexOf('.')) + '_transcription.txt' : 'transcription.txt';
                let handle = null;

                if ('showSaveFilePicker' in window) {
                    try {
                        handle = await window.showSaveFilePicker({
                            suggestedName: suggestedName,
                            types: [{ description: 'Text File', accept: { 'text/plain': ['.txt'] } }]
                        });
                    } catch (err) {
                        if (err.name === 'AbortError') return;
                    }
                } else {
                    const customName = prompt('Nombre para el archivo de texto:', suggestedName);
                    if (!customName) return;
                    suggestedName = customName;
                }

                const blob = new Blob([lastTranscription], { type: 'text/plain;charset=utf-8' });
                if (handle) {
                    const writable = await handle.createWritable();
                    await writable.write(blob);
                    await writable.close();
                } else {
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url; a.download = suggestedName;
                    a.click();
                }
            }
        </script>
    </body>
    </html>
    """
