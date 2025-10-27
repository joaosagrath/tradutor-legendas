import os, sys, json, time
from collections import deque
from queue import Queue
from flask import Flask, render_template, request, Response, jsonify

# ====== Ambiente / paths portáteis (lado do .exe) ======
from dotenv import load_dotenv

APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(APP_DIR, ".env"))  # .env ao lado do exe/py

def resource_path(rel_path: str) -> str:
    base = getattr(sys, "_MEIPASS", APP_DIR)
    return os.path.join(base, rel_path)

CONFIG_PATH = os.getenv("ENGINE_CONFIG_PATH", os.path.join(APP_DIR, "engine_config.json"))

# ====== Tradução (Google = deep-translator / DeepL SDK) ======
from deep_translator import GoogleTranslator
try:
    import deepl
except ImportError:
    deepl = None

USE_DEEPL_ENV = os.getenv("USE_DEEPL", "0") == "1"
DEEPL_KEY = os.getenv("DEEPL_AUTH_KEY")

DEST_LANG = "pt"       # Google (deep-translator)
BATCH_SIZE = 40        # número de linhas por lote
SLEEP_PER_CHUNK = 0.0  # opcional para “visualizar” o streaming

GT = GoogleTranslator(source="auto", target=DEST_LANG)
DEEPL_TR = None
CURRENT_ENGINE = "google"  # 'google' | 'deepl'

# ====== App Flask ======
app = Flask(
    __name__,
    template_folder=resource_path("templates"),
    static_folder=resource_path("static"),
)

uploaded_subtitle = []

# ====== LOGS (SSE) ======
log_buffer = deque(maxlen=500)  # últimos 500 eventos
subscribers = set()             # conjunto de filas de cada cliente conectado

def log(msg: str):
    """Registra no console + envia aos assinantes SSE + guarda no buffer."""
    ts = time.strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    log_buffer.append(line)
    for q in list(subscribers):
        try:
            q.put_nowait(line)
        except Exception:
            pass

def sse_stream():
    """Gerador SSE por conexão: manda backlog e fica escutando a fila."""
    q = Queue()
    subscribers.add(q)
    try:
        # backlog inicial
        for line in list(log_buffer):
            yield f"data: {line}\n\n"
        # eventos novos
        while True:
            msg = q.get()
            yield f"data: {msg}\n\n"
    except GeneratorExit:
        pass
    finally:
        subscribers.discard(q)

@app.route("/logs")
def logs():
    # desabilita buffer e cache para SSE
    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return Response(sse_stream(), headers=headers, mimetype="text/event-stream")

# ====== Engine helpers ======
def is_deepl_ready():
    return bool(deepl and DEEPL_KEY)

def deepl_works() -> bool:
    """Valida de fato a chave do DeepL (get_usage)."""
    if not is_deepl_ready():
        return False
    try:
        tr = DEEPL_TR or deepl.Translator(DEEPL_KEY)
        tr.get_usage()
        return True
    except Exception as e:
        log(f"DeepL healthcheck falhou: {e}")
        return False

def engine_display_name(code: str) -> str:
    return "DeepL" if code == "deepl" else "Google (deep-translator)"

def save_engine_preference(engine_code: str):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({"engine": engine_code}, f)
    except Exception as e:
        log(f"Falha ao salvar {CONFIG_PATH}: {e}")

def load_engine_preference() -> str:
    prefer = None
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and data.get("engine") in ("google", "deepl"):
                    prefer = data["engine"]
        except Exception as e:
            log(f"Falha ao ler {CONFIG_PATH}: {e}")
    if prefer is None:
        prefer = "deepl" if (USE_DEEPL_ENV and is_deepl_ready()) else "google"
    return prefer

def set_engine(engine_code: str):
    """Seleciona engine. Só aceita DeepL se a chave estiver OK."""
    global CURRENT_ENGINE, DEEPL_TR
    if engine_code not in ("google", "deepl"):
        return False, "Engine inválido. Use 'google' ou 'deepl'."

    if engine_code == "deepl":
        if not is_deepl_ready():
            return False, "DeepL indisponível: instale 'deepl' e defina DEEPL_AUTH_KEY."
        try:
            DEEPL_TR = deepl.Translator(DEEPL_KEY)
            DEEPL_TR.get_usage()  # valida a key
        except Exception as e:
            DEEPL_TR = None
            return False, f"DeepL não autenticado/indisponível: {e}"

    CURRENT_ENGINE = engine_code
    save_engine_preference(engine_code)
    log(f"Engine selecionado: {engine_display_name(CURRENT_ENGINE)}")
    return True, "OK"

# ====== Legenda helpers ======
def should_translate(line: str) -> bool:
    s = line.strip()
    if s == "" or s.isdigit() or "-->" in s:
        return False
    return True

def split_newline(line: str):
    if line.endswith("\r\n"):
        return line[:-2], "\r\n"
    elif line.endswith("\n"):
        return line[:-1], "\n"
    elif line.endswith("\r"):
        return line[:-1], "\r"
    else:
        return line, ""

