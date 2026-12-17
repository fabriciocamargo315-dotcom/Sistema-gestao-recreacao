import os
import sys
import time
import secrets
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, jsonify, abort, send_from_directory
)
from flask_wtf.csrf import CSRFProtect, CSRFError
from werkzeug.security import check_password_hash, generate_password_hash

from conn import db
from models import Usuario
from repository.servico_repository import ServicoRepository
from route.cliente_route import cliente_bp
from route.servico_route import servico_bp
from route.orcamento_route import orcamento_bp
from route.contrato_route import contrato_bp
from route.caixa_route import caixa_bp
from route.dashboard_route import dashboard_bp
from route.agendamento_route import agendamento_bp
from route.ajudante_route import ajudante_bp

WHATSAPP_NUMERO = '5511999990000'

PASTAS_PUBLICAS = ('img', 'javascript', 'styles')
EXTENSOES_PUBLICAS = {
    '.css', '.js', '.map',
    '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.ico', '.avif',
    '.woff', '.woff2', '.ttf', '.otf',
    '.mp4', '.webm', '.pdf',
}

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'html'),
    static_folder=None,
)


@app.route('/static/<path:filename>', endpoint='static')
def arquivos_estaticos(filename):
    """Serve só img/, javascript/ e styles/ e só extensões de recursos visuais.
    Mantém url_for('static', filename='styles/x.css') funcionando nos templates."""
    partes = filename.replace('\\', '/').split('/', 1)
    if len(partes) != 2 or partes[0] not in PASTAS_PUBLICAS:
        abort(404)
    pasta, resto = partes
    if os.path.splitext(resto)[1].lower() not in EXTENSOES_PUBLICAS:
        abort(404)
    return send_from_directory(os.path.join(BASE_DIR, pasta), resto)


def _carregar_secret_key():
    chave = os.environ.get('SECRET_KEY')
    if chave:
        return chave
    caminho = os.path.join(BASE_DIR, '.secret_key')
    if os.path.exists(caminho):
        with open(caminho, 'r') as f:
            return f.read().strip()
    chave = secrets.token_hex(32)
    with open(caminho, 'w') as f:
        f.write(chave)
    try:
        os.chmod(caminho, 0o600)
    except OSError:
        pass
    return chave


app.secret_key = _carregar_secret_key()
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.environ.get('HTTPS') == '1',
    WTF_CSRF_TIME_LIMIT=None,
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)

csrf = CSRFProtect(app)


@app.before_request
def before_request():
    if db.is_closed():
        db.connect()


@app.teardown_request
def teardown_request(exc):
    if not db.is_closed():
        db.close()


ROTAS_PUBLICAS = {'index', 'login', 'static'}


@app.before_request
def exigir_login():
    if request.endpoint in ROTAS_PUBLICAS or session.get('usuario_id'):
        return

    if request.method != 'GET' or request.is_json:
        return jsonify({'status': 'erro', 'mensagem': 'Sessão expirada. Faça login.'}), 401
    return redirect(url_for('login'))


MAX_TENTATIVAS = 5
BLOQUEIO_SEGUNDOS = 300
_falhas = {}

_HASH_FALSO = generate_password_hash(secrets.token_hex(8))


def _bloqueado(ip):
    registro = _falhas.get(ip)
    if not registro:
        return False
    contagem, inicio = registro
    if time.time() - inicio > BLOQUEIO_SEGUNDOS:
        _falhas.pop(ip, None)
        return False
    return contagem >= MAX_TENTATIVAS


def _registrar_falha(ip):
    contagem, inicio = _falhas.get(ip, (0, time.time()))
    if time.time() - inicio > BLOQUEIO_SEGUNDOS:
        contagem, inicio = 0, time.time()
    _falhas[ip] = (contagem + 1, inicio)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('usuario_id'):
        return redirect(url_for('painel'))

    erro = None
    if request.method == 'POST':
        ip = request.remote_addr or 'desconhecido'

        if _bloqueado(ip):
            erro = 'Muitas tentativas. Aguarde alguns minutos.'
            return render_template('login.html', erro=erro), 429

        nome = (request.form.get('nome') or '').strip()
        senha = request.form.get('senha') or ''

        usuario = Usuario.get_or_none(Usuario.nome == nome)
        if usuario:
            valido = usuario.check_senha(senha)
        else:
            check_password_hash(_HASH_FALSO, senha)
            valido = False

        if valido:
            _falhas.pop(ip, None)
            session.clear()
            session.permanent = False
            session['usuario_id'] = usuario.id
            session['usuario_nome'] = usuario.nome
            return redirect(url_for('painel'))

        _registrar_falha(ip)
        erro = 'Usuário ou senha inválidos.'
        return render_template('login.html', erro=erro), 401

    return render_template('login.html', erro=erro)


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.errorhandler(CSRFError)
def csrf_erro(e):
    if request.is_json or request.headers.get('X-CSRFToken') is not None:
        return jsonify({
            'status': 'erro',
            'mensagem': 'Sessão inválida. Recarregue a página e tente de novo.'
        }), 400
    return 'Requisição inválida (CSRF). Recarregue a página e tente de novo.', 400


@app.errorhandler(500)
def erro_interno(e):
    app.logger.exception('Erro interno')
    if request.is_json:
        return jsonify({'status': 'erro', 'mensagem': 'Erro interno.'}), 500
    return 'Erro interno do servidor.', 500


@app.after_request
def cabecalhos_seguranca(resp):
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    resp.headers['X-Frame-Options'] = 'SAMEORIGIN'
    resp.headers['Referrer-Policy'] = 'same-origin'
    if session.get('usuario_id') and request.endpoint != 'static':
        resp.headers['Cache-Control'] = 'no-store'
    return resp


app.register_blueprint(cliente_bp)
app.register_blueprint(servico_bp)
app.register_blueprint(orcamento_bp)
app.register_blueprint(contrato_bp)
app.register_blueprint(caixa_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(agendamento_bp)
app.register_blueprint(ajudante_bp)


@app.route('/principal.html')
def painel():
    return render_template('principal.html')


@app.route('/')
@app.route('/index.html')
def index():
    if session.get('usuario_id'):
        session.clear()
    return render_template(
        'index.html',
        servicos=ServicoRepository.listar_vitrine(),
        whatsapp_numero=WHATSAPP_NUMERO,
    )


if __name__ == '__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)
