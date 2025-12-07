import aiohttp
from flask import Flask, render_template, request
import asyncio
import json


app = Flask(__name__)

# Filtro customizado para formatar números como float
@app.template_filter('floatformat')
def floatformat(value, precision=2):
    try:
        return f"{float(value):.{precision}f}"
    except ValueError:
        return value

# Página inicial
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/conta_corrente')
def conta_corrente():
    return render_template('conta_corrente/conta_corrente.html')

async def consultar_extrato_async(mes, ano, numero_conta, agrupar_cnab=None, dia_inicial=None, dia_final=None):
    base_url = f"https://sandbox.sicoob.com.br/sicoob/sandbox/conta-corrente/v4/extrato/{mes}/{ano}"
    params = {
        "numeroContaCorrente": numero_conta,
        "agruparCNAB": agrupar_cnab,
        "diaInicial": dia_inicial,
        "diaFinal": dia_final
    }
    query_string = '&'.join([f"{key}={value}" for key, value in params.items() if value])
    url_completa = f"{base_url}?{query_string}"
    headers = {
        "Authorization": "Bearer 1301865f-c6bc-38f3-9f49-666dbcfc59c3",
        "client_id": "9b5e603e428cc477a2841e2683c92d21",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url_completa, headers=headers) as response:
            if response.status == 200:
                conteudo = await response.text()
                return json.loads(conteudo)
            else:
                erro = await response.text()
                print(f"Erro {response.status}: {erro}")
                return None

@app.route('/conta_corrente/recuperar_extrato', methods=['GET', 'POST'])
def recuperar_extrato():
    if request.method == 'POST':
        # Captura os campos do formulário
        numero_conta = request.form.get('numeroConta')
        mes = request.form.get('mes')
        ano = request.form.get('ano')
        agrupar_cnab = request.form.get('agruparCNAB')
        dia_inicial = request.form.get('diaInicial')
        dia_final = request.form.get('diaFinal')

        # Chama a função assíncrona
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        extrato = loop.run_until_complete(
            consultar_extrato_async(mes, ano, numero_conta, agrupar_cnab, dia_inicial, dia_final)
        )

        if extrato:
            resultados = extrato.get('transacoes', [])
            saldo_atual = extrato.get('saldoAtual', "N/A")
            saldo_anterior = extrato.get('saldoAnterior', "N/A")
        else:
            resultados = []
            saldo_atual = saldo_anterior = "Erro ao acessar a API."

        return render_template(
            'conta_corrente/recuperar_extrato.html',
            resultados=resultados,
            saldo_atual=saldo_atual,
            saldo_anterior=saldo_anterior
        )

    return render_template('conta_corrente/recuperar_extrato.html')

