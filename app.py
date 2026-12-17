"""Site Flask com login, logout e página protegida.

Variáveis de ambiente lidas pela aplicação:
- PORT: porta HTTP do waitress (padrão: 8000)
- SECRET_KEY: chave secreta para sessão e CSRF (obrigatória)
- DATABASE_PATH: caminho do arquivo SQLite (padrão: app.db)
- COOKIE_SECURE: "true" para enviar cookies apenas via HTTPS (padrão: false)
- ADMIN_USER / ADMIN_PASSWORD: criam o primeiro usuário quando ainda não há nenhum

Execução: python app.py
"""

from __future__ import annotations

import functools
import math
import os
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

try:  # Carrega .env automaticamente, se python-dotenv estiver instalado
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from waitress import serve

# ---------------------------------------------------------------------------
# Parâmetros de segurança
# ---------------------------------------------------------------------------
MAX_TENTATIVAS_USUARIO = 5  # tentativas por usuário + IP dentro da janela
MAX_TENTATIVAS_IP = 20  # teto geral por IP dentro da janela
JANELA_TENTATIVAS = 15 * 60  # segundos
MIN_SENHA_ADMIN = 8

BASE_DIR = Path(__file__).resolve().parent


def _bool_env(nome: str, padrao: bool = False) -> bool:
    valor = os.environ.get(nome)
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}


def _resolver_banco() -> str:
    bruto = (os.environ.get("DATABASE_PATH") or "app.db").strip()
    caminho = Path(bruto)
    if not caminho.is_absolute():
        caminho = BASE_DIR / caminho
    caminho.parent.mkdir(parents=True, exist_ok=True)
    return str(caminho)


SECRET_KEY = (os.environ.get("SECRET_KEY") or "").strip()
if not SECRET_KEY:
    raise RuntimeError(
        "Defina SECRET_KEY no ambiente com uma chave aleatória longa "
        '(ex.: python -c "import secrets; print(secrets.token_hex(32))").'
    )

DATABASE_PATH = _resolver_banco()
COOKIE_SECURE = _bool_env("COOKIE_SECURE", False)

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY,
    DATABASE_PATH=DATABASE_PATH,
    SESSION_COOKIE_NAME="acervo_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=COOKIE_SECURE,
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    MAX_CONTENT_LENGTH=64 * 1024,
)

# Proteção CSRF para todas as requisições que alteram estado (POST/PUT/PATCH/DELETE)
csrf = CSRFProtect(app)

# Hash fictício usado quando o usuário não existe, para equalizar o tempo de resposta
_HASH_FICTICIO = generate_password_hash("senha-ficticia-para-tempo-constante")

# ---------------------------------------------------------------------------
# Banco de dados (SQLite)
# ---------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    ip TEXT NOT NULL,
    attempted_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_attempts_usuario_ip
    ON login_attempts (username, ip, attempted_at);

CREATE INDEX IF NOT EXISTS idx_attempts_ip
    ON login_attempts (ip, attempted_at);
