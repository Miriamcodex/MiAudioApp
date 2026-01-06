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
    <html>
    <head>
        <title>Spatializer IA Audio</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background-color: #f2f2f2;
                color: #333;
                text-align: center;
                margin: 0;
                padding: 0;
            }
            h2 { color: #1a73e8; margin-top: 30px; }
            form { margin: 20px; }
            input[type=file] {
                padding: 10px;
                margin: 10px;
                border-radius: 5px;
                border: 1px solid #ccc;
            }
            input[type=submit] {
                padding: 10px 20px;
                background-color: #1a73e8;
                color: white;
                border: none;
                border-radius: 5px;
                cursor: pointer;
            }
            input[type=submit]:hover {
                background-color: #1558b0;
            }
            audio {
                margin-top: 20px;
            }
            img {
                margin-top: 20px;
                border: 1px solid #ccc;
                border-radius: 10px;
            }
            a {
                display: inline-block;
                margin-top: 15px;
                padding: 10px 15px;
                background-color: #1a73e8;
                color: white;
                text-decoration: none;
                border-radius: 5px;
            }
            a:hover { background-color: #1558b0; }
        </style>
    </head>
    <body>
        <h2>Sube tus audios mono (2-5)</h2>
        <form action="/upload" enctype="multipart/form-data" method="post">
            <input type="file" name="files" multiple accept=".wav"/>
            <input type="submit" value="Procesar"/>
        </form>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/upload", response_class=HTMLResponse)
async def upload(files: list[UploadFile] = File(...)):
    if not (2 <= len(files) <= 5):
        return HTMLResponse(content="<h3 style='color:red;'>Debes subir entre 2 y 5 audios</h3>")

    file_paths = []
    for f in files:
        path = os.path.join(UPLOAD_DIR, f.filename)
        with open(path, "wb") as buffer:
            shutil.copyfileobj(f.file, buffer)
        file_paths.append(path)

    output_file, output_img = spatialize(file_paths)

    html_content = f"""
    <html>
    <head>
        <title>Audio Procesado</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                background-color: #f9f9f9;
                color: #333;
                text-align: center;
            }}
            h2 {{ color: #1a73e8; margin-top: 30px; }}
            audio {{ margin-top: 20px; }}
            img {{
                margin-top: 20px;
                max-width: 80%;
                border-radius: 10px;
                border: 1px solid #ccc;
            }}
            a {{
                display: inline-block;
                margin-top: 15px;
                padding: 10px 15px;
                background-color: #1a73e8;
                color: white;
                text-decoration: none;
                border-radius: 5px;
            }}
            a:hover {{ background-color: #1558b0; }}
        </style>
    </head>
    <body>
        <h2>Audio procesado</h2>
        <audio controls>
            <source src="/{output_file}" type="audio/wav">
        </audio>
        <p>Gráfica L/R:</p>
        <img src="/{output_img}" alt="Gráfica L/R"/>
        <p><a href="/{output_file}" download>Descargar audio</a></p>
        <p><a href="/">Volver</a></p>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/{file_path}")
def serve_file(file_path: str):
    return FileResponse(file_path)
