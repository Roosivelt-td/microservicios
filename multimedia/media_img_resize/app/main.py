import os
import tempfile
import zipfile
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image

app = FastAPI(title="Interactive Image Editor & Resizer Microservice", version="1.19.0")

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
    return {"status": "active", "service": "img-resize-service"}

@app.post("/resize")
async def resize_images(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    width: int = Form(None),
    height: int = Form(None),
    percentage: int = Form(None),
    square: bool = Form(True),
    size: int = Form(None),
    crop_x: int = Form(0),
    crop_y: int = Form(0),
    crop_size: int = Form(0)
):
    if not files:
        raise HTTPException(status_code=400, detail="No se han proporcionado archivos.")

    temp_files = []
    is_single = len(files) == 1

    try:
        if is_single:
            file = files[0]
            ext = os.path.splitext(file.filename)[1].lower()
            if not ext:
                ext = ".jpg"

            t_in = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
            t_in.close()
            temp_files.append(t_in.name)

            content = await file.read()
            with open(t_in.name, "wb") as f:
                f.write(content)

            img = Image.open(t_in.name)
            orig_w, orig_h = img.size

            if square:
                if crop_size > 0:
                    left = max(0, min(crop_x, orig_w))
                    top = max(0, min(crop_y, orig_h))
                    sz = min(crop_size, orig_w - left, orig_h - top)
                    img = img.crop((left, top, left + sz, top + sz))
                    final_sz = size if size and size > 0 else sz
                else:
                    min_dim = min(orig_w, orig_h)
                    left = (orig_w - min_dim) / 2
                    top = (orig_h - min_dim) / 2
                    img = img.crop((left, top, left + min_dim, top + min_dim))
                    final_sz = size if size and size > 0 else min_dim

                img_resized = img.resize((final_sz, final_sz), Image.Resampling.LANCZOS)
            else:
                new_w, new_h = orig_w, orig_h
                if percentage:
                    new_w = int(orig_w * percentage / 100)
                    new_h = int(orig_h * percentage / 100)
                elif width and height:
                    new_w, new_h = width, height
                elif width:
                    new_h = int(orig_h * (width / orig_w))
                    new_w = width
                elif height:
                    new_w = int(orig_w * (height / orig_h))
                    new_h = height

                new_w = max(1, new_w)
                new_h = max(1, new_h)
                img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

            t_out = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
            t_out.close()
            temp_files.append(t_out.name)

            if ext in [".jpg", ".jpeg"] and img_resized.mode in ("RGBA", "LA", "P"):
                img_resized = img_resized.convert("RGB")

            img_resized.save(t_out.name)
            background_tasks.add_task(cleanup_files, *temp_files)

            base_name = os.path.splitext(file.filename)[0]
            suffix_tag = "_square" if square else "_resized"
            out_filename = f"{base_name}{suffix_tag}{ext}"

            mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
            media_type = mime_map.get(ext, "application/octet-stream")

            return FileResponse(t_out.name, media_type=media_type, filename=out_filename)

        else:
            temp_zip = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
            temp_zip.close()
            temp_files.append(temp_zip.name)

            with zipfile.ZipFile(temp_zip.name, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file in files:
                    ext = os.path.splitext(file.filename)[1].lower()
                    if not ext:
                        ext = ".jpg"
                    t_in = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                    t_in.close()
                    temp_files.append(t_in.name)

                    content = await file.read()
                    with open(t_in.name, "wb") as f:
                        f.write(content)

                    img = Image.open(t_in.name)
                    orig_w, orig_h = img.size

                    if square:
                        min_dim = min(orig_w, orig_h)
                        left = (orig_w - min_dim) / 2
                        top = (orig_h - min_dim) / 2
                        img = img.crop((left, top, left + min_dim, top + min_dim))
                        img_resized = img.resize((min_dim, min_dim), Image.Resampling.LANCZOS)
                    else:
                        new_w, new_h = orig_w, orig_h
                        if percentage:
                            new_w = int(orig_w * percentage / 100)
                            new_h = int(orig_h * percentage / 100)
                        elif width and height:
                            new_w, new_h = width, height
                        elif width:
                            new_h = int(orig_h * (width / orig_w))
                            new_w = width
                        elif height:
                            new_w = int(orig_w * (height / orig_h))
                            new_h = height

                        new_w = max(1, new_w)
                        new_h = max(1, new_h)
                        img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

                    t_out = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
                    t_out.close()
                    temp_files.append(t_out.name)

                    if ext in [".jpg", ".jpeg"] and img_resized.mode in ("RGBA", "LA", "P"):
                        img_resized = img_resized.convert("RGB")

                    img_resized.save(t_out.name)
                    base_name = os.path.splitext(file.filename)[0]
                    suffix_tag = "_square" if square else "_resized"
                    zipf.write(t_out.name, arcname=f"{base_name}{suffix_tag}{ext}")

            background_tasks.add_task(cleanup_files, *temp_files)
            return FileResponse(temp_zip.name, media_type="application/zip", filename="imagenes_procesadas.zip")

    except Exception as e:
        cleanup_files(*temp_files)
        raise HTTPException(status_code=500, detail=f"Error procesando imágenes: {str(e)}")

@app.get("/", response_class=HTMLResponse)
def serve_ui():
    html_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>UI not found</h1>"
