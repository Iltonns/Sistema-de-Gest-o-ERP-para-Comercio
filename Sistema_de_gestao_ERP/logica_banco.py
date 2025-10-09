# ==============================================================================
# 1. IMPORTS E CONFIGURAÇÃO
# ==============================================================================
import os
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import datetime
import re

# ===============================================================================
# Este módulo implementa toda a lógica de acesso ao banco de dados e manipulação
# dos dados do sistema ERP, incluindo autenticação, produtos, clientes, vendas,
# relatórios e estatísticas. Cada função está documentada para facilitar o uso
# e manutenção do sistema.
# ===============================================================================

# ==============================================================================
# 2. CLASSES DE MODELO (Representação de Dados) - CORRIGIDAS
# ==============================================================================
class User(UserMixin):
    """
    Modelo de Usuário para autenticação no Flask-Login.
    id: identificador único do usuário
    username: nome de login
    password_hash: hash da senha
    """
    def __init__(self, id, username, password_hash=None):
        self.id = id
        self.username = username
        self.password_hash = password_hash

    def get_id(self):
        """Retorna o ID do usuário como string (necessário para Flask-Login)."""
        return str(self.id)
    
    def verify_password(self, password):
        """Verifica se a senha fornecida corresponde ao hash armazenado."""
        from werkzeug.security import check_password_hash
        print(f"🔐 Verificando senha - Hash no banco: {self.password_hash}")
        print(f"🔐 Senha fornecida: {password}")
        if self.password_hash and check_password_hash(self.password_hash, password):
            print("✅ Senha válida!")
            return True
        else:
            print("❌ Senha inválida!")
            return False

class Produto:
    """
    Modelo de Produto para manipulação dos dados de produtos.
    id: identificador único
    nome: nome do produto
    preco: valor unitário
    quantidade: estoque disponível
    codigo_barras: código de barras (opcional)
    """
    def __init__(self, id, nome, preco, quantidade, codigo_barras=None):
        self.id = id
        self.nome = nome
        self.preco = preco
        self.quantidade = quantidade
        self.codigo_barras = codigo_barras
    
    def to_dict(self):
        """Retorna o objeto Produto como um dicionário para facilitar manipulação."""
        return {
            'id': self.id,
            'nome': self.nome,
            'preco': self.preco,
            'quantidade': self.quantidade,
            'codigo_barras': self.codigo_barras
        }

class Cliente:
    """
    Modelo de Cliente para manipulação dos dados de clientes.
    id: identificador único
    nome: nome do cliente
    telefone: telefone de contato
    email: e-mail
    cpf_cnpj: documento
    endereco: endereço
    """
    def __init__(self, id, nome, telefone=None, email=None, cpf_cnpj=None, endereco=None):
        self.id = id
        self.nome = nome
        self.telefone = telefone
        self.email = email
        self.cpf_cnpj = cpf_cnpj
        self.endereco = endereco

    def to_dict(self):
        """Retorna o objeto Cliente como um dicionário para facilitar manipulação."""
        return {
            'id': self.id,
            'nome': self.nome,
            'telefone': self.telefone,
            'email': self.email,
            'cpf_cnpj': self.cpf_cnpj,
            'endereco': self.endereco
        }

# ==============================================================================
# 3. CONEXÃO E SETUP DO BANCO DE DADOS - MODIFICADO PARA POSTGRESQL
# ==============================================================================
def get_db_connection():
    """
    Cria e retorna uma conexão com o banco de dados SQLite local.
    """
    try:
        conn = sqlite3.connect('loja.db')
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f"❌ Erro na conexão com o banco: {e}")
        return None

