from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from triagem import SistemaTriagem
from agendamento import SistemaAgendamento
from datetime import datetime
import os
import logging
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', os.urandom(24))
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

CORS(app, resources={r"/api/*": {"origins": "*"}})

limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

sistema_triagem = SistemaTriagem()
sistema_agendamento = SistemaAgendamento()

modelo_path = 'models/triagem_modelo.pkl'
if os.path.exists(modelo_path):
    try:
        sistema_triagem.carregar_modelo()
        logger.info("Modelo de triagem carregado")
    except Exception as e:
        logger.error(f"Erro ao carregar modelo: {e}")
        sistema_triagem.treinar()
else:
    logger.warning("Modelo nao encontrado. Treinando...")
    sistema_triagem.treinar()

fila_pacientes = []


@app.route('/')
def home():
    try:
        return render_template('index.html')
    except Exception:
        return "<h1>Sistema de Agendamento Medico Inteligente</h1>", 200


@app.route('/api/status', methods=['GET'])
@limiter.limit("10 per minute")
def status():
    return jsonify({
        "status": "operacional",
        "versao": "1.0.0",
        "pacientes_aguardando": len(fila_pacientes),
        "timestamp": datetime.now().isoformat()
    })


@app.route('/api/triagem', methods=['POST'])
@limiter.limit("20 per minute")
def triagem():
    try:
        dados = request.get_json(silent=True) or {}
        sintomas = dados.get('sintomas', '').strip()

        if not sintomas:
            return jsonify({"erro": "Campo sintomas obrigatorio", "codigo": "CAMPO_OBRIGATORIO"}), 400

        if len(sintomas) < 10:
            return jsonify({"erro": "Descricao muito curta", "codigo": "SINTOMAS_INSUFICIENTES"}), 400

        nivel_urgencia = int(sistema_triagem.prever_urgencia(sintomas))
        justificativa = "Classificacao por modelo local de machine learning"
        fonte = "modelo_local"

        logger.info(f"Triagem: urgencia {nivel_urgencia}/5")

        return jsonify({
            "nivel_urgencia": nivel_urgencia,
            "sintomas_analisados": sintomas,
            "justificativa": justificativa,
            "fonte_classificacao": fonte,
            "timestamp": datetime.now().isoformat()
        }), 200

    except Exception as erro:
        logger.error(f"Erro na triagem: {erro}")
        return jsonify({"erro": "Erro interno", "codigo": "ERRO_INTERNO"}), 500


@app.route('/api/pacientes', methods=['POST'])
@limiter.limit("10 per minute")
def adicionar_paciente():
    try:
        dados = request.get_json(silent=True) or {}
        campos_obrigatorios = ['nome', 'idade', 'convenio', 'sintomas']
        faltantes = [c for c in campos_obrigatorios if c not in dados]

        if faltantes:
            return jsonify({"erro": f"Campos faltantes: {', '.join(faltantes)}", "codigo": "CAMPOS_FALTANTES"}), 400

        nome = str(dados['nome']).strip()
        idade = dados['idade']
        convenio = str(dados['convenio']).strip().lower()
        sintomas = str(dados['sintomas']).strip()

        if not nome:
            return jsonify({"erro": "Nome invalido", "codigo": "NOME_INVALIDO"}), 400

        try:
            idade = int(idade)
        except Exception:
            return jsonify({"erro": "Idade deve ser numerica", "codigo": "IDADE_INVALIDA"}), 400

        if idade < 0 or idade > 120:
            return jsonify({"erro": "Idade fora de faixa", "codigo": "IDADE_FORA_FAIXA"}), 400

        if len(sintomas) < 10:
            return jsonify({"erro": "Sintomas muito curtos", "codigo": "SINTOMAS_INSUFICIENTES"}), 400

        urgencia = sistema_triagem.prever_urgencia(sintomas)

        paciente = {
            'id': len(fila_pacientes) + 1,
            'nome': nome,
            'idade': idade,
            'convenio': convenio,
            'sintomas': sintomas,
            'urgencia_medica': int(urgencia),
            'preferencia_medico': bool(dados.get('preferencia_medico', False)),
            'dias_na_fila': int(dados.get('dias_na_fila', 0)),
            'data_cadastro': datetime.now().isoformat(),
            'contato': str(dados.get('contato', '')).strip()
        }

        fila_pacientes.append(paciente)
        logger.info(f"Paciente cadastrado ID {paciente['id']}, urgencia {urgencia}/5")

        return jsonify({
            "mensagem": "Paciente cadastrado com sucesso",
            "paciente_id": paciente['id'],
            "posicao_inicial": len(fila_pacientes),
            "urgencia_classificada": int(urgencia)
        }), 201

    except Exception as erro:
        logger.error(f"Erro ao cadastrar: {erro}")
        return jsonify({"erro": "Erro interno", "codigo": "ERRO_CADASTRO"}), 500


@app.route('/api/fila', methods=['GET'])
@limiter.limit("30 per minute")
def consultar_fila():
    try:
        fila_ordenada = sistema_agendamento.ordenar_fila(fila_pacientes.copy())
        return jsonify({
            "total_pacientes": len(fila_ordenada),
            "fila": fila_ordenada,
            "ultima_atualizacao": datetime.now().isoformat()
        }), 200
    except Exception as erro:
        logger.error(f"Erro ao consultar fila: {erro}")
        return jsonify({"erro": "Erro interno", "total_pacientes": 0, "fila": []}), 500


@app.route('/api/agenda', methods=['GET'])
@limiter.limit("20 per minute")
def gerar_agenda():
    try:
        fila_ordenada = sistema_agendamento.ordenar_fila(fila_pacientes.copy())
        data_inicio = datetime.now()
        agenda = sistema_agendamento.gerar_agenda(fila_ordenada, data_inicio)
        return jsonify({
            "total_agendamentos": len(agenda),
            "agenda": agenda,
            "data_geracao": datetime.now().isoformat()
        }), 200
    except Exception as erro:
        logger.error(f"Erro ao gerar agenda: {erro}")
        return jsonify({"erro": "Erro interno", "total_agendamentos": 0, "agenda": []}), 500


@app.route('/api/configuracao', methods=['POST'])
@limiter.limit("5 per minute")
def atualizar_configuracao():
    try:
        config = request.get_json(silent=True) or {}
        sistema_agendamento.configurar_preferencias_medico(config)
        logger.info(f"Configuracoes atualizadas: {config}")
        return jsonify({
            "mensagem": "Configuracoes atualizadas",
            "configuracao_atual": sistema_agendamento.config_medico
        }), 200
    except Exception as erro:
        logger.error(f"Erro ao atualizar config: {erro}")
        return jsonify({"erro": "Erro interno"}), 500


@app.errorhandler(404)
def nao_encontrado(_erro):
    return jsonify({"erro": "Endpoint nao encontrado"}), 404


@app.errorhandler(500)
def erro_interno(erro):
    logger.error(f"Erro interno: {erro}")
    return jsonify({"erro": "Erro interno do servidor"}), 500


if __name__ == '__main__':
    print("\n" + "=" * 70)
    print(" SISTEMA DE AGENDAMENTO MEDICO INTELIGENTE")
    print("=" * 70)
    print(f" Interface: http://127.0.0.1:{os.getenv('PORT', 5001)}/")
    print(f" Status: http://127.0.0.1:{os.getenv('PORT', 5001)}/api/status")
    print("=" * 70 + "\n")

    app.run(
        debug=os.getenv('FLASK_ENV') == 'development',
        port=int(os.getenv('PORT', 5001)),
        host=os.getenv('HOST', '127.0.0.1')
    )
