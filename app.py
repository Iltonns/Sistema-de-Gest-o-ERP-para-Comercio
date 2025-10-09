"""
Sistema de Gestão ERP para Comércio
-----------------------------------
Este arquivo implementa a aplicação principal Flask, incluindo rotas, autenticação,
operações de produtos, clientes, vendas, relatórios, uploads e exportações.
Cada função e rota está documentada para facilitar o entendimento e manutenção.
"""
# ===============================================================================
# 1. IMPORTS
# ===============================================================================
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime
try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None  # Python < 3.9 fallback
from werkzeug.security import check_password_hash
import re
import os
import io
# import pandas as pd # Temporariamente desabilitado para deploy
import copy
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
import sys
import platform
from Sistema_de_gestao_ERP import logica_banco as db
# O módulo 'db' centraliza toda a lógica de acesso ao banco de dados e operações do sistema.

def inicializar_admin():
    """
    Tenta criar o usuário 'admin' se ele não existir no banco de dados.
    Utilizado na inicialização da aplicação para garantir acesso administrativo.
    """
    try:
        db.setup_database() # Garante que as tabelas existem
        admin_user = db.get_user_by_username('admin')
        if not admin_user:
            sucesso, mensagem = db.add_user('admin', 'admin123')

            if sucesso:
                print("✅ [POSTGRES] Usuário 'admin' criado com sucesso!")
            else:
                print(f"❌ [POSTGRES] Falha ao criar 'admin': {mensagem}")
        else:
            print(f"✅ [POSTGRES] Usuário 'admin' já existe (ID: {admin_user.id}).")
    except Exception as e:
        print(f"❌ [POSTGRES] Erro na inicialização do admin: {e}")

# Adiciona o caminho para importar o módulo local
sys.path.append(os.path.join(os.path.dirname(__file__), 'Sistema de Gestao ERP'))
try:
    
    print("✅ Módulo logica_banco importado com sucesso!")
except ImportError as e:
    print(f"❌ Erro ao importar módulo logica_banco: {e}")
    # Fallback para evitar que a aplicação quebre
    class DummyDB:
        def setup_database(self): 
            print("⚠️  Usando banco de dados dummy")
            return True
        def get_user_by_id(self, id): return None
        def get_user_by_username(self, username): return None
        def add_user(self, username, password): return True, "Usuário criado (modo dummy)"
        def listar_produtos(self): return []
        def get_estatisticas_gerais(self): return {}
        def get_relatorio_vendas_detalhado(self): return []
        def listar_clientes(self): return []
        def buscar_produto_por_id(self, id): return None
        def adicionar_produto(self, *args): return True, "Produto adicionado (modo dummy)"
        def atualizar_produto(self, *args): return True, "Produto atualizado (modo dummy)"
        def excluir_produto(self, id): return True, "Produto excluído (modo dummy)"
        def buscar_produto_por_codigo(self, codigo): return None
        def buscar_produtos_por_nome(self, nome): return []
        def listar_produtos_pesaveis(self): return []
        def listar_produtos_para_associar(self): return []
        def adicionar_produto_pesavel(self, *args): return True, "Produto pesável adicionado (modo dummy)"
        def excluir_produto_pesavel(self, id): return True, "Produto pesável excluído (modo dummy)"
        def buscar_produto_pesavel_por_id(self, id): return None
        def atualizar_produto_pesavel(self, *args): return True, "Produto pesável atualizado (modo dummy)"
        def adicionar_cliente(self, *args): return True, "Cliente adicionado (modo dummy)"
        def buscar_cliente_por_id(self, id): return None
        def atualizar_cliente(self, *args): return True, "Cliente atualizado (modo dummy)"
        def excluir_cliente(self, id): return True, "Cliente excluído (modo dummy)"
        def registrar_venda_completa(self, *args): return 1, "Venda registrada (modo dummy)"
        def get_venda_detalhada_por_id(self, id): return None
        def excluir_venda(self, id): return True, "Venda excluída (modo dummy)"
        def get_vendas_por_periodo(self, *args): return []
        def validar_preco(self, preco): 
            try: return True, float(preco)
            except: return False, 0
        def validar_quantidade(self, qtd):
            try: return True, int(qtd)
            except: return False, 0
    db = DummyDB()

# ==============================================================================
# 2. CONFIGURAÇÃO INICIAL
# ==============================================================================
app = Flask(__name__)
# Chave secreta para sessões Flask
app.secret_key = os.environ.get('SECRET_KEY', 'sua_chave_secreta_super_segura_aqui_2024')

# Configuração do Flask-Login (DEVE VIR ANTES das rotas)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' 
login_manager.login_message = "Por favor, faça login para acessar esta página."
login_manager.login_message_category = "warning"
# Configuração do Flask-Login para autenticação de usuários

# ==============================================================================
# 3. FUNÇÕES ESSENCIAIS DO FLASK-LOGIN
# ==============================================================================
@login_manager.user_loader
def load_user(user_id):
    """
    Função de callback do Flask-Login para carregar o usuário a partir do ID.
    """
    try:
        user = db.get_user_by_id(int(user_id))
        if user:
            print(f"✅ Usuário carregado: {user.username}")
        else:
            print("⚠️  Usuário não encontrado")
        return user
    except (ValueError, TypeError, Exception) as e:
        print(f"❌ Erro ao carregar usuário: {e}")
        return None

# ==============================================================================
# Funções auxiliares de Data/Hora (Fuso de Brasília)
# ==============================================================================
def now_brasilia():
    """
    Retorna a data/hora atual no fuso de Brasília (America/Sao_Paulo).
    Utilizado para exibir datas corretas no sistema.
    """
    try:
        if ZoneInfo is not None:
            return datetime.now(ZoneInfo("America/Sao_Paulo"))
    except Exception:
        pass
    # Fallback sem timezone se ZoneInfo não estiver disponível
    return datetime.now()

# ==============================================================================
# 4. FUNÇÕES AUXILIARES DE SEGURANÇA E VALIDAÇÃO
# ==============================================================================
def sanitizar_input(texto):
    """
    Remove caracteres perigosos e tags HTML de entradas do usuário.
    """
    if not texto: return ""
    texto = re.sub(r'<[^>]*>', '', texto)
    return texto.strip()

def validar_email(email):
    """
    Valida o formato de e-mail usando expressão regular.
    """
    if not email: return True
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

# ==============================================================================
# 5. ROTAS DE AUTENTICAÇÃO
# ==============================================================================
@app.route('/logout')
@login_required
def logout():
    """
    Realiza o logout do usuário autenticado e limpa a sessão.
    """
    username = current_user.username
    logout_user()
    session.clear()
    flash(f'Até logo, {username}! Você foi desconectado com sucesso.', 'info')
    return redirect(url_for('login'))

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    """
    Rota para cadastro de novos usuários no sistema.
    """
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        try:
            username = sanitizar_input(request.form.get('username', ''))
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            
            if password != confirm_password:
                flash('As senhas não coincidem.', 'danger')
                return render_template('cadastro.html')
                
            sucesso, mensagem = db.add_user(username, password)
            
            if sucesso:
                flash('Usuário criado com sucesso! Por favor, faça login.', 'success')
                return redirect(url_for('login'))
            else:
                flash(mensagem, 'danger')
        except Exception as e:
            print(f"Erro durante o cadastro: {e}")
            flash('Erro durante o cadastro. Tente novamente.', 'danger')
    
    return render_template('cadastro.html')