def setup_database():
    """
    Cria as tabelas necessárias no banco de dados caso não existam.
    Também cria o usuário admin padrão se não existir.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False
            
        cursor = conn.cursor()
        
        # Tabela Usuarios (para autenticação)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );
        """)

        # Tabela Produtos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                preco REAL NOT NULL,
                quantidade INTEGER NOT NULL,
                codigo_barras TEXT UNIQUE
            );
        """)

        # Tabela Clientes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                telefone TEXT,
                email TEXT,
                cpf_cnpj TEXT UNIQUE,
                endereco TEXT
            );
        """)

        # Tabela Vendas (Transações)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vendas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER,
                data_venda TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                total REAL NOT NULL,
                forma_pagamento TEXT NOT NULL,
                valor_pago REAL NOT NULL,
                troco REAL NOT NULL,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id)
            );
        """)

        # Tabela ItensVendidos (Detalhes da Venda)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS itens_vendidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                venda_id INTEGER NOT NULL,
                produto_id INTEGER NOT NULL,
                quantidade INTEGER NOT NULL,
                preco_unitario REAL NOT NULL,
                FOREIGN KEY (venda_id) REFERENCES vendas (id),
                FOREIGN KEY (produto_id) REFERENCES produtos (id)
            );
        """)

        # Tabela Produtos Pesáveis
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS produtos_pesaveis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                produto_id INTEGER NOT NULL,
                preco_por_kg REAL NOT NULL,
                codigo_personalizado TEXT UNIQUE,
                FOREIGN KEY (produto_id) REFERENCES produtos (id)
            );
        """)
        
        # Verificar se existe o usuário admin
        cursor.execute("SELECT id FROM usuarios WHERE username = 'admin'")
        if not cursor.fetchone():
            # Criar usuário admin padrão
            password_hash = generate_password_hash('admin123')
            cursor.execute(
                "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)",
                ('admin', password_hash)
            )
            print("✅ Usuário admin criado com senha: admin123")
        
        conn.commit()
        print("✅ Banco de dados SQLite configurado com sucesso.")
        return True
    except Exception as e:
        print(f"❌ Erro ao configurar o banco de dados: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close()

# ==============================================================================
# 4. FUNÇÕES DE AUTENTICAÇÃO (User) - CORRIGIDAS
# ==============================================================================
def add_user(username, password):
    """
    Adiciona um novo usuário ao banco de dados SQLite.
    Realiza validação, hash da senha e retorna status da operação.
    """
    if not username or not password:
        return False, "Nome de usuário e senha são obrigatórios."
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
        cursor = conn.cursor()
        # 1. HASH DA SENHA
        password_hash = generate_password_hash(password)
        # 2. Verifica se o usuário já existe
        cursor.execute("SELECT id FROM usuarios WHERE username = ?", (username,))
        if cursor.fetchone():
            return False, "Nome de usuário já existe."
        # 3. INSERÇÃO
        cursor.execute(
            "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)", 
            (username, password_hash)
        )
        conn.commit()
        new_id = cursor.lastrowid
        if new_id:
            return True, "Usuário cadastrado com sucesso!"
        else:
            return False, "Usuário cadastrado, mas ID não retornado corretamente."
    except Exception as e:
        print(f"❌ Erro ao adicionar usuário: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro interno ao cadastrar usuário. Detalhes: {str(e)}"
    finally:
        if conn:
            conn.close()

def get_user_by_username(username):
    """
    Busca usuário pelo nome de usuário.
    Retorna instância User ou None.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, password_hash FROM usuarios WHERE username = ?", (username,))
        user_data = cursor.fetchone()
        
        if user_data:
            print(f"✅ Usuário encontrado no banco: {user_data['username']}")
            print(f"🔑 Hash disponível: {user_data['password_hash'][:50]}...")
            
            # CORREÇÃO: Criar instância User com os dados corretos
            user = User(
                id=user_data['id'],
                username=user_data['username'],
                password_hash=user_data['password_hash']
            )
            return user
        else:
            print(f"❌ Usuário '{username}' não encontrado no banco")
            return None
            
    except Exception as e:
        print(f"❌ Erro ao buscar usuário por nome: {e}")
        return None
    finally:
        if conn:
            conn.close()