def translate_batch(texts):
    """Traduz a lista de strings usando o engine atual (fallback p/ Google)."""
    if not texts:
        return []
    # DeepL
    if CURRENT_ENGINE == "deepl" and is_deepl_ready() and DEEPL_TR:
        try:
            res = DEEPL_TR.translate_text(texts, target_lang="PT-BR")
            if not isinstance(res, list):
                res = [res]
            return [r.text for r in res]
        except Exception as e:
            log(f"DeepL falhou: {e}. Fallback -> Google")
    # Google
    try:
        translated = GT.translate_batch(texts)
        if isinstance(translated, str):
            translated = [translated]
        return translated
    except Exception as e:
        log(f"GoogleTranslator falhou: {e}. Devolvendo original.")
        return texts

def flush_batch(batch_texts, batch_nls):
    if not batch_texts:
        return
    translated_list = translate_batch(batch_texts)
    if len(translated_list) != len(batch_nls):
        translated_list = batch_texts
    for t, nl in zip(translated_list, batch_nls):
        yield (t or "") + nl
        if SLEEP_PER_CHUNK:
            time.sleep(SLEEP_PER_CHUNK)

# ====== Rotas ======
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/engine", methods=["GET", "POST"])
def engine():
    if request.method == "GET":
        eff_code = "deepl" if (CURRENT_ENGINE == "deepl" and deepl_works()) else "google"
        return jsonify({
            "engine": engine_display_name(CURRENT_ENGINE),
            "code": CURRENT_ENGINE,
            "deepl_ready": bool(is_deepl_ready()),
            "deepl_ok": bool(eff_code == "deepl"),
            "effective_engine": engine_display_name(eff_code),
            "effective_code": eff_code,
            "google_ready": True
        }), 200

    data = request.get_json(silent=True) or {}
    desired = str(data.get("engine", "")).lower()
    ok, msg = set_engine(desired)
    status = 200 if ok else 400
    eff_code = "deepl" if (CURRENT_ENGINE == "deepl" and deepl_works()) else "google"
    if ok:
        log(f"Engine efetivo: {engine_display_name(eff_code)}")
    else:
        log(f"Tentativa de trocar engine falhou: {msg}")
    return jsonify({
        "ok": ok,
        "message": msg,
        "engine": engine_display_name(CURRENT_ENGINE),
        "code": CURRENT_ENGINE,
        "deepl_ready": bool(is_deepl_ready()),
        "deepl_ok": bool(eff_code == "deepl"),
        "effective_engine": engine_display_name(eff_code),
        "effective_code": eff_code,
        "google_ready": True
    }), status

@app.route("/upload", methods=["POST"])
def upload():
    global uploaded_subtitle
    f = request.files.get("file")
    if not f:
        return "Nenhum arquivo enviado", 400

    content = f.read().decode("utf-8", errors="ignore")
    uploaded_subtitle = content.splitlines(keepends=True)
    log(f"Legenda carregada: {len(uploaded_subtitle)} linhas recebidas.")
    return "OK"

@app.route("/traduzir", methods=["POST"])
def traduzir():
    def generate():
        log(f"Iniciando tradução (engine alvo: {engine_display_name(CURRENT_ENGINE)})")
        batch_texts, batch_nls = [], []
        for line in uploaded_subtitle:
            if should_translate(line):
                text, nl = split_newline(line)
                batch_texts.append(text); batch_nls.append(nl)
                if len(batch_texts) >= BATCH_SIZE:
                    yield from flush_batch(batch_texts, batch_nls)
                    batch_texts.clear(); batch_nls.clear()
            else:
                if batch_texts:
                    yield from flush_batch(batch_texts, batch_nls)
                    batch_texts.clear(); batch_nls.clear()
                yield line  # preserva linha não traduzível
        if batch_texts:
            yield from flush_batch(batch_texts, batch_nls)
        log("Tradução concluída.")
    return Response(generate(), mimetype="text/plain; charset=utf-8")

@app.route("/shutdown", methods=["POST"])
def shutdown():
    """Encerra o servidor Flask (útil no build --windowed, sem console)."""
    log("Solicitação de encerramento recebida. Finalizando o app...")
    # Tenta encerrar via Werkzeug (dev server)
    func = request.environ.get("werkzeug.server.shutdown")
    if func is not None:
        func()
        return "Encerrando...", 200
    # Fallback duro (caso esteja sem o hook do werkzeug)
    os._exit(0)  # noqa: SIM105

# ====== Inicialização ======
if __name__ == "__main__":
    initial = load_engine_preference()
    ok, msg = set_engine(initial)
    if not ok:
        log(f"{msg} — caindo para Google.")
        set_engine("google")

    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    OPEN_BROWSER = os.getenv("AUTO_OPEN_BROWSER", "1") == "1"

    def _open_when_ready():
        import threading, webbrowser, urllib.request
        url = f"http://{HOST}:{PORT}"
        for _ in range(30):
            time.sleep(0.2)
            try:
                urllib.request.urlopen(url, timeout=0.2)
                break
            except Exception:
                continue
        webbrowser.open(url)

    if OPEN_BROWSER:
        import threading
        threading.Thread(target=_open_when_ready, daemon=True).start()

    app.run(host=HOST, port=PORT, debug=False, threaded=True, use_reloader=False)