"""


def conectar() -> sqlite3.Connection:
    conn = sqlite3.connect(app.config["DATABASE_PATH"], timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = conectar()
    return g.db


@app.teardown_appcontext
def fechar_db(_excecao: BaseException | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    with conectar() as db:
        db.executescript(SCHEMA)


def criar_admin_inicial() -> None:
    """Cria o primeiro usuário a partir de ADMIN_USER/ADMIN_PASSWORD, se o banco estiver vazio."""
    with conectar() as db:
        if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return

        usuario = (os.environ.get("ADMIN_USER") or "").strip()
        senha = os.environ.get("ADMIN_PASSWORD") or ""
        if not usuario or not senha:
            raise RuntimeError(
                "Nenhum usuário cadastrado. Defina ADMIN_USER e ADMIN_PASSWORD "
                "no ambiente para criar o primeiro usuário."
            )
        if len(senha) < MIN_SENHA_ADMIN:
            raise RuntimeError(
                f"ADMIN_PASSWORD deve ter pelo menos {MIN_SENHA_ADMIN} caracteres."
            )

        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (usuario, generate_password_hash(senha)),
        )


# ---------------------------------------------------------------------------
# Limite de tentativas de login
# ---------------------------------------------------------------------------
def _chave_usuario(username: str) -> str:
    return username.strip().lower()


def verificar_bloqueio(db: sqlite3.Connection, username: str, ip: str) -> int:
    """Retorna os segundos restantes de bloqueio (0 quando não há bloqueio)."""
    agora = time.time()
    desde = agora - JANELA_TENTATIVAS
    chave = _chave_usuario(username)

    por_usuario = db.execute(
        """
        SELECT COUNT(*) AS total, MIN(attempted_at) AS primeiro
        FROM login_attempts
        WHERE username = ? AND ip = ? AND attempted_at >= ?
        """,
        (chave, ip, desde),
    ).fetchone()
    por_ip = db.execute(
        """
        SELECT COUNT(*) AS total, MIN(attempted_at) AS primeiro
        FROM login_attempts
        WHERE ip = ? AND attempted_at >= ?
        """,
        (ip, desde),
    ).fetchone()

    esperas: list[float] = []
    if por_usuario["total"] >= MAX_TENTATIVAS_USUARIO:
        esperas.append(por_usuario["primeiro"] + JANELA_TENTATIVAS - agora)
    if por_ip["total"] >= MAX_TENTATIVAS_IP:
        esperas.append(por_ip["primeiro"] + JANELA_TENTATIVAS - agora)

    return max(0, math.ceil(max(esperas, default=0.0)))


def registrar_falha(db: sqlite3.Connection, username: str, ip: str) -> None:
    agora = time.time()
    db.execute(
        "DELETE FROM login_attempts WHERE attempted_at < ?",
        (agora - JANELA_TENTATIVAS,),
    )
    db.execute(
        "INSERT INTO login_attempts (username, ip, attempted_at) VALUES (?, ?, ?)",
        (_chave_usuario(username), ip, agora),
    )
    db.commit()


def limpar_tentativas(db: sqlite3.Connection, username: str, ip: str) -> None:
    db.execute(
        "DELETE FROM login_attempts WHERE username = ? AND ip = ?",
        (_chave_usuario(username), ip),
    )
    db.commit()


# ---------------------------------------------------------------------------
# Autenticação e utilidades
# ---------------------------------------------------------------------------
@app.before_request
def carregar_usuario() -> None:
    g.user = None
    user_id = session.get("user_id")
    if user_id is None:
        return

    usuario = get_db().execute(
        "SELECT id, username, created_at FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if usuario is None:
        session.clear()
    else:
        g.user = usuario


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            if request.method == "GET":
                destino = request.full_path.rstrip("?")
                return redirect(url_for("login", next=destino))
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def _destino_seguro(alvo: str | None) -> str | None:
    """Aceita apenas caminhos internos do próprio site (evita open redirect)."""
    if not alvo:
        return None
    alvo = alvo.strip()
    if not alvo.startswith("/") or alvo.startswith("//"):
        return None
    parsed = urlparse(alvo)
    if parsed.scheme or parsed.netloc:
        return None
    return alvo


@app.context_processor
def injetar_ano() -> dict[str, int]:
    return {"ano": datetime.now().year}


# ---------------------------------------------------------------------------
# Rotas
# ---------------------------------------------------------------------------
@app.get("/")
def index():
    if g.user is None:
        return redirect(url_for("login"))
    return redirect(url_for("painel"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("painel"))

    next_url = _destino_seguro(request.values.get("next"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        ip = request.remote_addr or "desconhecido"
        db = get_db()

        if not username or not password:
            flash("Informe usuário e senha.", "erro")
            return (
                render_template("login.html", next_url=next_url, username=username),
                400,
            )

        espera = verificar_bloqueio(db, username, ip)
        if espera > 0:
            minutos = max(1, math.ceil(espera / 60))
            flash(
                f"Muitas tentativas de login. Tente novamente em {minutos} minuto(s).",
                "erro",
            )
            return (
                render_template("login.html", next_url=next_url, username=username),
                429,
                {"Retry-After": str(espera)},
            )

        usuario = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if usuario is None:
            check_password_hash(_HASH_FICTICIO, password)
            valido = False
        else:
            valido = check_password_hash(usuario["password_hash"], password)

        if not valido:
            registrar_falha(db, username, ip)
            flash("Usuário ou senha inválidos.", "erro")
            return (
                render_template("login.html", next_url=next_url, username=username),
                401,
            )

        limpar_tentativas(db, username, ip)
        session.clear()
        session.permanent = True
        session["user_id"] = usuario["id"]
        flash("Login realizado com sucesso.", "sucesso")
        return redirect(next_url or url_for("painel"))

    return render_template("login.html", next_url=next_url, username="")


@app.get("/painel")
@login_required
def painel():
    return render_template("painel.html")


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("Sessão encerrada com segurança.", "sucesso")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Tratamento de erros e cabeçalhos de segurança
# ---------------------------------------------------------------------------
@app.errorhandler(CSRFError)
def erro_csrf(_erro: CSRFError):
    return (
        render_template(
            "erro.html",
            codigo=400,
            titulo="Requisição inválida",
            mensagem="O token de segurança (CSRF) está ausente ou expirou. "
            "Recarregue a página e tente novamente.",
        ),
        400,
    )


@app.errorhandler(404)
def erro_404(_erro):
    return (
        render_template(
            "erro.html",
            codigo=404,
            titulo="Página não encontrada",
            mensagem="O endereço acessado não existe ou foi movido.",
        ),
        404,
    )


@app.errorhandler(405)
def erro_405(_erro):
    return (
        render_template(
            "erro.html",
            codigo=405,
            titulo="Método não permitido",
            mensagem="Essa ação não é permitida por este endereço.",
        ),
        405,
    )


@app.errorhandler(500)
def erro_500(_erro):
    return (
        render_template(
            "erro.html",
            codigo=500,
            titulo="Erro interno",
            mensagem="Não foi possível concluir a solicitação. Tente novamente.",
        ),
        500,
    )


@app.after_request
def cabecalhos_seguranca(resposta):
    resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    resposta.headers.setdefault("X-Frame-Options", "DENY")
    resposta.headers.setdefault("Referrer-Policy", "same-origin")
    resposta.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; style-src 'self'; img-src 'self' data:; "
        "form-action 'self'; frame-ancestors 'none'; base-uri 'self'",
    )
    if COOKIE_SECURE:
        resposta.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    if request.endpoint in {"login", "painel"}:
        resposta.headers.setdefault("Cache-Control", "no-store")
    return resposta


# ---------------------------------------------------------------------------
# Inicialização e servidor
# ---------------------------------------------------------------------------
init_db()
criar_admin_inicial()


def main() -> None:
    porta = int((os.environ.get("PORT") or "8000").strip())
    serve(app, host="0.0.0.0", port=porta, threads=4)


if __name__ == "__main__":
    main()