def get_user_by_id(user_id):
    """
    Busca usuário pelo ID.
    Retorna instância User ou None.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, password_hash FROM usuarios WHERE id = ?", (user_id,))
        user_data = cursor.fetchone()
        
        if user_data:
            print(f"✅ Usuário encontrado por ID: {user_data['username']}")
            
            # CORREÇÃO: Criar instância User com os dados corretos
            user = User(
                id=user_data['id'],
                username=user_data['username'],
                password_hash=user_data['password_hash']
            )
            return user
        else:
            print(f"⚠️ Usuário com ID {user_id} não encontrado")
            return None
            
    except Exception as e:
        print(f"❌ Erro ao buscar usuário por ID: {e}")
        return None
    finally:
        if conn:
            conn.close()

# ==============================================================================
# 5. FUNÇÕES DE VALIDAÇÃO - MANTIDAS
# ==============================================================================
def validar_preco(preco_str):
    """
    Valida se a string representa um preço válido.
    Retorna tupla (True, valor) ou (False, 0.0).
    """
    try:
        preco_float = float(str(preco_str).replace(',', '.'))
        if preco_float >= 0:
            return True, round(preco_float, 2)
        return False, 0.0
    except ValueError:
        return False, 0.0

def validar_quantidade(quantidade_str):
    """
    Valida se a string representa uma quantidade inteira válida.
    Retorna tupla (True, valor) ou (False, 0).
    """
    try:
        qtd_int = int(quantidade_str)
        if qtd_int >= 0:
            return True, qtd_int
        return False, 0
    except ValueError:
        return False, 0


# ==============================================================================
# 6. FUNÇÕES DE PRODUTOS - ADAPTADAS
# ==============================================================================
def adicionar_produto(nome, preco, quantidade, codigo_barras):
    """
    Adiciona um novo produto ao banco de dados.
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO produtos (nome, preco, quantidade, codigo_barras) VALUES (%s, %s, %s, %s)",
            (nome, preco, quantidade, codigo_barras if codigo_barras else None)
        )
        conn.commit()
        return True, "Produto adicionado com sucesso!"
    except Exception as e:
        print(f"❌ Erro ao adicionar produto: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao adicionar produto: {e}"
    finally:
        if conn:
            conn.close()

def atualizar_produto(id, nome, preco, quantidade, codigo_barras):
    """
    Atualiza os dados de um produto existente.
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE produtos SET nome=%s, preco=%s, quantidade=%s, codigo_barras=%s WHERE id=%s",
            (nome, preco, quantidade, codigo_barras if codigo_barras else None, id)
        )
        conn.commit()
        if cursor.rowcount > 0:
            return True, "Produto atualizado com sucesso."
        else:
            return False, "Produto não encontrado."
    except Exception as e:
        print(f"❌ Erro ao atualizar produto: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao atualizar produto: {e}"
    finally:
        if conn:
            conn.close()

def excluir_produto(id):
    """
    Exclui um produto do banco de dados.
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM produtos WHERE id=%s", (id,))
        conn.commit()
        
        if cursor.rowcount > 0:
            return True, "Produto excluído com sucesso."
        else:
            return False, "Produto não encontrado."
    except Exception as e:
        print(f"❌ Erro ao excluir produto: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao excluir produto: {e}"
    finally:
        if conn:
            conn.close()

def listar_produtos():
    """
    Lista todos os produtos cadastrados, incluindo se são pesáveis (por KG).
    Retorna lista de dicionários.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()
        # Inclui associação com produtos pesáveis para expor o flag `pesavel`
        cursor.execute(
            """
            SELECT 
                p.id, p.nome, p.preco, p.quantidade, p.codigo_barras,
                pp.produto_id AS pesavel_produto_id,
                pp.preco_por_kg AS preco_por_kg,
                pp.codigo_personalizado AS codigo_personalizado
            FROM produtos p
            LEFT JOIN produtos_pesaveis pp ON p.id = pp.produto_id
            ORDER BY p.nome ASC
            """
        )
        produtos_data = cursor.fetchall()
        
        produtos_lista = []
        for p in produtos_data:
            # Suporta tanto rows dict-like (PostgreSQL) quanto tuplas (SQLite)
            try:
                produto_dict = {
                    'id': p['id'],
                    'nome': p['nome'],
                    'preco': float(p['preco']),
                    'quantidade': p['quantidade'],
                    'codigo_barras': p['codigo_barras'],
                    # Pesável se houver registro correspondente em produtos_pesaveis
                    'pesavel': p.get('pesavel_produto_id') is not None,
                    'preco_por_kg': float(p['preco_por_kg']) if p.get('preco_por_kg') is not None else None,
                    'codigo_personalizado': p.get('codigo_personalizado')
                }
            except (TypeError, KeyError):
                produto_dict = {
                    'id': p[0],
                    'nome': p[1],
                    'preco': float(p[2]),
                    'quantidade': p[3],
                    'codigo_barras': p[4],
                    'pesavel': p[5] is not None,
                    'preco_por_kg': float(p[6]) if len(p) > 6 and p[6] is not None else None,
                    'codigo_personalizado': p[7] if len(p) > 7 else None
                }
            produtos_lista.append(produto_dict)
        return produtos_lista
    except Exception as e:
        print(f"❌ Erro ao listar produtos: {e}")
        return []
    finally:
        if conn:
            conn.close()

def buscar_produto_por_id(id):
    """
    Busca um produto pelo ID.
    Retorna dicionário ou None.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, preco, quantidade, codigo_barras FROM produtos WHERE id = %s", (id,))
        p = cursor.fetchone()
        
        if p:
            try:
                return {
                    'id': p['id'],
                    'nome': p['nome'],
                    'preco': float(p['preco']),
                    'quantidade': p['quantidade'],
                    'codigo_barras': p['codigo_barras']
                }
            except (TypeError, KeyError):
                return {
                    'id': p[0],
                    'nome': p[1],
                    'preco': float(p[2]),
                    'quantidade': p[3],
                    'codigo_barras': p[4]
                }
        return None
    except Exception as e:
        print(f"❌ Erro ao buscar produto por ID: {e}")
        return None
    finally:
        if conn:
            conn.close()

def buscar_produto_por_codigo(termo):
    """
    Busca produto por código de barras, código personalizado ou ID.
    Retorna dicionário ou None.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        
        # 1. Busca por Código de Barras
        cursor.execute("SELECT id, nome, preco, quantidade, codigo_barras FROM produtos WHERE codigo_barras = %s", (termo,))
        p = cursor.fetchone()
        
        if p:
            try:
                return {
                    'id': p['id'],
                    'nome': p['nome'],
                    'preco': float(p['preco']),
                    'quantidade': p['quantidade'],
                    'codigo_barras': p['codigo_barras'],
                    'pesavel': False
                }
            except (TypeError, KeyError):
                return {
                    'id': p[0],
                    'nome': p[1],
                    'preco': float(p[2]),
                    'quantidade': p[3],
                    'codigo_barras': p[4],
                    'pesavel': False
                }

        # 2. Busca por Código Personalizado (produto pesável)
        produto_pesavel = buscar_produto_pesavel_por_codigo(termo)
        if produto_pesavel:
            return produto_pesavel

        # 3. Busca por ID
        if termo.isdigit():
            cursor.execute("SELECT id, nome, preco, quantidade, codigo_barras FROM produtos WHERE id = %s", (int(termo),))
            p = cursor.fetchone()
            if p:
                try:
                    return {
                        'id': p['id'],
                        'nome': p['nome'],
                        'preco': float(p['preco']),
                        'quantidade': p['quantidade'],
                        'codigo_barras': p['codigo_barras'],
                        'pesavel': False
                    }
                except (TypeError, KeyError):
                    return {
                        'id': p[0],
                        'nome': p[1],
                        'preco': float(p[2]),
                        'quantidade': p[3],
                        'codigo_barras': p[4],
                        'pesavel': False
                    }
                
        return None
    except Exception as e:
        print(f"❌ Erro na busca de produto por código: {e}")
        return None
    finally:
        if conn:
            conn.close()

def buscar_produtos_por_nome(termo):
    """
    Busca produtos por nome parcial ou código de barras.
    Retorna lista de dicionários.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()
        
        termo_like = f'%{termo}%'
        cursor.execute("""
            SELECT * FROM produtos 
            WHERE nome ILIKE %s OR codigo_barras ILIKE %s
            ORDER BY nome ASC
        """, (termo_like, termo_like))
        
        produtos_data = cursor.fetchall()
        
        produtos_lista = []
        for p in produtos_data:
            try:
                produto_dict = {
                    'id': p['id'],
                    'nome': p['nome'],
                    'preco': float(p['preco']),
                    'quantidade': p['quantidade'],
                    'codigo_barras': p['codigo_barras']
                }
            except (TypeError, KeyError):
                produto_dict = {
                    'id': p[0],
                    'nome': p[1],
                    'preco': float(p[2]),
                    'quantidade': p[3],
                    'codigo_barras': p[4]
                }
            produtos_lista.append(produto_dict)
        return produtos_lista
    except Exception as e:
        print(f"❌ Erro na busca de produtos por nome: {e}")
        return []
    finally:
        if conn:
            conn.close()

# ==============================================================================
# 7. FUNÇÕES PARA PRODUTOS PESÁVEIS - ADAPTADAS
# ==============================================================================
def adicionar_produto_pesavel(produto_id, preco_por_kg, codigo_personalizado):
    """
    Adiciona um produto à lista de produtos pesáveis (vendidos por KG).
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."

        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO produtos_pesaveis (produto_id, preco_por_kg, codigo_personalizado) 
            VALUES (%s, %s, %s)
        """, (produto_id, preco_por_kg, codigo_personalizado))

        conn.commit()
        return True, "Produto pesável adicionado com sucesso."
    except Exception as e:
        print(f"❌ Erro ao adicionar produto pesável: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao adicionar produto pesável: {e}"
    finally:
        if conn:
            conn.close()

def buscar_produto_pesavel_por_codigo(codigo):
    """
    Busca produto pesável pelo código personalizado.
    Retorna dicionário ou None.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                pp.id AS pesavel_id,
                pp.produto_id AS produto_id,
                pp.preco_por_kg AS preco_por_kg,
                pp.codigo_personalizado AS codigo_personalizado,
                p.nome AS nome,
                p.quantidade AS quantidade
            FROM produtos_pesaveis pp
            JOIN produtos p ON pp.produto_id = p.id
            WHERE pp.codigo_personalizado = %s
        """, (codigo,))
        
        produto = cursor.fetchone()
        if produto:
            try:
                return {
                    'id': produto['produto_id'],
                    'nome': produto['nome'],
                    'preco_por_kg': float(produto['preco_por_kg']),
                    'codigo_personalizado': produto['codigo_personalizado'],
                    'quantidade': produto['quantidade'],
                    'pesavel': True
                }
            except (TypeError, KeyError):
                return {
                    'id': produto[1],
                    'nome': produto[4],
                    'preco_por_kg': float(produto[2]),
                    'codigo_personalizado': produto[3],
                    'quantidade': produto[5],
                    'pesavel': True
                }
        return None
    except Exception as e:
        print(f"❌ Erro ao buscar produto pesável: {e}")
        return None
    finally:
        if conn:
            conn.close()

def listar_produtos_pesaveis():
    """
    Lista todos os produtos pesáveis (vendidos por KG).
    Retorna lista de dicionários.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                pp.id AS id,
                pp.produto_id AS produto_id,
                pp.preco_por_kg AS preco_por_kg,
                pp.codigo_personalizado AS codigo_personalizado,
                p.nome AS nome,
                p.quantidade AS quantidade,
                p.preco AS preco
            FROM produtos_pesaveis pp
            JOIN produtos p ON pp.produto_id = p.id
            WHERE COALESCE(pp.preco_por_kg, 0) >= 0
            ORDER BY p.nome
            """
        )

        produtos = cursor.fetchall()
        produtos_lista = []
        for produto in produtos:
            try:
                produtos_lista.append({
                    'id': produto['id'],
                    'produto_id': produto['produto_id'],
                    'preco_por_kg': float(produto['preco_por_kg']),
                    'codigo_personalizado': produto['codigo_personalizado'],
                    'nome': produto['nome'],
                    'quantidade': produto['quantidade'],
                    'preco': float(produto['preco'])
                })
            except (TypeError, KeyError):
                produtos_lista.append({
                    'id': produto[0],
                    'produto_id': produto[1],
                    'preco_por_kg': float(produto[2]),
                    'codigo_personalizado': produto[3],
                    'nome': produto[4],
                    'quantidade': produto[5],
                    'preco': float(produto[6])
                })
        return produtos_lista
    except Exception as e:
        print(f"❌ Erro ao listar produtos pesáveis: {e}")
        return []
    finally:
        if conn:
            conn.close()

