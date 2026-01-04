from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse, HTMLResponse
import shutil, os
from spatializer import spatialize

app = FastAPI()
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.get("/", response_class=HTMLResponse)
def index():
    html_content = """
    <h2>Sube tus audios mono (2-5)</h2>
    <form action="/upload" enctype="multipart/form-data" method="post">
        <input type="file" name="files" multiple accept=".wav"/>
        <input type="submit" value="Procesar"/>
    </form>
    """
    return html_content


@app.post("/upload", response_class=HTMLResponse)
async def upload(files: list[UploadFile] = File(...)):
    if not (2 <= len(files) <= 5):
        return {"error": "Debes subir entre 2 y 5 audios"}

    file_paths = []
    for f in files:
        path = os.path.join(UPLOAD_DIR, f.filename)
        with open(path, "wb") as buffer:
            shutil.copyfileobj(f.file, buffer)
        file_paths.append(path)

    output_file, output_img = spatialize(file_paths)

    html_content = f"""
    <h2>Audio procesado</h2>
    <audio controls>
        <source src="/{output_file}" type="audio/wav">
    </audio>
    <p>Gráfica L/R:</p>
    <img src="/{output_img}" alt="Gráfica L/R" width="800"/>
    <p><a href="/{output_file}" download>Descargar audio</a></p>
    """
    return HTMLResponse(content=html_content)


@app.get("/{file_path}")
def serve_file(file_path: str):
    return FileResponse(file_path)