async def consultar_saldo_async(numero_conta=None):
    base_url = "https://sandbox.sicoob.com.br/sicoob/sandbox/conta-corrente/v4/saldo"
    params = {}
    if numero_conta:
        params["numeroContaCorrente"] = numero_conta

    headers = {
        "Authorization": "Bearer 1301865f-c6bc-38f3-9f49-666dbcfc59c3",  # Substitua pelo token real
        "client_id": "9b5e603e428cc477a2841e2683c92d21",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(base_url, headers=headers, params=params) as response:
            if response.status == 200:
                conteudo = await response.text()
                return json.loads(conteudo)
            else:
                erro = await response.text()
                print(f"Erro {response.status}: {erro}")
                return None

@app.route('/conta_corrente/consultar_saldo', methods=['GET', 'POST'])
def consultar_saldo():
    if request.method == 'POST':
        # Captura o parâmetro opcional
        numero_conta = request.form.get('numeroContaCorrente')

        # Chama a função assíncrona
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        saldo_data = loop.run_until_complete(consultar_saldo_async(numero_conta))

        if saldo_data:
            saldo_formatado = {
                "saldo": f"R$ {saldo_data['saldo']:.2f}",
                "saldoBloqueado": f"R$ {saldo_data['saldoBloqueado']:.2f}",
                "saldoLimite": f"R$ {saldo_data['saldoLimite']:.2f}",
            }
        else:
            saldo_formatado = None

        return render_template(
            'conta_corrente/consultar_saldo.html',
            saldo=saldo_formatado,
            erro="Erro ao acessar a API" if saldo_data is None else None
        )

    return render_template('conta_corrente/consultar_saldo.html', saldo=None, erro=None)

# Rotas para "Cobrança Bancária de Pagamentos"
@app.route('/cobranca_bancaria')
def cobranca_bancaria():
    return render_template('cobranca_bancaria/cobranca_bancaria.html')

@app.route('/cobranca_bancaria/consultar_boleto', methods=['GET', 'POST'])
def consultar_boleto():
    if request.method == 'POST':
        # Captura os campos do formulário
        codigo_barras = request.form.get('codigoBarras')
        numero_conta = request.form.get('numeroConta')
        data_pagamento = request.form.get('dataPagamento', None)
        
        # Validação de campos obrigatórios
        if not codigo_barras or not numero_conta:
            return render_template('cobranca_bancaria/consultar_boleto.html', erro="Campos obrigatórios não preenchidos", resultado=None)

        # Construção do endpoint e parâmetros
        base_url = f"https://sandbox.sicoob.com.br/sicoob/sandbox/cobranca-bancaria-pagamentos/v3/boletos/{codigo_barras}"
        params = {"numeroConta": numero_conta}
        if data_pagamento:
            params["dataPagamento"] = data_pagamento

        headers = {
            "Authorization": "Bearer 1301865f-c6bc-38f3-9f49-666dbcfc59c3",  # Substitua pelo token real
            "client_id": "9b5e603e428cc477a2841e2683c92d21",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

        # Requisição assíncrona à API
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            resultado = loop.run_until_complete(consultar_boleto_async(base_url, headers, params))
        except Exception as e:
            return render_template('cobranca_bancaria/consultar_boleto.html', erro=f"Erro ao acessar a API: {e}", resultado=None)

        return render_template('cobranca_bancaria/consultar_boleto.html', erro=None, resultado=resultado)

    return render_template('cobranca_bancaria/consultar_boleto.html', erro=None, resultado=None)

async def consultar_boleto_async(url, headers, params):
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, params=params) as response:
            if response.status == 200:
                conteudo = await response.json()
                return conteudo.get('resultado', {})
            else:
                erro = await response.text()
                print(f"Erro {response.status}: {erro}")
                return {"erro": erro}

@app.route('/cobranca_bancaria/consultar_comprovante', methods=['GET', 'POST'])
def consultar_comprovante():
    if request.method == 'POST':
        # Captura os campos do formulário
        id_pagamento = request.form.get('idPagamento')
        numero_conta = request.form.get('numeroConta')

        # Validação de campos obrigatórios
        if not id_pagamento or not numero_conta:
            return render_template('cobranca_bancaria/consultar_comprovante.html', erro="Campos obrigatórios não preenchidos", resultado=None)

        # Construção do endpoint e parâmetros
        base_url = f"https://sandbox.sicoob.com.br/sicoob/sandbox/cobranca-bancaria-pagamentos/v3/boletos/pagamentos/{id_pagamento}/comprovantes"
        params = {"numeroConta": numero_conta}

        headers = {
            "Authorization": "Bearer 1301865f-c6bc-38f3-9f49-666dbcfc59c3",  # Substitua pelo token real
            "client_id": "9b5e603e428cc477a2841e2683c92d21",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

        # Requisição assíncrona à API
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            resultado = loop.run_until_complete(consultar_comprovante_async(base_url, headers, params))
        except Exception as e:
            return render_template('cobranca_bancaria/consultar_comprovante.html', erro=f"Erro ao acessar a API: {e}", resultado=None)

        return render_template('cobranca_bancaria/consultar_comprovante.html', erro=None, resultado=resultado)

    return render_template('cobranca_bancaria/consultar_comprovante.html', erro=None, resultado=None)

async def consultar_comprovante_async(url, headers, params):
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, params=params) as response:
            if response.status == 200:
                conteudo = await response.json()
                return conteudo.get('resultado', {})
            else:
                erro = await response.text()
                print(f"Erro {response.status}: {erro}")
                return {"erro": erro}

@app.route('/cobranca_bancaria/consultar_idempotency', methods=['GET', 'POST'])
def consultar_idempotency():
    if request.method == 'POST':
        # Captura o campo do formulário
        idempotency = request.form.get('idempotency')

        # Validação de campos obrigatórios
        if not idempotency:
            return render_template('cobranca_bancaria/consultar_idempotency.html', erro="O campo Idempotency é obrigatório.", resultado=None)

        # Construção do endpoint
        base_url = f"https://sandbox.sicoob.com.br/sicoob/sandbox/cobranca-bancaria-pagamentos/v3/boletos/pagamentos/{idempotency}/idempotency/comprovantes"

        headers = {
            "Authorization": "Bearer 1301865f-c6bc-38f3-9f49-666dbcfc59c3",  # Substitua pelo token real
            "client_id": "9b5e603e428cc477a2841e2683c92d21",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

        # Requisição assíncrona à API
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            resultado = loop.run_until_complete(consultar_idempotency_async(base_url, headers))
        except Exception as e:
            return render_template('cobranca_bancaria/consultar_idempotency.html', erro=f"Erro ao acessar a API: {e}", resultado=None)

        return render_template('cobranca_bancaria/consultar_idempotency.html', erro=None, resultado=resultado)

    return render_template('cobranca_bancaria/consultar_idempotency.html', erro=None, resultado=None)

async def consultar_idempotency_async(url, headers):
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                conteudo = await response.json()
                return conteudo.get('resultado', {})
            else:
                erro = await response.text()
                print(f"Erro {response.status}: {erro}")
                return {"erro": erro}

@app.route('/cobranca_bancaria/consultar_boletos_dda', methods=['GET', 'POST'])
def consultar_boletos_dda():
    if request.method == 'POST':
        # Captura os campos do formulário
        numero_conta = request.form.get('numeroConta')
        data_inicial = request.form.get('dataInicial')
        data_final = request.form.get('dataFinal')
        situacao = request.form.get('situacao')
        tipo_data = request.form.get('tipoData')

        # Validação de campos obrigatórios
        if not numero_conta or not data_inicial or not data_final or not situacao or not tipo_data:
            return render_template('cobranca_bancaria/consultar_boletos_dda.html', erro="Todos os campos são obrigatórios.", resultados=None)

        # Construção do endpoint e parâmetros
        base_url = "https://sandbox.sicoob.com.br/sicoob/sandbox/cobranca-bancaria-pagamentos/v3/boletos"
        params = {
            "numeroConta": numero_conta,
            "dataInicial": data_inicial,
            "dataFinal": data_final,
            "situacao": situacao,
            "tipoData": tipo_data
        }

        headers = {
            "Authorization": "Bearer 1301865f-c6bc-38f3-9f49-666dbcfc59c3",  # Substitua pelo token real
            "client_id": "9b5e603e428cc477a2841e2683c92d21",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }

        # Requisição assíncrona à API
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            resultados = loop.run_until_complete(consultar_boletos_dda_async(base_url, headers, params))
        except Exception as e:
            return render_template('cobranca_bancaria/consultar_boletos_dda.html', erro=f"Erro ao acessar a API: {e}", resultados=None)

        return render_template('cobranca_bancaria/consultar_boletos_dda.html', erro=None, resultados=resultados)

    return render_template('cobranca_bancaria/consultar_boletos_dda.html', erro=None, resultados=None)

async def consultar_boletos_dda_async(url, headers, params):
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, params=params) as response:
            if response.status == 200:
                conteudo = await response.json()
                return conteudo  # Lista de boletos
            else:
                erro = await response.text()
                print(f"Erro {response.status}: {erro}")
                return {"erro": erro}

if __name__ == '__main__':
    app.run(debug=True)
