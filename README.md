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