def listar_produtos_para_associar():
    """
    Lista produtos que ainda não são pesáveis (sem associação).
    Retorna lista de dicionários.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.nome, p.preco
            FROM produtos p
            LEFT JOIN produtos_pesaveis pp ON p.id = pp.produto_id
            WHERE pp.produto_id IS NULL
            ORDER BY p.nome
        """)
        produtos_data = cursor.fetchall()

        produtos = []
        for row in produtos_data:
            try:
                produto = {
                    'id': row['id'],
                    'nome': row['nome'],
                    'preco': float(row['preco'])
                }
            except (TypeError, KeyError):
                produto = {
                    'id': row[0],
                    'nome': row[1],
                    'preco': float(row[2])
                }
            produtos.append(produto)
        return produtos
    except Exception as e:
        print(f"❌ Erro ao listar produtos para associação: {e}")
        return []
    finally:
        if conn:
            conn.close()

def excluir_produto_pesavel(id_pesavel):
    """
    Remove a associação de produto pesável.
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        cursor.execute("DELETE FROM produtos_pesaveis WHERE id=%s", (id_pesavel,))
        conn.commit()
        if cursor.rowcount > 0:
            return True, "Produto pesável excluído com sucesso."
        return False, "Associação de produto pesável não encontrada."
    except Exception as e:
        print(f"❌ Erro ao excluir produto pesável: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao excluir produto pesável: {e}"
    finally:
        if conn:
            conn.close()

# ==============================================================================
# 8. FUNÇÕES DE CLIENTES - ADAPTADAS
# ==============================================================================
def listar_clientes():
    """
    Lista todos os clientes cadastrados.
    Retorna lista de dicionários.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM clientes ORDER BY nome ASC")
        clientes_data = cursor.fetchall()
        
        clientes_lista = []
        for c in clientes_data:
            clientes_lista.append({
                'id': c[0],
                'nome': c[1],
                'telefone': c[2],
                'email': c[3],
                'cpf_cnpj': c[4],
                'endereco': c[5]
            })
        return clientes_lista
    except Exception as e:
        print(f"❌ Erro ao listar clientes: {e}")
        return []
    finally:
        if conn:
            conn.close()

