from flask import Flask, request, send_file
from werkzeug.utils import secure_filename
from pathlib import Path
import os, subprocess, tempfile, zipfile, io

SOFFICE = os.getenv("SOFFICE", "soffice")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024  # total maks 30 MB

@app.before_request
def cek_password():
    auth = request.authorization
    if not auth or auth.password != os.environ["APP_PASSWORD"]:
        return "Login dulu", 401, {"WWW-Authenticate": "Basic"}

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return ('<form method="post" enctype="multipart/form-data">'
                '<input type="file" name="files" accept=".doc,.docx" multiple required> '
                '<button>Convert ke PDF</button></form>')

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        sumber = []
        for i, f in enumerate(request.files.getlist("files"), 1):
            ext = Path(f.filename).suffix.lower()
            if ext not in (".doc", ".docx"):
                continue
            path = tmp / f"{i}_{secure_filename(Path(f.filename).stem)}{ext}"
            f.save(path)
            sumber.append(path)

        if not sumber:
            return "Tidak ada file Word yang dipilih", 400

        profil = (tmp / "profil").as_uri()
        subprocess.run([SOFFICE, f"-env:UserInstallation={profil}", "--headless",
                        "--convert-to", "pdf", "--outdir", str(tmp),
                        *map(str, sumber)], check=True, timeout=300)

        hasil = io.BytesIO()
        with zipfile.ZipFile(hasil, "w") as z:
            for pdf in tmp.glob("*.pdf"):
                z.write(pdf, pdf.name)

    hasil.seek(0)
    return send_file(hasil, as_attachment=True, download_name="hasil_pdf.zip")

if __name__ == "__main__":
    app.run()