# 📦 StockFlow — Sistema de Controle de Estoque

Aplicação web desenvolvida em **Python**, **Flask** e **MySQL** para gerenciamento operacional de estoque, controle de saldo mínimo, registro de entradas e saídas e rastreabilidade de movimentações por usuário.

---

## 🎯 Objetivo do Projeto

O **StockFlow** foi projetado para resolver necessidades reais da rotina de almoxarifado e controle de materiais, unindo desenvolvimento backend, modelagem relacional em SQL e visualização de indicadores gerenciais em um painel intuitivo.

---

## 🚀 Funcionalidades

* **Autenticação e Segurança:** Login com validação de sessão e armazenamento de senhas com hash (`Werkzeug Security`).
* **Dashboard Gerencial:**
  * Total de produtos ativos e unidades em estoque;
  * Valor total imobilizado em estoque (formatado em BRL);
  * Alertas visuais para itens abaixo do estoque mínimo e itens zerados;
  * Gráficos de entradas x saídas dos últimos 7 dias e distribuição de estoque por produto.
* **Gestão de Produtos:** Cadastro, edição, busca por nome/categoria e ativação/desativação de itens.
* **Controle de Movimentações:** Registro de **Entradas** e **Saídas** com validação de saldo disponível, observações e vínculo com o operador responsável (`usuario_id`).
* **Histórico e Exportação:** Consulta filtrada por período, tipo de movimentação e produto, com exportação direta para **CSV** compatível com Excel.

---

## 🛠️ Tecnologias Utilizadas

* **Backend:** Python 3, Flask
* **Banco de Dados:** MySQL (`mysql-connector-python`)
* **Segurança e Configuração:** Werkzeug Security, `python-dotenv`
* **Frontend:** HTML5, CSS3, Jinja2

---

## 📂 Estrutura do Projeto

```text
StockFlow/
├── static/              # Arquivos estáticos (CSS, imagens)
├── templates/           # Páginas HTML (login, dashboard, produtos, movimentação, histórico)
├── app.py               # Rotas, regras de negócio e servidor Flask
├── criar_usuario.py     # Script CLI para cadastro/atualização segura de usuários
├── database.py          # Módulo de conexão com o MySQL via variáveis de ambiente
├── requirements.txt     # Dependências do projeto
├── .env.example         # Modelo de variáveis de ambiente
└── README.md            # Documentação do projeto

Passo a Passo:

1-⚙️ Como Executar Localmente

git clone [https://github.com/DevBrunoDantass/stockflow.git](https://github.com/DevBrunoDantass/stockflow.git)
cd stockflow

2-Criar e ativar o ambiente virtual

python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

3-Instalar as dependências

pip install -r requirements.txt

4-Configurar o banco de dados MySQL

Crie o banco stockflow e as tabelas usuarios, produtos e movimentacoes:

CREATE DATABASE IF NOT EXISTS stockflow
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE stockflow;

CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS produtos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    categoria VARCHAR(100),
    quantidade INT NOT NULL DEFAULT 0,
    estoque_minimo INT NOT NULL DEFAULT 0,
    preco DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    ativo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS movimentacoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    produto_id INT NOT NULL,
    tipo ENUM('ENTRADA', 'SAIDA') NOT NULL,
    quantidade INT NOT NULL,
    observacao VARCHAR(255),
    usuario_id INT NULL,
    data_movimentacao DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (produto_id) REFERENCES produtos(id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

5-Configurar as variáveis de ambiente
Crie um arquivo .env na raiz do projeto (baseado no .env.example):

DB_HOST=localhost
DB_USER=root
DB_PASSWORD=sua_senha_aqui
DB_DATABASE=stockflow
DB_PORT=3306

SECRET_KEY=sua_chave_secreta
FLASK_DEBUG=1

6-Criar um usuário de acesso e iniciar a aplicação

python criar_usuario.py
python app.py

Acesse no navegador: http://127.0.0.1:5000/login
