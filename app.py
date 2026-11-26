import base64
from io import BytesIO
from pathlib import Path

from flask import Flask, Request, jsonify, render_template, request, send_file
from werkzeug.utils import secure_filename

from detector import CATEGORIES, MAX_LLM_INSTRUCTIONS, compile_custom_patterns, replace
from documents import KINDS, export, extract
from recovery import create, restore

VERSION = Path(__file__).with_name("VERSION").read_text(encoding="ascii").strip()
MAX_DOCUMENT = 12_000_000
MAX_EXPORT = 20_000_000
MAX_RECOVERY = 16_001_000
class MemoryRequest(Request):
    def _get_file_stream(self, total_content_length, content_type, filename=None, content_length=None):
        return BytesIO()


app = Flask(__name__)
app.request_class = MemoryRequest
app.config.update(MAX_CONTENT_LENGTH=MAX_EXPORT + MAX_RECOVERY + 32_000,
                  MAX_FORM_MEMORY_SIZE=256_000, MAX_FORM_PARTS=32,
                  TRUSTED_HOSTS=["localhost", "127.0.0.1", "[::1]"])


@app.before_request
def check_origin():
    if request.method == "POST" and request.headers.get("Origin") != request.host_url.rstrip("/"):
        return jsonify(error="Apri questa app dal suo indirizzo locale per inviare file."), 403


@app.after_request
def headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    )
    return response


@app.errorhandler(413)
def too_large(_error):
    return jsonify(error="Il caricamento supera i limiti consentiti."), 413


def upload(field, maximum):
    file = request.files.get(field)
    if not file or not file.filename:
        raise ValueError("Seleziona tutti i file richiesti.")
    data = file.stream.read(maximum + 1)
    if not data or len(data) > maximum:
        raise ValueError(f"Il file deve essere non vuoto e pesare al massimo {maximum // 1_000_000} MB.")
    return file.filename, data


def password_from_form():
    password = request.form.get("password", "")
    if len(password) < 12 or len(password) > 256:
        raise ValueError("Inserisci una password da 12 a 256 caratteri.")
    return password


def encoded(data):
    return base64.b64encode(data).decode("ascii")


@app.get("/")
def index():
    return render_template("index.html", version=VERSION, categories=CATEGORIES,
                           max_llm_instructions=MAX_LLM_INSTRUCTIONS)


@app.post("/api/anonymize")
def anonymize():
    try:
        filename, original = upload("document", MAX_DOCUMENT)
        kind = Path(filename).suffix.lower().lstrip(".")
        if kind not in KINDS:
            raise ValueError("Sono supportati i formati PDF, DOCX e XLSX.")
        safe_name = (secure_filename(Path(filename).stem)[:170].strip(".") or "originale") + "." + kind
        password = password_from_form()
        manual = [line.strip() for line in request.form.get("terms", "").splitlines() if line.strip()]
        if len(manual) > 100 or any(len(term) > 160 for term in manual):
            raise ValueError("Inserisci al massimo 100 termini, lunghi fino a 160 caratteri.")
        enabled = (set(request.form.getlist("categories"))
                   if request.form.get("category_selection") == "1" else set(CATEGORIES))
        if enabled - CATEGORIES.keys():
            raise ValueError("Una o più categorie selezionate non sono valide.")
        patterns = compile_custom_patterns(request.form.get("regexes", ""))
        use_llm = request.form.get("llm") == "on"
        llm_instructions = request.form.get("llm_instructions", "").strip() if use_llm else ""
        if len(llm_instructions) > MAX_LLM_INSTRUCTIONS:
            raise ValueError(f"Le istruzioni per Ollama possono contenere al massimo {MAX_LLM_INSTRUCTIONS} caratteri.")
        if not (enabled - {"ALTRO"}) and not (use_llm and "ALTRO" in enabled) and not manual and not patterns:
            raise ValueError("Seleziona almeno una categoria o aggiungi un termine o una regex.")
        try:
            segments, groups, warnings = extract(kind, original, request.form.get("ocr") == "on")
        except ValueError:
            raise
        except Exception:
            raise ValueError("Impossibile leggere il documento. Verifica formato, integrità e disponibilità dell’OCR.") from None
        count = replace(segments, manual, use_llm, enabled, patterns, llm_instructions=llm_instructions)
        document = export(kind, segments, groups)
        if len(document) > MAX_EXPORT:
            raise ValueError("Il documento pseudonimizzato supera il limite di 20 MB.")
        recovery = create(original, safe_name, document, password)
        if kind == "xlsx":
            preview = "\n".join(f"Foglio {s.position[0] + 1} · riga {s.position[1]} · colonna {s.position[2]}   {s.text}"
                                for s in segments)
        else:
            preview = "\n".join(segment.text for segment in segments)
        return jsonify(document=encoded(document), recovery=encoded(recovery), kind=kind,
                       count=count, preview=preview, warnings=warnings)
    except ValueError as error:
        return jsonify(error=str(error)), 400


@app.post("/api/restore")
def restore_original():
    try:
        _, document = upload("document", MAX_EXPORT)
        _, recovery = upload("recovery", MAX_RECOVERY)
        original, filename = restore(document, recovery, password_from_form())
        return send_file(BytesIO(original), mimetype="application/octet-stream",
                         as_attachment=True, download_name=filename)
    except ValueError as error:
        return jsonify(error=str(error)), 400