def buscar_cliente_por_id(id):
    """
    Busca um cliente pelo ID.
    Retorna dicionário ou None.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM clientes WHERE id = %s", (id,))
        c = cursor.fetchone()
        
        if c:
            return {
                'id': c[0],
                'nome': c[1],
                'telefone': c[2],
                'email': c[3],
                'cpf_cnpj': c[4],
                'endereco': c[5]
            }
        return None
    except Exception as e:
        print(f"❌ Erro ao buscar cliente por ID: {e}")
        return None
    finally:
        if conn:
            conn.close()

def adicionar_cliente(nome, telefone, email, cpf_cnpj, endereco):
    """
    Adiciona um novo cliente ao banco de dados.
    Realiza validação de CPF/CNPJ e retorna status.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        
        if cpf_cnpj:
            cursor.execute("SELECT id FROM clientes WHERE cpf_cnpj = %s", (cpf_cnpj,))
            if cursor.fetchone():
                return False, "CPF/CNPJ já cadastrado."

        cursor.execute(
            "INSERT INTO clientes (nome, telefone, email, cpf_cnpj, endereco) VALUES (%s, %s, %s, %s, %s)",
            (nome, telefone, email, cpf_cnpj, endereco)
        )
        conn.commit()
        return True, "Cliente adicionado com sucesso."
    except Exception as e:
        print(f"❌ Erro ao adicionar cliente: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao adicionar cliente: {e}"
    finally:
        if conn:
            conn.close()

def atualizar_cliente(id, nome, telefone, email, cpf_cnpj, endereco):
    """
    Atualiza os dados de um cliente existente.
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        
        if cpf_cnpj:
            cursor.execute("SELECT id FROM clientes WHERE cpf_cnpj = %s AND id != %s", (cpf_cnpj, id))
            if cursor.fetchone():
                return False, "CPF/CNPJ já cadastrado para outro cliente."
                
        cursor.execute(
            "UPDATE clientes SET nome=%s, telefone=%s, email=%s, cpf_cnpj=%s, endereco=%s WHERE id=%s",
            (nome, telefone, email, cpf_cnpj, endereco, id)
        )
        conn.commit()
        if cursor.rowcount > 0:
            return True, "Cliente atualizado com sucesso."
        else:
            return False, "Cliente não encontrado."
    except Exception as e:
        print(f"❌ Erro ao atualizar cliente: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao atualizar cliente: {e}"
    finally:
        if conn:
            conn.close()

def excluir_cliente(id):
    """
    Exclui um cliente do banco de dados.
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        cursor.execute("DELETE FROM clientes WHERE id=%s", (id,))
        conn.commit()
        
        if cursor.rowcount > 0:
            return True, "Cliente excluído com sucesso."
        else:
            return False, "Cliente não encontrado."
    except Exception as e:
        print(f"❌ Erro ao excluir cliente: {e}")
        if conn:
            conn.rollback()
        return False, f"Erro ao excluir cliente: {e}"
    finally:
        if conn:
            conn.close()

# ==============================================================================
# 9. FUNÇÕES DE VENDAS (PDV) - ADAPTADAS
# ==============================================================================
def registrar_venda_completa(cliente_id, itens_carrinho, total, forma_pagamento, valor_pago, troco):
    """
    Registra uma venda completa no banco de dados, incluindo itens vendidos e atualização de estoque.
    Retorna o ID da venda e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        
        query_venda = """
        INSERT INTO vendas (cliente_id, total, forma_pagamento, valor_pago, troco, data_venda)
        VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        RETURNING id
        """
        cursor.execute(query_venda, (cliente_id, total, forma_pagamento, valor_pago, troco))
        venda_row = cursor.fetchone()
        try:
            venda_id = venda_row['id']
        except (TypeError, KeyError):
            venda_id = venda_row[0]

        query_item = """
        INSERT INTO itens_vendidos (venda_id, produto_id, quantidade, preco_unitario)
        VALUES (%s, %s, %s, %s)
        """

        query_estoque = "UPDATE produtos SET quantidade = quantidade - %s WHERE id = %s"

        for item in itens_carrinho:
            produto_id = item.get('id')
            quantidade = item.get('quantidade', 1)
            preco_unitario = item.get('preco', 0)

            cursor.execute(query_item, (venda_id, produto_id, quantidade, preco_unitario))
            cursor.execute(query_estoque, (quantidade, produto_id))

        conn.commit()
        print(f"✅ Venda #{venda_id} registrada com sucesso!")
        return venda_id, "Venda registrada com sucesso."
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"❌ ERRO AO REGISTRAR VENDA: {e}")
        return None, f"Erro ao registrar venda: {str(e)}"
    finally:
        if conn:
            conn.close()

def excluir_venda(venda_id):
    """
    Exclui uma venda e restaura o estoque dos produtos vendidos.
    Retorna status e mensagem.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Erro de conexão com o banco."
            
        cursor = conn.cursor()
        
        cursor.execute("SELECT produto_id, quantidade FROM itens_vendidos WHERE venda_id = %s", (venda_id,))
        itens = cursor.fetchall()
        
        if not itens:
            cursor.execute("SELECT id FROM vendas WHERE id = %s", (venda_id,))
            if not cursor.fetchone():
                return False, "Venda não encontrada."

        for item in itens:
            cursor.execute("UPDATE produtos SET quantidade = quantidade + %s WHERE id = %s", (item[1], item[0]))

        cursor.execute("DELETE FROM itens_vendidos WHERE venda_id = %s", (venda_id,))
        cursor.execute("DELETE FROM vendas WHERE id = %s", (venda_id,))
        
        if cursor.rowcount == 0:
            conn.rollback()
            return False, "Venda não encontrada."

        conn.commit()
        return True, f"Venda #{venda_id} excluída e estoque restaurado com sucesso."
        
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"❌ ERRO ao excluir venda: {e}")
        return False, f"Erro durante a exclusão da venda: {e}"
    finally:
        if conn:
            conn.close()