# ==============================================================================
# 6. ROTAS PRINCIPAIS
# ==============================================================================
@app.route('/')
def index():
    """
    Página inicial do sistema. Redireciona para login ou dashboard conforme autenticação.
    """
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


# app.py - CORRIGIDO, na função login()
@app.route('/entrar', methods=['GET', 'POST'])
def login():
    """
    Rota de login do sistema. Processa autenticação do usuário.
    """
    if current_user.is_authenticated:
        flash('Você já está logado!', 'info')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        try:
            username = sanitizar_input(request.form.get('username', ''))
            password = request.form.get('password', '')
            
            # Tenta login normal com banco de dados (PostgreSQL)
            usuario = db.get_user_by_username(username)
            if usuario and hasattr(usuario, 'verify_password') and usuario.verify_password(password):
                login_user(usuario)
                session['usuario_nome'] = usuario.username
                flash(f'Bem-vindo, {usuario.username}!', 'success')
                next_page = request.args.get('next')
                return redirect(next_page or url_for('dashboard'))
            else:
                # Mensagem mais limpa, sem menção ao admin de demonstração
                flash('Usuário ou senha inválidos. Por favor, tente novamente.', 'danger')
        except Exception as e:
            print(f"Erro durante o login: {e}")
            flash('Erro durante o login. Tente novamente.', 'danger')
    
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    """
    Rota principal do dashboard. Exibe estatísticas e produtos recentes.
    """
    try:
        estatisticas = db.get_estatisticas_gerais()
        produtos_recentes = db.listar_produtos()[:5]
        
        return render_template('dashboard.html', 
                             estatisticas=estatisticas,
                             produtos_recentes=produtos_recentes,
                             now=now_brasilia())
    except Exception as e:
        print(f"Erro ao carregar dashboard: {e}")
        flash("Erro ao carregar dashboard.", "danger")
        return render_template("dashboard.html", now=datetime.now())
    
# ==============================================================================
# ROTAS DE UPLOAD - SOLUÇÃO COMPLETA
# ==============================================================================

