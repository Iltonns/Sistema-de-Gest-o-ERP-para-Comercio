# Sistema de Gestão ERP completo
##⚠️ Esta é uma versão adaptada para demonstração

##🔒 O projeto original contém implementações específicas do cliente

O Sistema de Gestão ERP para Comércio é uma aplicação web desenvolvida em Python com Flask, projetada para gerenciar as operações de um pequeno comércio ou mercadinho (PDV, Estoque, Clientes e Relatórios).

# 🛠 Processo de Desenvolvimento

## Este projeto foi desenvolvido utilizando metodologias modernas, incluindo:
- Versionamento com Git
- Documentação técnica
- **Uso estratégico de IA para otimização de código**
- Testes e validações manuais

# 🚀 Funcionalidades Principais
O projeto oferece um conjunto robusto de ferramentas para o controle administrativo e operacional do negócio:

# 🛒 Ponto de Venda (PDV/Caixa)
Caixa Rápido: Interface otimizada para registro ágil de vendas.

Busca Inteligente: Busca automática de produtos por código de barras, código personalizado (para pesáveis) ou nome.

Produtos Pesáveis: Suporte dedicado para venda de produtos por peso (kg) com cálculo automático de subtotal.

Finalização de Venda: Registro completo da transação, incluindo total, forma de pagamento, valor pago, troco e associação a cliente (opcional).

Recibos: Geração de recibos em PDF e função de impressão direta para impressoras térmicas (Windows).

# 📦 Gestão de Estoque
CRUD de Produtos: Cadastro, listagem, edição e exclusão de produtos.

Controle de Quantidade: Atualização automática do estoque após cada venda.

Alertas Visuais: Identificação de produtos com estoque baixo ou esgotado.

Produtos Pesáveis: Interface para associação e gerenciamento de produtos vendidos por quilo.

Exportação: Opções para exportar a lista de produtos em formato Excel (CSV) e PDF.

# 👥 Gestão de Clientes
Cadastro Completo: Adição, edição e visualização de clientes com nome, telefone, e-mail, CPF/CNPJ e endereço.

Listagem e Busca: Tabela de clientes com filtros e busca rápida.

Histórico: Possibilidade de associar vendas aos clientes para controle de histórico.

# 📊 Relatórios e Dashboard
Dashboard: Visão geral com estatísticas chave, incluindo total de produtos, vendas realizadas, produtos em estoque baixo e valor total do estoque.

Relatórios Detalhados: Telas dedicadas para análise de Estoque, Movimentações e Vendas.

Filtro por Período: Funcionalidade AJAX para filtrar relatórios de vendas e movimentações por data.

Exportação de Dados: Exportação dos relatórios de estoque e vendas em PDF e Excel.

# 🔒 Autenticação e Segurança
Sistema de Login: Login seguro baseado em username e senha com hashes.

Cadastro: Permite o registro de novos usuários.

Flask-Login: Utiliza a extensão Flask-Login para gerenciamento de sessões e rotas protegidas.

# 🛠️ Ferramentas e Tecnologias Utilizadas
### 🛠️ Tecnologias de Backend

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web_Framework-000000?style=flat-square&logo=flask&logoColor=white)
![Gunicorn](https://img.shields.io/badge/Gunicorn-WSGI_Server-499848?style=flat-square&logo=gunicorn&logoColor=white)
![Werkzeug](https://img.shields.io/badge/Werkzeug-Security-2d3748?style=flat-square&logo=apache-couchdb&logoColor=white)
![Flask-Login](https://img.shields.io/badge/Flask--Login-Auth-2d3748?style=flat-square)

### 💾 Banco de Dados e Dados

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![psycopg](https://img.shields.io/badge/Psycopg-Driver-4169E1?style=flat-square)
![ReportLab](https://img.shields.io/badge/ReportLab-PDF_Generation-E44D26?style=flat-square)

### 🎨 Frontend e Estilização

![HTML5](https://img.shields.io/badge/HTML5-Templating-E34F26?style=flat-square&logo=html5&logoColor=white)
![Jinja2](https://img.shields.io/badge/Jinja2-Templating-B41717?style=flat-square)
![Bootstrap 5](https://img.shields.io/badge/Bootstrap-v5-7952B3?style=flat-square&logo=bootstrap&logoColor=white)
![Font Awesome](https://img.shields.io/badge/Font_Awesome-Icons-3399FF?style=flat-square&logo=fontawesome&logoColor=white)

# ⚙️ Estrutura do Projeto
O repositório está organizado da seguinte forma:

Sistema-de-Gest-o-ERP-para-Comercio/

├── app.py                      # Aplicação Flask principal (rotas, lógica de negócio)

├── requirements.txt            # Dependências Python

├── runtime.txt                 # Especificação da versão do Python (Python 3.12.4)

├── Sistema_de_Gestao_ERP/

│   ├── logica_banco.py         # Módulo com todas as funções de acesso e manipulação do PostgreSQL/SQLite

│   └── criar_usuario.py        # Script para criação manual do primeiro usuário

└── templates/

    ├── base.html               # Template base com navegação e estilos (Bootstrap 5)

    ├── dashboard.html          # Painel de controle inicial

    ├── caixa.html              # Tela do Ponto de Venda (PDV)

    ├── produtos.html           # Gestão e listagem de produtos

    ├── relatorios.html         # Visualização de relatórios

    └── ...                     # Outras páginas (login, cadastro, clientes, etc.)
🚀 Como Instalar e Executar
1. Preparação do Ambiente
Certifique-se de ter o Python 3.12.4 instalado.

2. Clonar o Repositório e Instalar Dependências
Bash

# Clone o repositório
git clone [URL_DO_SEU_REPOSITORIO]
cd Sistema-de-Gest-o-ERP-para-Comercio/

# Instale as dependências
pip install -r requirements.txt
3. Configuração do Banco de Dados
O projeto é configurado para usar PostgreSQL em produção (via variável de ambiente DATABASE_URL) e pode usar SQLite localmente como fallback (vide logica_banco.py).

Defina a Variável de Ambiente:

Bash

# Exemplo para PostgreSQL em produção (substitua pela sua URL)
export DATABASE_URL='postgresql://USER:PASSWORD@HOST:PORT/DATABASE'

# Se estiver rodando localmente com SQLite (sem a variável DATABASE_URL)
# export DATABASE_URL=''
Inicialize o Banco e Crie as Tabelas:
A função setup_database() em logica_banco.py é chamada automaticamente na inicialização da aplicação (app.py) e cria todas as tabelas e o usuário admin (senha admin123) se não existirem.

4. Execução da Aplicação
A. Modo Desenvolvimento (Local)
O arquivo app.py inclui um bloco if __name__ == '__main__': que permite a execução direta:

Bash

# Executa a aplicação com debug (porta 5000 por padrão)
python app.py
Acesse: http://127.0.0.1:5000

B. Modo Produção (Gunicorn)
Bash

# Executa a aplicação usando Gunicorn
gunicorn -w 4 

'app:create_app()' (Nota: O parâmetro 'app:create_app()' garante que o Flask App é criado corretamente para o Gunicorn, conforme definido em app.py).

5. Credenciais Padrão
Após a inicialização, você pode fazer login com as credenciais padrão, que são criadas se não existirem:

Usuário: admin

Senha: admin123
