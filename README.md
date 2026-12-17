# Sistema de Gestão para Recreação Infantil

Sistema web para empresas que organizam festas e eventos infantis. Controla do orçamento ao pagamento: cadastro de clientes e serviços, orçamentos, contratos, caixa, agenda de eventos e um painel com os números do período.

Projeto de portfólio. Todos os nomes, telefones e textos são fictícios ("Empresa Exemplo").

## Funcionalidades

- **Vitrine pública:** página institucional com os serviços e botão de contato por WhatsApp.
- **Login:** painel administrativo protegido por usuário e senha.
- **Clientes e ajudantes:** cadastro com máscara de CPF/CNPJ e telefone; exclusão lógica (o registro some das listas, mas o histórico é preservado).
- **Serviços:** cada serviço tem faixas de preço (por duração, quantidade de crianças e valor).
- **Orçamentos:** padrão (itens da tabela de preços, com valor e horas ajustáveis) ou personalizado (valor livre), com cálculo de deslocamento por quilômetro e geração de PDF para impressão.
- **Contratos:** o contrato é gerado a partir de um modelo e **congelado**: o texto e os valores ficam guardados no momento da geração e não mudam se os preços mudarem depois.
- **Caixa:** entradas e saídas, vínculo com o contrato ou com o ajudante, controle do saldo restante de cada contrato, conclusão automática ao quitar e registro de quebra de contrato.
- **Agenda:** calendário mensal com os eventos dos contratos gerados.
- **Dashboard:** resumo por ano e mês, gráfico mensal e seções de receitas, serviços, ajustes de preço e pagamentos a ajudantes.

## Tecnologias

- **Back-end:** Python, Flask, Jinja2, peewee (ORM), MySQL
- **Front-end:** HTML, CSS e JavaScript puro, Chart.js
- **Segurança:** senhas com hash (Werkzeug), proteção CSRF (Flask-WTF), limite de tentativas de login por IP, cabeçalhos de segurança e entrega de arquivos estáticos restrita a pastas e extensões permitidas

## Estrutura

```
src/
├── banco.sql                       tabelas e dados iniciais do banco
├── requirements.txt                dependências
├── html/                           templates Jinja2
├── styles/                         CSS
├── javascript/                     scripts de cada tela
├── img/                            imagens
└── python/
    ├── app.py                      aplicação Flask, login e segurança
    ├── conn.py                     conexão com o banco
    ├── models.py                   modelos do banco
    ├── route/                      rotas de cada tela
    │   ├── agendamento_route.py
    │   ├── ajudante_route.py
    │   ├── caixa_route.py
    │   ├── cliente_route.py
    │   ├── contrato_route.py
    │   ├── dashboard_route.py
    │   ├── orcamento_route.py
    │   └── servico_route.py
    └── repository/                 consultas e regras de negócio
        ├── agendamento_repository.py
        ├── ajudante_repository.py
        ├── cadastro_repository.py
        ├── caixa_repository.py
        ├── cliente_repository.py
        ├── dashboard_repository.py
        ├── item_orcamento_repository.py
        ├── modelo_contrato_repository.py
        ├── movimentacao_caixa_repository.py
        ├── orcamento_repository.py
        └── servico_repository.py
```

## Como rodar

Requisitos: Python 3.10 ou superior e MySQL 8. O sistema roda apenas em ambiente local, e o acesso ao banco está em `python/conn.py`: servidor `localhost`, porta `3306`, usuário `root` e senha `root`. Se o seu MySQL usa outra senha, altere a linha `password` desse arquivo.

1. **Crie o banco com os dados iniciais.** O arquivo `banco.sql` cria o banco `empresa_exemplo`, todas as tabelas e já cadastra alguns registros. Pode ser executado no MySQL Workbench (*File > Open SQL Script*, escolha `banco.sql` e clique no raio) ou pelo terminal, dentro da pasta `src`:

   ```powershell
   mysql -u root -p -e "source banco.sql"
   ```

   Dados cadastrados:

   | Item | Conteúdo |
   |---|---|
   | Usuário do sistema | `admin` / senha `admin123` |
   | Modelo de contrato | "Contrato Padrão" (`contrato_padrao.html`) |
   | Serviço | "Recreação infantil", com os pacotes de 4 e 6 horas |
   | Cliente e ajudante | um de cada, fictícios |

   O arquivo pode ser executado de novo sem duplicar nada.

2. **Crie o ambiente e instale as dependências** (PowerShell, na pasta `src`):

   ```powershell
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Inicie o servidor:**

   ```powershell
   python python\app.py
   ```

   Acesse `http://127.0.0.1:5000` e entre pelo painel em `/login` com `admin` e `admin123`.

Na primeira execução o sistema gera sozinho uma chave de sessão (arquivo `.secret_key`, que fica fora do Git).

## Decisões de projeto

- **Contrato congelado:** o contrato guarda um instantâneo (JSON) do orçamento, do cliente e do texto final. Mudanças posteriores em preços ou cadastros não alteram contratos já gerados.
- **Exclusão lógica:** clientes, ajudantes e serviços são marcados como inativos em vez de apagados, para não quebrar orçamentos e lançamentos antigos.
- **Faixas de preço:** o dashboard compara o valor cobrado com a tabela, por isso uma faixa já usada em orçamentos é versionada (a antiga é desativada e uma nova é criada) em vez de ser alterada.
- **Dinheiro:** os campos do banco usam decimal e o dashboard calcula com `Decimal`, arredondando em centavos.