@app.route('/upload', methods=['GET'])
@login_required
def upload_page():
    """
    Página de upload de arquivos (GET).
    """
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Upload de Arquivo - Sistema de Gestao ERP</title>
        <style>
            body { 
                font-family: Arial, sans-serif; 
                max-width: 600px; 
                margin: 50px auto; 
                padding: 20px; 
            }
            .upload-form { 
                border: 2px dashed #007bff; 
                padding: 30px; 
                text-align: center; 
                border-radius: 10px;
            }
            .btn { 
                background: #007bff; 
                color: white; 
                padding: 10px 20px; 
                border: none; 
                border-radius: 5px; 
                cursor: pointer; 
            }
            .alert {
                padding: 10px;
                margin: 10px 0;
                border-radius: 5px;
            }
            .alert-success { background: #d4edda; color: #155724; }
            .alert-danger { background: #f8d7da; color: #721c24; }
        </style>
    </head>
    <body>
        <h1>📤 Upload de Arquivos</h1>
        
        <div class="upload-form">
            <form method="post" action="/upload-post" enctype="multipart/form-data">
                <h3>Selecione um arquivo para upload</h3>
                <input type="file" name="file" required style="margin: 20px 0;">
                <br>
                <button type="submit" class="btn">Enviar Arquivo</button>
            </form>
        </div>
        
        <div style="margin-top: 30px;">
            <a href="/dashboard">← Voltar para o Dashboard</a>
        </div>
    </body>
    </html>
    '''

@app.route('/upload-post', methods=['POST'])
@login_required
def upload_file_post():
    """
    Processa upload de arquivos enviados pelo usuário (POST).
    """
    try:
        # Verificar se o arquivo foi enviado
        if 'file' not in request.files:
            return "Nenhum arquivo enviado", 400
        
        file = request.files['file']
        
        # Se o usuário não selecionou arquivo
        if file.filename == '':
            return "Nenhum arquivo selecionado", 400
        
        # Processar o arquivo
        if file and file.filename:
            filename = file.filename
            file_content = file.read()
            
            # Salvar o arquivo
            upload_folder = 'uploads'
            os.makedirs(upload_folder, exist_ok=True)
            file_path = os.path.join(upload_folder, filename)
            file.seek(0)  # Voltar ao início do arquivo
            file.save(file_path)
            
            return f'''
            <html>
            <body>
                <div style="max-width: 600px; margin: 50px auto; padding: 20px; text-align: center;">
                    <h2 style="color: green;">✅ Upload Concluído!</h2>
                    <p>Arquivo "<strong>{filename}</strong>" enviado com sucesso!</p>
                    <p>Tamanho: {len(file_content)} bytes</p>
                    <div style="margin-top: 30px;">
                        <a href="/upload" style="background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                            Fazer Novo Upload
                        </a>
                        <a href="/dashboard" style="margin-left: 10px; padding: 10px 20px; text-decoration: none; border-radius: 5px; border: 1px solid #007bff;">
                            Voltar ao Dashboard
                        </a>
                    </div>
                </div>
            </body>
            </html>
            '''
        else:
            return "Arquivo inválido", 400
            
    except Exception as e:
        print(f"Erro ao processar upload: {e}")
        return f"Erro interno do servidor: {str(e)}", 500

@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    """
    Rota POST alternativa para /upload. Redireciona para upload_file_post.
    """
    return redirect(url_for('upload_file_post'))

# ==============================================================================
# 8. ROTA DE RELATÓRIOS
# ==============================================================================
@app.route('/relatorios')
@login_required
def relatorios():
    """
    Página principal de relatórios do sistema. Exibe estatísticas e movimentações.
    """
    try:
        # Dados básicos
        estoque = db.listar_produtos()
        vendas = db.get_relatorio_vendas_detalhado()
        
        # Calcular estatísticas
        total_produtos = len(estoque)
        produtos_sem_estoque = len([p for p in estoque if p.get('quantidade', 0) <= 0])
        produtos_estoque_baixo = len([p for p in estoque if 0 < p.get('quantidade', 0) <= 5])
        
        # Calcular valor total do estoque
        valor_estoque = sum(p.get('preco', 0) * p.get('quantidade', 0) for p in estoque)
        
        # Calcular estatísticas de vendas
        total_vendas_valor = 0
        vendas_agrupadas = {}
        for venda in vendas:
            venda_id = venda.get('id')
            if venda_id and venda_id not in vendas_agrupadas:
                vendas_agrupadas[venda_id] = venda.get('total', 0)
        
        total_vendas_valor = sum(vendas_agrupadas.values())
        total_transacoes = len(vendas_agrupadas)
        total_itens_vendidos = sum(venda.get('quantidade', 0) for venda in vendas)
        
        # Movimentações (simuladas a partir das vendas)
        movimentacoes = []
        for venda in vendas[:50]:  # Limitar para performance
            if venda.get('produto_nome'):
                movimentacoes.append({
                    'produto_nome': venda.get('produto_nome'),
                    'quantidade': venda.get('quantidade', 0),
                    'data_venda': venda.get('data_venda'),
                    'tipo': 'saida'
                })
        
        estatisticas = {
            'total_produtos': total_produtos,
            'produtos_sem_estoque': produtos_sem_estoque,
            'produtos_estoque_baixo': produtos_estoque_baixo,
            'valor_estoque': valor_estoque,
            'total_vendas_valor': total_vendas_valor,
            'total_transacoes': total_transacoes,
            'total_itens_vendidos': total_itens_vendidos
        }
        
        return render_template('relatorios.html',
                            estoque=estoque,
                            vendas=vendas,
                            movimentacoes=movimentacoes,
                            estatisticas=estatisticas,
                            produtos_sem_estoque=produtos_sem_estoque,
                            hoje=now_brasilia().strftime('%Y-%m-%d'))
                            
    except Exception as e:
        print(f"Erro ao carregar relatórios: {e}")
        import traceback
        traceback.print_exc()
        return render_template('relatorios.html',
                            estoque=[],
                            vendas=[],
                            movimentacoes=[],
                            estatisticas={
                                'total_produtos': 0, 
                                'produtos_estoque_baixo': 0, 
                                'valor_estoque': 0.0,
                                'total_vendas_valor': 0.0,
                                'total_transacoes': 0,
                                'total_itens_vendidos': 0
                            },
                            produtos_sem_estoque=0,
                            hoje=now_brasilia().strftime('%Y-%m-%d'))

@app.route('/relatorios/filtrar', methods=['POST'])
@login_required
def filtrar_relatorios():
    """
    Rota para filtrar relatórios por data e tipo via AJAX/POST.
    """
    try:
        data = request.get_json()
        data_inicio = data.get('data_inicio')
        data_fim = data.get('data_fim')
        tipo_relatorio = data.get('tipo_relatorio', 'completo')
        
        print(f"DEBUG FILTRO: {data_inicio} até {data_fim}, tipo: {tipo_relatorio}")
        
        # Validar datas
        if data_inicio and data_fim and data_inicio > data_fim:
            return jsonify({
                'success': False,
                'error': 'Data início não pode ser maior que data fim'
            }), 400
        
        # Obter dados do banco
        estoque_filtrado = db.listar_produtos()
        
        # Buscar vendas com filtro de data
        vendas_filtradas = []
        if data_inicio and data_fim:
            try:
                vendas_filtradas = db.get_vendas_por_periodo(data_inicio, data_fim)
            except Exception as e:
                print(f"Erro ao buscar vendas por período: {e}")
                vendas_filtradas = []
        else:
            # Se não há filtro de data, buscar todas as vendas
            try:
                vendas_filtradas = db.get_relatorio_vendas_detalhado()
            except Exception as e:
                print(f"Erro ao buscar todas as vendas: {e}")
                vendas_filtradas = []
        
        # Aplicar filtro por tipo de relatório
        if tipo_relatorio == 'estoque':
            vendas_filtradas = []
        elif tipo_relatorio == 'vendas':
            # Manter apenas vendas (já está assim)
            pass
        elif tipo_relatorio == 'movimentacoes':
            # Para movimentações, podemos manter um subconjunto
            pass
        
        # Recalcular estatísticas com tratamento de erro
        try:
            total_produtos = len(estoque_filtrado)
            produtos_sem_estoque = len([p for p in estoque_filtrado if p.get('quantidade', 0) <= 0])
            produtos_estoque_baixo = len([p for p in estoque_filtrado if 0 < p.get('quantidade', 0) <= 5])
            valor_estoque = sum(p.get('preco', 0) * p.get('quantidade', 0) for p in estoque_filtrado)
            
            # Calcular estatísticas de vendas
            total_vendas_valor = 0
            vendas_agrupadas = {}
            for venda in vendas_filtradas:
                venda_id = venda.get('id')
                if venda_id and venda_id not in vendas_agrupadas:
                    vendas_agrupadas[venda_id] = float(venda.get('total', 0))
            
            total_vendas_valor = sum(vendas_agrupadas.values())
            total_transacoes = len(vendas_agrupadas)
            total_itens_vendidos = sum(venda.get('quantidade', 0) for venda in vendas_filtradas)
            
        except Exception as e:
            print(f"Erro ao calcular estatísticas: {e}")
            total_produtos = 0
            produtos_sem_estoque = 0
            produtos_estoque_baixo = 0
            valor_estoque = 0
            total_vendas_valor = 0
            total_transacoes = 0
            total_itens_vendidos = 0
        
        # Preparar movimentações
        movimentacoes_filtradas = []
        try:
            for venda in vendas_filtradas[:100]:
                if venda.get('produto_nome'):
                    movimentacoes_filtradas.append({
                        'produto_nome': venda.get('produto_nome'),
                        'quantidade': venda.get('quantidade', 0),
                        'data_venda': venda.get('data_venda'),
                        'venda_id': venda.get('id'),
                        'tipo': 'saida'
                    })
        except Exception as e:
            print(f"Erro ao preparar movimentações: {e}")
        
        estatisticas = {
            'total_produtos': total_produtos,
            'produtos_sem_estoque': produtos_sem_estoque,
            'produtos_estoque_baixo': produtos_estoque_baixo,
            'valor_estoque': valor_estoque,
            'total_vendas_valor': total_vendas_valor,
            'total_transacoes': total_transacoes,
            'total_itens_vendidos': total_itens_vendidos
        }
        
        print(f"DEBUG: Retornando {len(estoque_filtrado)} produtos, {len(vendas_filtradas)} vendas")
        
        return jsonify({
            'success': True,
            'estoque': estoque_filtrado,
            'vendas': vendas_filtradas,
            'movimentacoes': movimentacoes_filtradas,
            'estatisticas': estatisticas,
            'produtos_sem_estoque': produtos_sem_estoque
        })
        
    except Exception as e:
        print(f"ERRO CRÍTICO AO FILTRAR RELATÓRIOS: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Erro interno do servidor: {str(e)}'
        }), 500

# ==============================================================================
# 9. ROTAS DE PRODUTOS E BUSCA
# ==============================================================================
@app.route('/produtos')
@login_required
def produtos():
    """
    Página de listagem de produtos cadastrados.
    """
    try:
        lista_produtos = db.listar_produtos()
        
        # Calcular estatísticas para o template
        total_produtos = len(lista_produtos)
        produtos_com_estoque = len([p for p in lista_produtos if p.get('quantidade', 0) > 0])
        produtos_estoque_baixo = len([p for p in lista_produtos if 0 < p.get('quantidade', 0) <= 5])
        produtos_sem_estoque = len([p for p in lista_produtos if p.get('quantidade', 0) == 0])
        
        # Calcular valor total do estoque
        valor_total_estoque = sum(p.get('preco', 0) * p.get('quantidade', 0) for p in lista_produtos)
        
        # Contar produtos recentes (últimos 7 dias)
        produtos_recentes_count = len([p for p in lista_produtos 
                                     if p.get('data_criacao') 
                                     and (datetime.now() - p.get('data_criacao')).days <= 7])
        
        return render_template('produtos.html', 
                             produtos=lista_produtos,
                             produtos_com_estoque=produtos_com_estoque,
                             produtos_estoque_baixo=produtos_estoque_baixo,
                             produtos_sem_estoque=produtos_sem_estoque,
                             valor_total_estoque=valor_total_estoque,
                             produtos_recentes_count=produtos_recentes_count)
                             
    except Exception as e:
        print(f"Erro ao carregar produtos: {e}")
        return render_template('produtos.html', 
                             produtos=[],
                             produtos_com_estoque=0,
                             produtos_estoque_baixo=0,
                             produtos_sem_estoque=0,
                             valor_total_estoque=0,
                             produtos_recentes_count=0)

@app.route('/produtos/adicionar', methods=['GET', 'POST'])
@login_required
def adicionar_produto():
    """
    Rota para adicionar novo produto ao sistema.
    """
    if request.method == 'POST':
        try:
            nome = sanitizar_input(request.form.get('nome', ''))
            preco = request.form.get('preco', '')
            quantidade = request.form.get('quantidade', '')
            codigo_barras = sanitizar_input(request.form.get('codigo_barras', ''))
            
            preco_valido, preco_float = db.validar_preco(preco)
            qtd_valida, qtd_int = db.validar_quantidade(quantidade)
            
            if not nome or len(nome) < 2:
                flash('Nome do produto deve ter pelo menos 2 caracteres.', 'danger')
                return render_template('produto_formulario.html', titulo="Adicionar Produto", produto=None)
            if not preco_valido:
                flash('Preço inválido ou menor que zero.', 'danger')
                return render_template('produto_formulario.html', titulo="Adicionar Produto", produto=None)
            if not qtd_valida:
                flash('Quantidade inválida.', 'danger')
                return render_template('produto_formulario.html', titulo="Adicionar Produto", produto=None)

            sucesso, mensagem = db.adicionar_produto(nome, preco_float, qtd_int, codigo_barras)
            
            if sucesso:
                flash('Produto adicionado com sucesso!', 'success')
                return redirect(url_for('produtos'))
            else:
                flash(mensagem, 'danger')
        except Exception as e:
            print(f"Erro ao adicionar produto: {e}")
            flash('Erro ao adicionar produto. Tente novamente.', 'danger')

    return render_template('produto_formulario.html', titulo="Adicionar Produto", produto=None)

@app.route('/produtos/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_produto(id):
    """
    Rota para editar dados de um produto existente.
    """
    produto_existente = db.buscar_produto_por_id(id)
    if not produto_existente:
        flash('Produto não encontrado.', 'danger')
        return redirect(url_for('produtos'))

    if request.method == 'POST':
        try:
            nome = sanitizar_input(request.form.get('nome', ''))
            preco = request.form.get('preco', '')
            quantidade = request.form.get('quantidade', '')
            codigo_barras = sanitizar_input(request.form.get('codigo_barras', ''))
            
            preco_valido, preco_float = db.validar_preco(preco)
            qtd_valida, qtd_int = db.validar_quantidade(quantidade)
            
            if not nome or len(nome) < 2:
                flash('Nome do produto deve ter pelo menos 2 caracteres.', 'danger')
                return render_template('produto_formulario.html', titulo="Editar Produto", produto=produto_existente)
            if not preco_valido:
                flash('Preço inválido ou menor que zero.', 'danger')
                return render_template('produto_formulario.html', titulo="Editar Produto", produto=produto_existente)
            if not qtd_valida:
                flash('Quantidade inválida.', 'danger')
                return render_template('produto_formulario.html', titulo="Editar Produto", produto=produto_existente)

            sucesso, mensagem = db.atualizar_produto(id, nome, preco_float, qtd_int, codigo_barras)
            
            if sucesso:
                flash('Produto atualizado com sucesso!', 'success')
                return redirect(url_for('produtos'))
            else:
                flash(mensagem, 'danger')
        except Exception as e:
            print(f"Erro ao atualizar produto: {e}")
            flash('Erro ao atualizar produto. Tente novamente.', 'danger')

    return render_template('produto_formulario.html', titulo="Editar Produto", produto=produto_existente)

@app.route('/produtos/excluir/<int:id>', methods=['POST'])
@login_required
def excluir_produto(id):
    """
    Rota para excluir produto do sistema.
    """
    try:
        sucesso, mensagem = db.excluir_produto(id)
        
        if sucesso:
            flash('Produto excluído com sucesso!', 'success')
        else:
            flash(mensagem, 'danger')
            
    except Exception as e:
        print(f"Erro ao excluir produto: {e}")
        flash('Erro ao excluir produto.', 'danger')
    
    return redirect(url_for('produtos'))

@app.route('/buscar_produto_estoque', methods=['POST'])
@login_required
def buscar_produto_estoque():
    """
    Rota para busca de produtos no estoque via AJAX/POST.
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'message': 'Dados inválidos'})
        
        termo = sanitizar_input(data.get('codigo', ''))
        
        produto_exato = db.buscar_produto_por_codigo(termo)
        
        if produto_exato:
            return jsonify({
                'success': True,
                'produto': produto_exato
            })
        else:
            return jsonify({'success': False, 'message': 'Produto não encontrado'})
            
    except Exception as e:
        print(f"Erro na busca de produto no estoque: {e}")
        return jsonify({'success': False, 'message': 'Erro interno do servidor'})

@app.route('/buscar_produto_caixa', methods=['POST'])
@login_required
def buscar_produto_caixa():
    """
    Rota para busca de produto no caixa (PDV).
    """
    try:
        codigo = request.form.get('codigo')
        if not codigo:
            return jsonify({'erro': 'Código do produto não informado.'}), 400

        produto = db.buscar_produto_por_codigo(codigo)
        if not produto:
            return jsonify({'erro': 'Produto não encontrado.'}), 404

        return jsonify({'produto': produto})
    except Exception as e:
        print(f"Erro ao buscar produto no caixa: {e}")
        return jsonify({'erro': 'Erro interno ao buscar produto.'}), 500

@app.route('/caixa/buscar_auto', methods=['POST'])
@login_required
def buscar_produto_caixa_auto():
    """
    Rota para busca automática de produtos no caixa via AJAX/POST.
    """
    try:
        dados = request.get_json() 
        if not dados:
            return jsonify({'success': False, 'message': 'Dados inválidos'})

        termo = sanitizar_input(dados.get('codigo', ''))
        
        # 1. Tenta busca por código de barras, personalizado ou ID
        produto_exato = db.buscar_produto_por_codigo(termo) 
        
        if produto_exato:
            return jsonify({
                'success': True,
                'produto': produto_exato,
                'pesavel': produto_exato.get('pesavel', False),
                'adicionar_carrinho': not produto_exato.get('pesavel', False)
            })
        
        # 2. Se não encontrou exato, tenta busca por nome
        produtos_encontrados = db.buscar_produtos_por_nome(termo)
        if produtos_encontrados:
             return jsonify({
                'success': True, 
                'produtos': produtos_encontrados,
                'message': f'{len(produtos_encontrados)} produtos encontrados'
            })
            
        return jsonify({'success': False, 'message': 'Produto não encontrado'})
        
    except Exception as e:
        print(f"Erro na busca automática: {e}")
        return jsonify({'success': False, 'message': 'Erro interno na busca'}), 500

# ==============================================================================
# 10. ROTAS DE PRODUTOS PESÁVEIS
# ==============================================================================
@app.route('/produtos_pesaveis')
@login_required
def produtos_pesaveis():
    """
    Página de produtos pesáveis (vendidos por KG).
    """
    produtos = db.listar_produtos_pesaveis()

    if produtos:
        preco_medio_kg = sum(p['preco_por_kg'] for p in produtos) / len(produtos)
    else:
        preco_medio_kg = 0.0

    produtos_ativos = sum(1 for p in produtos if p.get('ativo', True))
    produtos_recentes = sum(
        1 for p in produtos
        if p.get('data_criacao') and (datetime.now() - p['data_criacao']).days <= 30
    )

    return render_template(
        'produtos_pesaveis.html',
        produtos=produtos,
        preco_medio_kg=preco_medio_kg,
        produtos_ativos=produtos_ativos,
        produtos_recentes=produtos_recentes
    )

@app.route('/produtos_pesaveis/adicionar', methods=['GET', 'POST'])
@login_required
def adicionar_produto_pesavel():
    """
    Rota para adicionar produto pesável ao sistema.
    """
    if request.method == 'POST':
        try:
            produto_id = request.form.get('produto_id')
            codigo_personalizado = request.form.get('codigo_personalizado')

            produto_base = db.buscar_produto_por_id(produto_id)
            if not produto_base:
                flash("Erro: Produto base não encontrado.", 'danger')
                return redirect(url_for('adicionar_produto_pesavel'))
            
            preco_por_kg = produto_base['preco']
            
            sucesso, mensagem = db.adicionar_produto_pesavel(produto_id, preco_por_kg, codigo_personalizado)
            
            if sucesso:
                flash(mensagem, 'success')
                return redirect(url_for('produtos_pesaveis'))
            else:
                flash(mensagem, 'danger')
        except Exception as e:
            print(f"Erro ao adicionar produto pesável: {e}")
            flash('Erro interno ao processar a associação.', 'danger')
            
        produtos_base = db.listar_produtos_para_associar()
        return render_template('produto_pesavel_formulario.html', produtos_base=produtos_base)
    
    produtos_base = db.listar_produtos_para_associar()
    return render_template('produto_pesavel_formulario.html', produtos_base=produtos_base)

@app.route('/produtos_pesaveis/excluir/<int:id>', methods=['POST'])
@login_required
def excluir_produto_pesavel(id):
    """
    Rota para excluir produto pesável do sistema.
    """
    sucesso, mensagem = db.excluir_produto_pesavel(id)
    if sucesso:
        flash(mensagem, 'success')
    else:
        flash(mensagem, 'danger')
    return redirect(url_for('produtos_pesaveis'))

@app.route('/produtos_pesaveis/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_produto_pesavel(id):
    """
    Rota para editar dados de produto pesável.
    """
    produto_pesavel = db.buscar_produto_pesavel_por_id(id)
    if not produto_pesavel:
        flash('Produto pesável não encontrado.', 'danger')
        return redirect(url_for('produtos_pesaveis'))

    if request.method == 'POST':
        try:
            preco_por_kg = request.form.get('preco_por_kg')
            codigo_personalizado = request.form.get('codigo_personalizado')

            sucesso, mensagem = db.atualizar_produto_pesavel(id, preco_por_kg, codigo_personalizado)
            if sucesso:
                flash('Produto pesável atualizado com sucesso!', 'success')
                return redirect(url_for('produtos_pesaveis'))
            else:
                flash(mensagem, 'danger')
        except Exception as e:
            print(f"Erro ao editar produto pesável: {e}")
            flash('Erro ao editar produto pesável.', 'danger')

    return render_template('produto_pesavel_formulario.html', produto_pesavel=produto_pesavel)

# ==============================================================================
# 11. ROTAS DE CLIENTES
# ==============================================================================
@app.route('/clientes')
@login_required
def clientes():
    """
    Página de listagem de clientes cadastrados.
    """
    try:
        lista_clientes = db.listar_clientes()
        return render_template('clientes.html', clientes=lista_clientes)
    except Exception as e:
        print(f"Erro ao carregar clientes: {e}")
        flash('Erro ao carregar clientes.', 'danger')
        return render_template('clientes.html', clientes=[])

@app.route('/clientes/adicionar', methods=['GET', 'POST'])
@login_required
def adicionar_cliente():
    """
    Rota para adicionar novo cliente ao sistema.
    """
    if request.method == 'POST':
        try:
            nome = sanitizar_input(request.form.get('nome', ''))
            telefone = sanitizar_input(request.form.get('telefone', ''))
            email = sanitizar_input(request.form.get('email', ''))
            cpf_cnpj = sanitizar_input(request.form.get('cpf_cnpj', ''))
            endereco = sanitizar_input(request.form.get('endereco', ''))
            
            if not nome or len(nome) < 2:
                flash('Nome do cliente deve ter pelo menos 2 caracteres.', 'danger')
                return render_template('cliente_formulario.html', titulo="Adicionar Cliente", cliente=None)
                
            if email and not validar_email(email):
                flash('Email inválido.', 'danger')
                return render_template('cliente_formulario.html', titulo="Adicionar Cliente", cliente=None)

            sucesso, mensagem = db.adicionar_cliente(nome, telefone, email, cpf_cnpj, endereco)
            
            if sucesso:
                flash('Cliente adicionado com sucesso!', 'success')
                return redirect(url_for('clientes'))
            else:
                flash(mensagem, 'danger')
        except Exception as e:
            print(f"Erro ao adicionar cliente: {e}")
            flash('Erro ao adicionar cliente. Tente novamente.', 'danger')

    return render_template('cliente_formulario.html', titulo="Adicionar Cliente", cliente=None)

@app.route('/clientes/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_cliente(id):
    """
    Rota para editar dados de um cliente existente.
    """
    cliente_existente = db.buscar_cliente_por_id(id)
    if not cliente_existente:
        flash('Cliente não encontrado.', 'danger')
        return redirect(url_for('clientes'))

    if request.method == 'POST':
        try:
            nome = sanitizar_input(request.form.get('nome', ''))
            telefone = sanitizar_input(request.form.get('telefone', ''))
            email = sanitizar_input(request.form.get('email', ''))
            cpf_cnpj = sanitizar_input(request.form.get('cpf_cnpj', ''))
            endereco = sanitizar_input(request.form.get('endereco', ''))
            
            if not nome or len(nome) < 2:
                flash('Nome do cliente deve ter pelo menos 2 caracteres.', 'danger')
                return render_template('cliente_formulario.html', titulo="Editar Cliente", cliente=cliente_existente)
                
            if email and not validar_email(email):
                flash('Email inválido.', 'danger')
                return render_template('cliente_formulario.html', titulo="Editar Cliente", cliente=cliente_existente)

            sucesso, mensagem = db.atualizar_cliente(id, nome, telefone, email, cpf_cnpj, endereco)
            
            if sucesso:
                flash('Cliente atualizado com sucesso!', 'success')
                return redirect(url_for('clientes'))
            else:
                flash(mensagem, 'danger')
        except Exception as e:
            print(f"Erro ao atualizar cliente: {e}")
            flash('Erro ao atualizar cliente. Tente novamente.', 'danger')

    return render_template('cliente_formulario.html', titulo="Editar Cliente", cliente=cliente_existente)

@app.route('/clientes/excluir/<int:id>', methods=['POST'])
@login_required
def excluir_cliente(id):
    """
    Rota para excluir cliente do sistema.
    """
    try:
        sucesso, mensagem = db.excluir_cliente(id)
        
        if sucesso:
            flash('Cliente excluído com sucesso!', 'success')
        else:
            flash(mensagem, 'danger')
            
    except Exception as e:
        print(f"Erro ao excluir cliente: {e}")
        flash('Erro ao excluir cliente.', 'danger')
    
    return redirect(url_for('clientes'))

# ==============================================================================
# 12. ROTAS DE VENDAS E CAIXA
# ==============================================================================
@app.route('/vendas')
@login_required
def vendas():
    """
    Página de histórico de vendas realizadas.
    """
    try:
        vendas_historico = db.get_relatorio_vendas_detalhado()
        clientes = db.listar_clientes()
        
        print(f"DEBUG: {len(vendas_historico)} vendas recuperadas do DB.")
        
        historico_copia = copy.deepcopy(vendas_historico)
        vendas_historico_filtrado = [
            item for item in historico_copia 
            if isinstance(item, dict) and item.get('id') is not None
        ]
        
        total_vendas_valor = 0.0
        vendas_agrupadas_para_calculo = {}

        for venda_item in vendas_historico_filtrado:
            venda_id = venda_item.get('id')
            if venda_id not in vendas_agrupadas_para_calculo:
                vendas_agrupadas_para_calculo[venda_id] = venda_item.get('total', 0.0)

        total_vendas_valor = sum(vendas_agrupadas_para_calculo.values())

        return render_template('vendas.html', 
                             vendas=vendas_historico,
                             clientes=clientes,
                             total_vendas_valor=total_vendas_valor)
                             
    except Exception as e:
        print(f"ERRO AO CARREGAR HISTÓRICO DE VENDAS: {e}")
        import traceback
        traceback.print_exc()
        try:
             clientes = db.listar_clientes()
        except:
             clientes = []
             
        return render_template('vendas.html', vendas=[], clientes=clientes, total_vendas_valor=0.0)

@app.route('/caixa')
@login_required
def caixa():
    """
    Página do PDV (Ponto de Venda) para registrar vendas.
    """
    try:
        produtos_disponiveis = db.listar_produtos()
        clientes_cadastrados = db.listar_clientes()
        
        produtos_com_estoque = [p for p in produtos_disponiveis if p.get('quantidade', 0) > 0]
        
        print(f"DEBUG CAIXA: {len(produtos_com_estoque)} produtos com estoque carregados")
        
        return render_template('caixa.html', 
                             produtos=produtos_com_estoque, 
                             clientes=clientes_cadastrados)
    except Exception as e:
        print(f"Erro ao carregar caixa: {e}")
        flash('Erro ao carregar caixa.', 'danger')
        return render_template('caixa.html', produtos=[], clientes=[])

@app.route('/caixa/finalizar', methods=['POST'])
@login_required
def finalizar_venda():
    """
    Rota para finalizar venda no caixa (PDV).
    """
    dados = request.get_json()
    if not dados:
        return jsonify({'success': False, 'mensagem': 'Dados não recebidos!'}), 400

    cliente_id = dados.get('cliente_id')
    itens_carrinho = dados.get('itens')
    total_venda = dados.get('total')
    forma_pagamento = dados.get('forma_pagamento')
    valor_pago = dados.get('valor_pago')
    troco = dados.get('troco')

    if not itens_carrinho or total_venda is None or forma_pagamento is None:
        return jsonify({'success': False, 'mensagem': 'Campos obrigatórios faltando!'}), 400

    venda_id, mensagem = db.registrar_venda_completa(
        cliente_id=cliente_id,
        itens_carrinho=itens_carrinho,
        total=total_venda,
        forma_pagamento=forma_pagamento,
        valor_pago=valor_pago,
        troco=troco
    )

    if venda_id:
        return jsonify({'success': True, 'mensagem': mensagem, 'venda_id': venda_id})
    else:
        return jsonify({'success': False, 'mensagem': mensagem}), 500

@app.route('/debug/vendas-detalhado')
@login_required
def debug_vendas_detalhado():
    """
    Rota de debug para mostrar detalhes das vendas.
    """
    try:
        vendas = db.get_relatorio_vendas_detalhado()
        
        analise = {
            'total_registros': len(vendas),
            'primeiros_3_registros': vendas[:3] if vendas else [],
            'tipos_de_dados': [type(v) for v in vendas[:5]],
            'campos_do_primeiro': list(vendas[0].keys()) if vendas else []
        }
        
        return jsonify(analise)
        
    except Exception as e:
        print(f"Erro no debug de vendas: {e}")
        return jsonify({'error': str(e)}), 500    

@app.route('/vendas/excluir/<int:venda_id>', methods=['POST'])
@login_required
def excluir_venda(venda_id):
    """
    Rota para excluir venda do sistema.
    """
    try:
        sucesso, mensagem = db.excluir_venda(venda_id)
        
        if sucesso:
            flash(mensagem, 'success')
        else:
            flash(f"Falha ao excluir venda: {mensagem}", 'danger')
        
        return redirect(url_for('vendas'))
    except Exception as e:
        print(f"Erro ao excluir venda: {e}")
        flash(f'Erro interno ao excluir venda: {e}', 'danger')
        return redirect(url_for('vendas'))

@app.route('/api/detalhes_venda/<int:venda_id>')
@login_required
def api_detalhes_venda(venda_id):
    """
    API para retornar detalhes de uma venda específica.
    """
    try:
        detalhes = db.get_venda_detalhada_por_id(venda_id)
        if detalhes:
            return jsonify(detalhes)
        else:
            return jsonify({'erro': 'Venda não encontrada'}), 404
    except Exception as e:
        print(f"Erro na API de detalhes de venda: {e}")
        return jsonify({'erro': 'Erro interno do servidor'}), 500
    
@app.route('/vendas_filtradas', methods=['POST'])
@login_required
def vendas_filtradas():
    """
    Rota para filtrar vendas por data e cliente via AJAX/POST.
    """
    try:
        data_inicio = request.json.get('data_inicio')
        data_fim = request.json.get('data_fim')
        cliente_id = request.json.get('cliente_id')

        todas_vendas = db.get_relatorio_vendas_detalhado()
        
        vendas_filtradas = []
        for venda in todas_vendas:
            data_venda = venda.get('data_venda', '')
            if data_inicio and data_venda:
                if data_venda.split(' ')[0] < data_inicio:
                    continue
            if data_fim and data_venda:
                if data_venda.split(' ')[0] > data_fim:
                    continue
            
            if cliente_id and str(cliente_id) != '':
                venda_cliente_id = venda.get('cliente_id')
                if venda_cliente_id and str(venda_cliente_id) != str(cliente_id):
                    continue
            
            vendas_filtradas.append(venda)

        vendas_agrupadas = {}
        for venda in vendas_filtradas:
            venda_id = venda.get('id')
            if venda_id not in vendas_agrupadas:
                vendas_agrupadas[venda_id] = venda.get('total', 0.0)
        
        total_vendas_valor = sum(vendas_agrupadas.values())

        return jsonify({
            'success': True,
            'vendas': vendas_filtradas,
            'total_vendas_valor': total_vendas_valor,
            'total_registros': len(vendas_filtradas)
        })
    except Exception as e:
        print(f"Erro ao filtrar vendas: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'vendas': [],
            'total_vendas_valor': 0,
            'total_registros': 0
        }), 500

@app.route('/recibo/<int:venda_id>')
@login_required
def recibo(venda_id):
    """
    Gera PDF de recibo para uma venda específica.
    """
    venda = db.get_venda_detalhada_por_id(venda_id)
    if not venda:
        flash("Venda não encontrada para gerar recibo.", 'danger')
        return redirect(url_for('vendas'))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("RECIBO DE VENDA", styles['Title']))
    elements.append(Paragraph(f"Venda #**{venda_id}** | Data: **{venda['data_venda']}**", styles['Normal']))
    elements.append(Paragraph(f"Cliente: **{venda['cliente_nome'] or 'Cliente Avulso'}**", styles['Normal']))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Itens Vendidos:", styles['Heading2']))
    data = [['Produto', 'Qtd', 'Preço Unit.', 'Subtotal']]
    total_recalculado = 0
    for item in venda['itens']:
        subtotal = item['quantidade'] * item['preco_unitario']
        data.append([
            item['produto_nome'],
            str(item['quantidade']),
            f"R$ {item['preco_unitario']:.2f}",
            f"R$ {subtotal:.2f}"
        ])
        total_recalculado += subtotal
    
    data.append([Paragraph('**TOTAL DA VENDA**', styles['Heading4']), '', '', Paragraph(f'**R$ {total_recalculado:.2f}**', styles['Heading4'])])

    table = Table(data, colWidths=[200, 50, 100, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, -1), (-1, -1), colors.yellow),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(table)
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Resumo do Pagamento:", styles['Heading3']))
    elements.append(Paragraph(f"Forma de Pagamento: **{venda['forma_pagamento']}**", styles['Normal']))
    if venda.get('forma_pagamento') == 'Dinheiro':
        elements.append(Paragraph(f"Valor Recebido: **R$ {venda['valor_pago']:.2f}**", styles['Normal']))
        elements.append(Paragraph(f"Troco: **R$ {venda['troco']:.2f}**", styles['Normal']))

    doc.build(elements)
    buffer.seek(0)
    
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'recibo_venda_{venda_id}.pdf'
    )

# ==============================================================================

# 12.1 IMPRESSÃO DIRETA (Windows - 58mm)
# ==============================================================================

def _formatar_linha(texto_esquerda, texto_direita, largura=32):
    """
    Formata uma linha com alinhamento à esquerda/direita para largura fixa.
    Utilizado na impressão de recibos em impressoras térmicas.
    """
    esq = str(texto_esquerda)
    dir_ = str(texto_direita)
    max_esq = max(0, largura - len(dir_) - 1)
    esq = esq[:max_esq]
    return f"{esq}{' ' * (largura - len(esq) - len(dir_))}{dir_}\n"

def _gerar_recibo_texto(venda):
    """
    Gera recibo em texto simples para impressoras térmicas 58mm (ESC/POS).
    """
    largura = 32  # caracteres por linha típico em 58mm
    linhas = []
    linhas.append("MERCADINHO KAIROS".center(largura) + "\n")
    linhas.append("CNPJ: --".center(largura) + "\n")
    linhas.append("-" * largura + "\n")
    linhas.append(_formatar_linha(f"VENDA #{venda['id']}", venda['data_venda']))
    if venda.get('cliente_nome'):
        linhas.append(_formatar_linha("Cliente:", venda['cliente_nome'][:16]))
    linhas.append("-" * largura + "\n")
    linhas.append("ITEM                QTD  VALOR\n")
    linhas.append("-" * largura + "\n")
    for item in venda['itens']:
        nome = (item['produto_nome'] or '')[:16]
        qtd = str(item['quantidade'])
        valor = f"R$ {float(item['preco_unitario'])*float(item['quantidade']):.2f}"
        linhas.append(_formatar_linha(nome, ""))
        linhas.append(_formatar_linha(f" x{qtd} @ R$ {float(item['preco_unitario']):.2f}", valor))
    linhas.append("-" * largura + "\n")
    linhas.append(_formatar_linha("TOTAL:", f"R$ {float(venda['total']):.2f}"))
    linhas.append(_formatar_linha("Pagamento:", venda['forma_pagamento']))
    if venda.get('forma_pagamento') == 'Dinheiro' or venda.get('forma_pagamento') == 'dinheiro':
        linhas.append(_formatar_linha("Recebido:", f"R$ {float(venda.get('valor_pago', 0)):.2f}"))
        linhas.append(_formatar_linha("Troco:", f"R$ {float(venda.get('troco', 0)):.2f}"))
    linhas.append("\n" + "Obrigado e volte sempre!".center(largura) + "\n\n\n")
    return ''.join(linhas)

def _imprimir_windows(texto, printer_name=None):
    """
    Envia texto RAW para a impressora padrão (Windows).
    Utilizado para impressão direta de recibos.
    """
    try:
        import win32print
        import win32ui
    except Exception:
        return False, 'Biblioteca pywin32 não disponível. Instale pywin32.'

    try:
        if not printer_name:
            printer_name = win32print.GetDefaultPrinter()
        handle = win32print.OpenPrinter(printer_name)
        try:
            job = win32print.StartDocPrinter(handle, 1, ("Recibo Mercadinho Kairos", None, "RAW"))
            win32print.StartPagePrinter(handle)
            # Garantir codificação adequada
            win32print.WritePrinter(handle, texto.encode('cp437', errors='replace'))
            win32print.EndPagePrinter(handle)
            win32print.EndDocPrinter(handle)
        finally:
            win32print.ClosePrinter(handle)
        return True, f'Imprimido em {printer_name}'
    except Exception as e:
        return False, f'Falha ao imprimir: {e}'


@app.route('/recibo/imprimir/<int:venda_id>', methods=['POST'])
@login_required
def imprimir_recibo_direto(venda_id):
    """
    Imprime o recibo diretamente na impressora térmica (Windows).
    """
    if platform.system().lower() != 'windows':
        return jsonify({'success': False, 'mensagem': 'Impressão direta disponível apenas no Windows.'}), 400

    venda = db.get_venda_detalhada_por_id(venda_id)
    if not venda:
        return jsonify({'success': False, 'mensagem': 'Venda não encontrada.'}), 404

    recibo_txt = _gerar_recibo_texto(venda)
    printer = request.args.get('printer')
    ok, msg = _imprimir_windows(recibo_txt, printer)
    return jsonify({'success': ok, 'mensagem': msg})

# ==============================================================================
# 13. ROTAS DE EXPORTAÇÃO (COMENTADAS TEMPORARIAMENTE)
# ==============================================================================
@app.route('/exportar_excel')
@login_required
def exportar_excel():
    """
    Exporta lista de produtos em CSV (compatível com Excel).
    """
    try:
        produtos = db.listar_produtos()
        import csv
        from io import StringIO
        si = StringIO()
        writer = csv.writer(si, delimiter=';')
        writer.writerow(['ID', 'Nome', 'Preço', 'Quantidade', 'Código de Barras'])
        for p in produtos:
            writer.writerow([
                p.get('id'),
                p.get('nome'),
                f"{float(p.get('preco', 0)):.2f}",
                p.get('quantidade'),
                p.get('codigo_barras') or ''
            ])
        output = si.getvalue().encode('utf-8-sig')
        return send_file(
            io.BytesIO(output),
            mimetype='text/csv; charset=utf-8',
            as_attachment=True,
            download_name=f'produtos_{now_brasilia().strftime("%Y%m%d_%H%M")}.csv'
        )
    except Exception as e:
        print(f"Erro ao exportar CSV: {e}")
        flash('Erro ao exportar CSV.', 'danger')
        return redirect(url_for('produtos'))

@app.route('/exportar_pdf')
@login_required
def exportar_pdf():
    """
    Exporta lista de produtos em PDF simples.
    """
    try:
        produtos = db.listar_produtos()
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        elements.append(Paragraph('Relatório de Produtos', styles['Title']))
        elements.append(Paragraph(now_brasilia().strftime('%d/%m/%Y %H:%M'), styles['Normal']))
        elements.append(Spacer(1, 12))
        data = [['ID', 'Nome', 'Preço', 'Quantidade', 'Código de Barras']]
        for p in produtos:
            data.append([
                p.get('id'),
                p.get('nome'),
                f"R$ {float(p.get('preco', 0)):.2f}",
                p.get('quantidade'),
                p.get('codigo_barras') or ''
            ])
        table = Table(data, colWidths=[50, 220, 100, 80, 120])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (1, 1), (1, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10)
        ]))
        elements.append(table)
        doc.build(elements)
        buffer.seek(0)
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'produtos_{now_brasilia().strftime("%Y%m%d_%H%M")}.pdf'
        )
    except Exception as e:
        print(f"Erro ao exportar PDF: {e}")
        flash('Erro ao exportar PDF.', 'danger')
        return redirect(url_for('produtos'))

# ==============================================================================
# 14. CONFIGURAÇÃO PARA RENDER
# ==============================================================================
@app.context_processor
def inject_template_vars():
    """
    Injeta variáveis globais em todos os templates renderizados.
    """
    return {
        'current_year': datetime.now().year,
        'current_user': current_user
    }

# ==============================================================================
# 15. INICIALIZAÇÃO E EXECUÇÃO
# ==============================================================================
def setup_app():
    """
    Configura a aplicação Flask e inicializa o banco de dados.
    """
    try:
        if hasattr(db, 'setup_database'):
            if db.setup_database():
                print("✅ Banco de dados configurado com sucesso!")
            else:
                print("❌ Erro ao configurar banco de dados!")
    except Exception as e:
        print(f"⚠️  Aviso na configuração do banco: {e}")

# Configura a app quando importada
setup_app()

# Para o Render
def create_app():
    """
    Factory para criar a aplicação Flask (usado em deploys como Render).
    """
    return app

@app.route('/debug-routes')
def debug_routes():
    """
    Rota de debug para mostrar todas as rotas disponíveis na aplicação.
    """
    routes = []
    for rule in app.url_map.iter_rules():
        if 'debug' not in rule.rule:  # Filtra para não poluir
            routes.append({
                'endpoint': rule.endpoint,
                'methods': list(rule.methods),
                'path': rule.rule
            })
    
    # Ordena por path
    routes.sort(key=lambda x: x['path'])
    
    html = "<h1>Rotas Disponíveis</h1><table border='1'><tr><th>Path</th><th>Métodos</th><th>Endpoint</th></tr>"
    for route in routes:
        html += f"<tr><td>{route['path']}</td><td>{', '.join(route['methods'])}</td><td>{route['endpoint']}</td></tr>"
    html += "</table>"
    
    return html

@app.route('/debug-todos-usuarios')
def debug_todos_usuarios():
    """
    Rota de debug para mostrar todos os usuários cadastrados no banco.
    """
    try:
        # Tenta buscar o usuário admin diretamente
        admin_user = db.get_user_by_username('admin')
        
        # Tenta listar todos os usuários se o método existir
        todos_usuarios = []
        if hasattr(db, 'listar_usuarios'):
            try:
                todos_usuarios = db.listar_usuarios()
            except:
                todos_usuarios = ['Método listar_usuarios não funciona']
        
        return jsonify({
            'admin_user_existe': admin_user is not None,
            'admin_user_details': {
                'id': getattr(admin_user, 'id', None),
                'username': getattr(admin_user, 'username', None)
            } if admin_user else None,
            'total_usuarios': len(todos_usuarios) if isinstance(todos_usuarios, list) else 0,
            'todos_usuarios': todos_usuarios if isinstance(todos_usuarios, list) else str(todos_usuarios)
        })
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/criar-admin-manual')
def criar_admin_manual():
    """
    Rota de debug para criar usuário admin manualmente.
    """
    from werkzeug.security import generate_password_hash
    
    try:
        # Verifica se já existe
        admin_user = db.get_user_by_username('admin')
        if admin_user:
            return f"✅ Usuário admin já existe (ID: {admin_user.id})", 200 # <-- Retorna String e código de sucesso
        
        # Tenta o método add_user normal
        sucesso, mensagem = db.add_user('admin', 'admin123')
        
        if sucesso:
            return f"✅ Usuário admin criado com sucesso. Mensagem: {mensagem}", 201
        else:
            # Erro de banco ou regra de negócio
            return f"❌ Falha ao criar admin: {mensagem}", 500 
            
    except Exception as e:
        # Erro de runtime
        return f"❌ ERRO CRÍTICO: {str(e)}", 500

    
@app.route('/debug-banco')
def debug_banco():
    """
    Rota de debug para mostrar estrutura e métodos do banco de dados.
    """
    try:
        info = {
            'tipo_banco': 'PostgreSQL',
            'modulo_db': type(db).__name__
        }
        
        # Testa métodos básicos
        metodos_disponiveis = [method for method in dir(db) if not method.startswith('_')]
        info['metodos_disponiveis'] = metodos_disponiveis
        
        # Testa conexão com produtos (que geralmente funciona)
        try:
            produtos = db.listar_produtos()
            info['produtos_count'] = len(produtos) if produtos else 0
        except Exception as e:
            info['produtos_error'] = str(e)
            
        # Testa se consegue buscar usuário
        try:
            usuario_test = db.get_user_by_username('teste')
            info['busca_usuario_funciona'] = usuario_test is None  # Deve retornar None se não existe
        except Exception as e:
            info['busca_usuario_error'] = str(e)
            
        return jsonify(info)
        
    except Exception as e:
        return jsonify({'error': str(e)})
    
        
# ==============================================================================
# 16.ROTA DE DEBUG - ADICIONE ISSO
# ==============================================================================

@app.route('/debug-usuario')
def debug_usuario():
    """
    Rota de debug para mostrar informações do sistema de usuários.
    """
    from flask_login import current_user
    
    info = {
        'current_user': str(current_user),
        'is_authenticated': current_user.is_authenticated,
        'user_id': getattr(current_user, 'id', 'None'),
        'username': getattr(current_user, 'username', 'None'),
        'session_keys': list(session.keys()) if session else []
    }
    
    # Teste de busca de usuário
    try:
        admin_user = db.get_user_by_username('admin')
        info['admin_user_exists'] = admin_user is not None
        if admin_user:
            info['admin_user'] = {
                'id': admin_user.id,
                'username': admin_user.username,
                'has_password_method': hasattr(admin_user, 'verify_password')
            }
    except Exception as e:
        info['admin_user_error'] = str(e)
    
    # Teste de todos os usuários
    try:
        # Se existir um método para listar usuários
        if hasattr(db, 'listar_usuarios'):
            todos_usuarios = db.listar_usuarios()
            info['total_usuarios'] = len(todos_usuarios) if todos_usuarios else 0
        else:
            info['total_usuarios'] = 'Método não disponível'
    except Exception as e:
        info['usuarios_error'] = str(e)
    
    return jsonify(info)

@app.route('/criar-admin')
def criar_admin():
    """
    Rota de debug para criar usuário admin temporário.
    """
    try:
        # Verifica se já existe
        admin_user = db.get_user_by_username('admin')
        if not admin_user:
            sucesso, mensagem = db.add_user('admin', 'admin123')
            return f"✅ Usuário admin criado: {mensagem}"
        else:
            return f"✅ Usuário admin já existe (ID: {admin_user.id})"
    except Exception as e:
        return f"❌ Erro: {str(e)}"
    
# Para desenvolvimento local
if __name__ == '__main__':
    app.run(debug=True)
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('DEBUG', 'False').lower() == 'true'
    inicializar_admin()
    app.run(host='0.0.0.0', port=port, debug=debug_mode)