def get_venda_detalhada_por_id(venda_id):
    """
    Retorna todos os detalhes de uma venda, incluindo itens vendidos e dados do cliente.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                v.id AS id,
                v.data_venda AS data_venda,
                v.total AS total,
                v.forma_pagamento AS forma_pagamento,
                v.valor_pago AS valor_pago,
                v.troco AS troco,
                c.nome AS cliente_nome
            FROM vendas v
            LEFT JOIN clientes c ON v.cliente_id = c.id
            WHERE v.id = %s
        """, (venda_id,))
        venda_data = cursor.fetchone()
        
        if not venda_data:
            return None

        try:
            venda = {
                'id': venda_data['id'],
                'data_venda': venda_data['data_venda'],
                'total': float(venda_data['total']),
                'forma_pagamento': venda_data['forma_pagamento'],
                'valor_pago': float(venda_data['valor_pago']),
                'troco': float(venda_data['troco']),
                'cliente_nome': venda_data['cliente_nome']
            }
        except (TypeError, KeyError):
            venda = {
                'id': venda_data[0],
                'data_venda': venda_data[1],
                'total': float(venda_data[2]),
                'forma_pagamento': venda_data[3],
                'valor_pago': float(venda_data[4]),
                'troco': float(venda_data[5]),
                'cliente_nome': venda_data[6]
            }
        
        cursor.execute("""
            SELECT 
                iv.quantidade AS quantidade,
                iv.preco_unitario AS preco_unitario, 
                p.nome AS produto_nome,
                p.codigo_barras AS codigo_barras
            FROM itens_vendidos iv
            JOIN produtos p ON iv.produto_id = p.id
            WHERE iv.venda_id = %s
        """, (venda_id,))
        
        itens_data = cursor.fetchall()
        venda['itens'] = []
        for item in itens_data:
            try:
                venda['itens'].append({
                    'quantidade': item['quantidade'],
                    'preco_unitario': float(item['preco_unitario']),
                    'produto_nome': item['produto_nome'],
                    'codigo_barras': item['codigo_barras']
                })
            except (TypeError, KeyError):
                venda['itens'].append({
                    'quantidade': item[0],
                    'preco_unitario': float(item[1]),
                    'produto_nome': item[2],
                    'codigo_barras': item[3]
                })
        
        return venda
        
    except Exception as e:
        print(f"❌ Erro ao buscar venda detalhada: {e}")
        return None
    finally:
        if conn:
            conn.close()

def get_vendas_por_periodo(data_inicio=None, data_fim=None):
    """
    Busca vendas realizadas em um determinado período.
    Retorna lista de vendas detalhadas.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()
        
        query = """
        SELECT 
            v.id AS id,
            v.data_venda AS data_venda,
            v.total AS total,
            v.forma_pagamento AS forma_pagamento,
            v.valor_pago AS valor_pago,
            v.troco AS troco,
            c.nome AS cliente_nome,
            c.id AS cliente_id,
            iv.produto_id AS produto_id,
            p.nome AS produto_nome,
            p.codigo_barras AS codigo_barras,
            iv.quantidade AS quantidade,
            iv.preco_unitario AS preco_unitario
        FROM vendas v
        LEFT JOIN clientes c ON v.cliente_id = c.id
        JOIN itens_vendidos iv ON v.id = iv.venda_id
        JOIN produtos p ON iv.produto_id = p.id
        WHERE 1=1
        """
        
        params = []
        
        if data_inicio:
            query += " AND DATE(v.data_venda) >= %s"
            params.append(data_inicio)
        
        if data_fim:
            query += " AND DATE(v.data_venda) <= %s"
            params.append(data_fim)
        
        query += " ORDER BY v.data_venda DESC, v.id DESC"
        
        cursor.execute(query, params)
        resultados = cursor.fetchall()
        
        vendas = []
        for row in resultados:
            try:
                vendas.append({
                    'id': row['id'],
                    'data_venda': row['data_venda'],
                    'total': float(row['total']),
                    'forma_pagamento': row['forma_pagamento'],
                    'valor_pago': float(row['valor_pago']),
                    'troco': float(row['troco']),
                    'cliente_nome': row['cliente_nome'],
                    'cliente_id': row['cliente_id'],
                    'produto_id': row['produto_id'],
                    'produto_nome': row['produto_nome'],
                    'codigo_barras': row['codigo_barras'],
                    'quantidade': row['quantidade'],
                    'preco_unitario': float(row['preco_unitario'])
                })
            except (TypeError, KeyError):
                vendas.append({
                    'id': row[0],
                    'data_venda': row[1],
                    'total': float(row[2]),
                    'forma_pagamento': row[3],
                    'valor_pago': float(row[4]),
                    'troco': float(row[5]),
                    'cliente_nome': row[6],
                    'cliente_id': row[7],
                    'produto_id': row[8],
                    'produto_nome': row[9],
                    'codigo_barras': row[10],
                    'quantidade': row[11],
                    'preco_unitario': float(row[12])
                })
        
        print(f"✅ {len(vendas)} vendas no período {data_inicio} a {data_fim}")
        return vendas
        
    except Exception as e:
        print(f"❌ Erro ao buscar vendas por período: {e}")
        return []
    finally:
        if conn:
            conn.close()

# ==============================================================================
# 10. FUNÇÕES DE RELATÓRIOS E ESTATÍSTICAS - ADAPTADAS
# ==============================================================================
def get_relatorio_vendas_detalhado():
    """
    Retorna o histórico detalhado de vendas, incluindo itens vendidos e dados do cliente.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                v.id AS id,
                v.data_venda AS data_venda,
                v.total AS total,
                v.forma_pagamento AS forma_pagamento,
                v.valor_pago AS valor_pago,
                v.troco AS troco,
                c.nome AS cliente_nome,
                iv.quantidade AS quantidade,
                iv.preco_unitario AS preco_unitario,
                p.nome AS produto_nome,
                p.codigo_barras AS codigo_barras,
                p.id AS produto_id
            FROM vendas v
            JOIN itens_vendidos iv ON v.id = iv.venda_id
            JOIN produtos p ON iv.produto_id = p.id
            LEFT JOIN clientes c ON v.cliente_id = c.id
            ORDER BY v.data_venda DESC, v.id DESC
        """)
        
        vendas_data = cursor.fetchall()
        
        vendas_lista = []
        for row in vendas_data:
            try:
                venda_item = {
                    'id': row['id'],
                    'data_venda': row['data_venda'],
                    'total': float(row['total']),
                    'forma_pagamento': row['forma_pagamento'],
                    'valor_pago': float(row['valor_pago']),
                    'troco': float(row['troco']),
                    'cliente_nome': row['cliente_nome'] or 'N/A',
                    'quantidade': row['quantidade'],
                    'preco_unitario': float(row['preco_unitario']),
                    'produto_nome': row['produto_nome'],
                    'codigo_barras': row['codigo_barras'],
                    'produto_id': row['produto_id']
                }
            except (TypeError, KeyError):
                venda_item = {
                    'id': row[0],
                    'data_venda': row[1],
                    'total': float(row[2]),
                    'forma_pagamento': row[3],
                    'valor_pago': float(row[4]),
                    'troco': float(row[5]),
                    'cliente_nome': row[6] or 'N/A',
                    'quantidade': row[7],
                    'preco_unitario': float(row[8]),
                    'produto_nome': row[9],
                    'codigo_barras': row[10],
                    'produto_id': row[11]
                }
            vendas_lista.append(venda_item)
            
        print(f"✅ Retornando {len(vendas_lista)} registros de vendas")
        return vendas_lista
        
    except Exception as e:
        print(f"❌ ERRO em get_relatorio_vendas_detalhado: {e}")
        return []
    finally:
        if conn:
            conn.close()

def get_estatisticas_gerais():
    """
    Coleta e retorna estatísticas gerais do sistema para o Dashboard.
    Inclui valores de estoque, total de produtos, clientes, vendas, transações, etc.
    """
    conn = None
    try:
        conn = get_db_connection()
        if not conn:
            return {
                'valor_estoque': 0.0, 'total_produtos': 0, 'total_clientes': 0,
                'total_vendas_valor': 0.0, 'total_transacoes': 0,
                'produtos_estoque_baixo': 0, 'total_itens_vendidos': 0
            }
            
        cursor = conn.cursor()

        cursor.execute("SELECT COALESCE(SUM(preco * quantidade), 0) AS valor_estoque FROM produtos")
        row = cursor.fetchone()
        try:
            valor_estoque = row['valor_estoque'] or 0
        except (TypeError, KeyError):
            valor_estoque = (row[0] if row else 0) or 0

        cursor.execute("SELECT COUNT(id) AS total_produtos FROM produtos")
        row = cursor.fetchone()
        try:
            total_produtos = row['total_produtos'] or 0
        except (TypeError, KeyError):
            total_produtos = (row[0] if row else 0) or 0

        cursor.execute("SELECT COUNT(id) AS total_clientes FROM clientes")
        row = cursor.fetchone()
        try:
            total_clientes = row['total_clientes'] or 0
        except (TypeError, KeyError):
            total_clientes = (row[0] if row else 0) or 0

        cursor.execute("SELECT COALESCE(SUM(total), 0) AS total_vendas_valor FROM vendas")
        row = cursor.fetchone()
        try:
            total_vendas_valor = row['total_vendas_valor'] or 0
        except (TypeError, KeyError):
            total_vendas_valor = (row[0] if row else 0) or 0

        cursor.execute("SELECT COUNT(id) AS total_transacoes FROM vendas")
        row = cursor.fetchone()
        try:
            total_transacoes = row['total_transacoes'] or 0
        except (TypeError, KeyError):
            total_transacoes = (row[0] if row else 0) or 0

        cursor.execute("SELECT COUNT(id) AS produtos_estoque_baixo FROM produtos WHERE quantidade <= 10")
        row = cursor.fetchone()
        try:
            produtos_estoque_baixo = row['produtos_estoque_baixo'] or 0
        except (TypeError, KeyError):
            produtos_estoque_baixo = (row[0] if row else 0) or 0

        cursor.execute("SELECT COALESCE(SUM(quantidade), 0) AS total_itens_vendidos FROM itens_vendidos")
        row = cursor.fetchone()
        try:
            total_itens_vendidos = row['total_itens_vendidos'] or 0
        except (TypeError, KeyError):
            total_itens_vendidos = (row[0] if row else 0) or 0
        
        return {
            'valor_estoque': round(float(valor_estoque), 2),
            'total_produtos': total_produtos,
            'total_clientes': total_clientes,
            'total_vendas_valor': round(float(total_vendas_valor), 2),
            'total_transacoes': total_transacoes,
            'produtos_estoque_baixo': produtos_estoque_baixo,
            'total_itens_vendidos': total_itens_vendidos,
        }
        
    except Exception as e:
        print(f"❌ Erro ao obter estatísticas gerais: {e}")
        return {
            'valor_estoque': 0.0, 'total_produtos': 0, 'total_clientes': 0,
            'total_vendas_valor': 0.0, 'total_transacoes': 0,
            'produtos_estoque_baixo': 0, 'total_itens_vendidos': 0
        }
    finally:
        if conn:
            conn.close()

# ==============================================================================
# 11. BLOCO DE EXECUÇÃO
# ==============================================================================
if __name__ == '__main__':
    if setup_database():
        print("✅ Banco de dados PostgreSQL configurado com sucesso!")
    else:
        print("❌ Erro na configuração do banco de dados.")