# Conect Oficina

Sistema web para gestão de oficina de motocicletas, desenvolvido em Flask e integrado ao MySQL/MariaDB. A aplicação possui uma área interna para a equipe da oficina e um portal para clientes acompanharem veículos, ordens de serviço, orçamentos, notificações e históricos de manutenção.

## Índice

- [Visão geral](#visão-geral)
- [Tecnologias e requisitos](#tecnologias-e-requisitos)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Configuração do banco](#configuração-do-banco)
- [Instalação e execução](#instalação-e-execução)
- [Acessos e autenticação](#acessos-e-autenticação)
- [Funcionalidades](#funcionalidades)
- [Atualizações recentes](#atualizações-recentes)
- [Relatórios PDF](#relatórios-pdf)
- [Rotas principais](#rotas-principais)
- [Manutenção e diagnóstico](#manutenção-e-diagnóstico)
- [Segurança](#segurança)
- [Limitações conhecidas](#limitações-conhecidas)

## Visão geral

O Conect Oficina centraliza o fluxo de atendimento da oficina:

- cadastro de clientes, contatos, endereços e motocicletas;
- cadastro e consulta de serviços e peças;
- criação e acompanhamento de ordens de serviço;
- controle de status, serviços executados, peças utilizadas e valores;
- registro de pagamentos;
- histórico de movimentações da ordem;
- acompanhamento de quilometragem e manutenção preventiva;
- portal do cliente com acesso por CPF/CNPJ;
- aprovação de orçamentos pelo portal;
- notificações e integrações opcionais;
- geração de relatórios PDF.

A aplicação principal é `app.py`. Os arquivos PHP existentes são legados e não são necessários para executar a versão Flask.

## Tecnologias e requisitos

- Python 3.12 ou superior;
- Flask 3 ou superior;
- PyMySQL;
- fpdf2 para geração de PDF;
- MySQL ou MariaDB;
- Jinja2 para os templates HTML;
- JavaScript nativo para abas, modais e interações sem framework;
- SVG sprite em `static/img/icons.svg` para os ícones da aplicação;
- XAMPP opcional para fornecer MySQL/MariaDB e phpMyAdmin no Windows.

Dependências definidas em [`requirements.txt`](requirements.txt):

```text
Flask>=3.0
PyMySQL>=1.1
fpdf2>=2.7
```

Verifique as instalações no Windows:

```powershell
python --version
mysql --version
```

Se o comando `mysql` não estiver no `PATH`, o executável do XAMPP normalmente fica em `C:\xampp\mysql\bin\mysql.exe`.

## Estrutura do projeto

```text
ods/
├── app.py                  # Flask, rotas, regras e geração dos PDFs
├── requirements.txt        # Dependências Python
├── config.php              # Configuração PHP legada; não é usada pelo app.py
├── index.php               # Entrada PHP legada
├── auth.php                # Autenticação PHP legada
├── dashboard.php           # Tela PHP legada
├── templates/              # Componentes e layouts compartilhados
├── views/                  # Páginas HTML por módulo
│   ├── clientes/
│   ├── dashboard/
│   ├── logs/
│   ├── login/
│   ├── ordem_servico/
│   ├── portal/
│   ├── relatorios/
│   └── usuarios/
├── static/                 # CSS, JavaScript, imagens e ícones
│   ├── css/style.css       # Tema da área interna e componentes compartilhados
│   ├── css/portal.css      # Layout responsivo do portal do cliente
│   ├── js/main.js          # Abas, filtros e modal financeiro
│   └── img/icons.svg       # Sprite de ícones SVG
├── doc/                    # Documentação complementar
└── venv/                   # Ambiente virtual local, quando existente
```

Arquivos `server*.log`, `__pycache__` e o ambiente virtual são artefatos locais e não devem ser tratados como código da aplicação.

## Configuração do banco

### Banco utilizado

O dump atual cria o banco:

```text
db_ods
```

O `config.php` também aponta para `db_ods`. Existe, porém, uma divergência no código Flask: o padrão de `DB_NAME` em `app.py` está como `db_odb`. **Defina explicitamente `DB_NAME=db_ods` antes de iniciar a aplicação.**

### Variáveis de ambiente

| Variável | Padrão no código | Valor recomendado | Descrição |
|---|---|---|---|
| `DB_HOST` | `localhost` | `127.0.0.1` ou `localhost` | Servidor do banco |
| `DB_USER` | `root` | usuário do MySQL/MariaDB | Usuário do banco |
| `DB_PASSWORD` | vazio | senha configurada | Senha do banco |
| `DB_NAME` | `db_odb` | `db_ods` | Nome do banco |
| `TELEGRAM_BOT_TOKEN` | vazio | opcional | Token do bot de notificações |
| `TELEGRAM_CHAT_ID` | vazio | opcional | Destinatário das notificações |

No PowerShell:

```powershell
$env:DB_HOST = "127.0.0.1"
$env:DB_USER = "root"
$env:DB_PASSWORD = ""
$env:DB_NAME = "db_ods"
```

As variáveis definidas com `$env:` valem somente para a janela atual. Para uso permanente, configure-as no ambiente do Windows ou no serviço de execução, sem colocar senhas no código-fonte.

### Importação pelo phpMyAdmin

1. Inicie o MySQL/MariaDB no XAMPP.
2. Abra `http://localhost/phpmyadmin`.
3. Crie um banco chamado `db_ods` com codificação `utf8mb4`.
4. Abra o banco e acesse **Importar**.
5. Selecione `db_ods.sql` e execute a importação.
6. Confirme a criação das tabelas, índices, dados iniciais e triggers.

No ambiente de desenvolvimento, o dump está em:

```text
C:\Users\Notebook-PC\Downloads\db_ods.sql
```

Esse caminho é específico desta máquina. Em outro ambiente, use o dump fornecido pelo responsável pelo sistema.

### Importação pela linha de comando

```powershell
mysql -u root -p db_ods < C:\caminho\para\db_ods.sql
```

Com o executável do XAMPP:

```powershell
& "C:\xampp\mysql\bin\mysql.exe" -u root -p db_ods < "C:\caminho\para\db_ods.sql"
```

Se a senha padrão do XAMPP estiver vazia, pressione `Enter` quando solicitado.

### Verificação da conexão

```powershell
python -c "import pymysql, os; c=pymysql.connect(host=os.getenv('DB_HOST','127.0.0.1'), user=os.getenv('DB_USER','root'), password=os.getenv('DB_PASSWORD',''), database=os.getenv('DB_NAME','db_ods')); print('Conexão OK'); c.close()"
```

## Instalação e execução

Entre na pasta do projeto:

```powershell
cd C:\xampp\htdocs\desenvovimento\ifpi\ods
```

Crie e ative um ambiente virtual, caso ainda não exista:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Instale as dependências:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Inicie a aplicação:

```powershell
$env:DB_HOST = "127.0.0.1"
$env:DB_USER = "root"
$env:DB_PASSWORD = ""
$env:DB_NAME = "db_ods"
python app.py
```

A aplicação ficará disponível em:

```text
http://localhost:5000
```

O código atual inicia o Flask com `debug=True`, que recarrega alterações automaticamente. Essa configuração é somente para desenvolvimento.

Para encerrar o servidor, pressione `Ctrl + C` na janela do terminal.

Teste rápido:

```powershell
curl.exe -I http://localhost:5000/
curl.exe -I http://localhost:5000/oficina/login
curl.exe -I http://localhost:5000/portal/minhamoto/login
```

Rotas protegidas podem responder com redirecionamento para login quando não existe sessão; isso é esperado.

## Acessos e autenticação

### Área interna da oficina

Endereço principal:

```text
http://localhost:5000/oficina/login
```

O login aceita o `login` ou o `email` cadastrado em `tb_usuario`, junto da senha. A sessão interna guarda o usuário autenticado e seus perfis.

O banco de exemplo possui, entre outros, os logins `stenio` e `valdiney`. As credenciais devem ser obtidas com o administrador do ambiente; senhas não são registradas neste README.

Após cinco tentativas inválidas, o usuário pode ser bloqueado por 15 minutos. Usuários inativos não conseguem entrar. As rotas legadas `/login` e `/dashboard` redirecionam para as rotas principais.

### Portal do cliente

Entrada:

```text
http://localhost:5000/portal/minhamoto/login
```

O endereço legado abaixo também continua disponível e redireciona para a tela de login do portal:

```text
http://localhost:5000/portal/login
```

O portal não usa senha na implementação atual. O cliente informa CPF ou CNPJ, com ou sem pontuação. O sistema remove pontos, barras, hífens e espaços para localizar o cadastro em `tb_cliente`.

Para entrar, o cadastro precisa existir e estar ativo (`ativo = 1`). O portal mostra somente os veículos e as ordens relacionados ao cliente autenticado.

## Funcionalidades

### Área interna

- Dashboard com indicadores de ordens, clientes, peças e usuários.
- Listagem de ordens com pesquisa, filtros, paginação e visualização responsiva.
- Navegação interna da OS separada em **Resumo, Operação, Financeiro e Histórico**.
- Dentro de **Operação**, subtabs para **Controle, Dados operacionais, Serviços e Peças**.
- Criação e edição de ordens de serviço.
- Inclusão e exclusão de serviços vinculados à OS.
- Inclusão e exclusão de peças vinculadas à OS.
- Atualização de status e registro de histórico.
- Registro e edição de pagamentos.
- Painel financeiro com faturamento, recebimentos, saldo pendente, situações e formas de pagamento.
- Resumo da cobrança por OS com serviços, peças, mão de obra, descontos, acréscimos e total.
- Modal próprio para registrar recebimentos, com valor, forma, parcelas e observação.
- Pagamentos pendentes, parciais e pagos possuem ações diferentes e ícones explicativos.
- OS já pagas permitem consultar como foram pagas; pagamentos existentes podem ser editados.
- Cadastro de usuários e alteração de senha.
- Perfil do usuário e atividades.
- Cadastro de clientes, contatos, endereços e veículos.
- Busca de clientes por nome, CPF/CNPJ, e-mail, telefone, WhatsApp e contatos adicionais.
- Ficha do cliente com telefone, WhatsApp, e-mail e contato principal mesmo quando o cadastro antigo não possui uma linha extra de contato.
- Valores legados como `None`/`null` são tratados como campos vazios na tela e na edição.
- Consulta de relatórios internos e PDFs de OS.
- Configuração de manutenção preventiva.
- Configuração opcional de Telegram e comunicação por e-mail.
- Consulta de logs de usuários, clientes, acessos e histórico.

### Portal do cliente

- Página inicial com resumo das ordens e veículos.
- Lista de serviços e detalhes da OS.
- Visualização e aprovação de orçamentos.
- Lista e detalhes das motocicletas.
- Quilometragem e manutenção preventiva relacionada ao veículo.
- Notificações.
- Central de relatórios em `/portal/relatorios`.
- Navegação mobile fixa com os atalhos **Serviços, Orçamentos, Início, Minhas motos e Histórico**.
- Interface mobile adaptada para uso por toque, com cards para orçamentos, serviços e motocicletas.
- Ícones SVG alinhados, estados ativos, ações com tooltip e espaçamento seguro para a barra inferior.

## Atualizações recentes

Esta seção registra as melhorias implementadas na versão atual para manter o README alinhado ao comportamento do sistema.

### Financeiro e pagamentos

O módulo `/financeiro` passou a tratar cada ordem como uma cobrança acompanhável:

1. Depois que um orçamento é aprovado e a OS avança do estado de orçamento, ela pode aparecer como **Pendente** no financeiro.
2. OS aguardando aprovação, reprovadas ou canceladas não entram no contas a receber padrão.
3. O resumo financeiro considera o valor final da OS e detalha:
   - serviços e suas quantidades;
   - peças e suas quantidades;
   - mão de obra;
   - desconto;
   - acréscimo;
   - total, recebido e saldo.
4. Quando a OS ainda não possui serviços ou peças lançados diretamente, o resumo usa os itens do orçamento vinculado.
5. A situação é calculada automaticamente como **Pendente**, **Pagamento parcial** ou **Pago**.
6. O botão de ação depende da situação:
   - pendente: abrir o modal para registrar o primeiro recebimento;
   - parcial: abrir o modal já preenchido com o saldo restante;
   - pago: abrir a OS para consultar os pagamentos registrados.

O modal de recebimento aceita forma de pagamento, valor, quantidade de parcelas e observação. O sistema impede que a soma dos recebimentos ultrapasse o total da OS. Na aba Financeiro da OS, cada pagamento também pode ser editado.

### Ordem de serviço

A aba **Operação** deixou de exibir todos os formulários misturados. Ela possui uma navegação interna:

- **Controle:** ações e acompanhamento rápido da operação;
- **Dados operacionais:** atualização dos dados da OS;
- **Serviços:** serviços vinculados e seus valores;
- **Peças:** peças vinculadas, quantidade, estoque e valores.

As abas são controladas no navegador sem recarregar a página e permanecem separadas da navegação principal da OS.

### Portal do cliente e experiência mobile

O portal foi ajustado para funcionar como uma aplicação mobile, e não apenas como uma página reduzida:

- barra inferior fixa/floating com cinco atalhos;
- botão central de início destacado;
- área reservada no conteúdo para a barra não esconder informações;
- ícones com caixa e alinhamento consistentes;
- cards de orçamentos com status, valor e ação;
- histórico de serviços convertido de tabela horizontal para cards em telas pequenas;
- motocicletas exibidas em cards com placa, quilometragem, última manutenção e acesso ao histórico;
- cabeçalho mobile compacto, com menu, contexto do portal e notificações;
- layout desktop preservado com menu lateral.

Os rótulos atuais da navegação inferior são:

```text
Serviços · Orçamentos · Início · Minhas motos · Histórico
```

### Clientes, filtros e contatos

Na tela `/clientes`:

- o botão de logs foi retirado da barra principal; os logs continuam no módulo administrativo próprio;
- o filtro local duplicado foi removido;
- a busca principal foi reorganizada com ícone, botão e placeholder único;
- o botão de novo cliente possui ícone e tooltip;
- contatos principais armazenados nas colunas de `tb_cliente` aparecem na aba **Contatos e telefones**, mesmo sem um registro adicional em `tb_cliente_contato`;
- telefone, WhatsApp e e-mail são mostrados com fallback amigável, sem exibir o texto literal `None`;
- a edição converte valores vazios ou legados (`None`/`null`) para `NULL`.

## Relatórios PDF

Os relatórios do portal são acessados em:

```text
http://localhost:5000/portal/relatorios
```

A página permite filtrar **todos os veículos** ou uma motocicleta específica. Os botões no topo e os botões individuais de cada veículo usam o mesmo filtro.

### 1. Histórico de atendimento

Rotas:

```text
/portal/relatorios/completo/pdf?veiculo=todos
/portal/relatorios/completo/pdf?veiculo=2
```

O relatório amplo apresenta, conforme os dados registrados:

- identificação da oficina e endereço;
- identificação do cliente e endereço;
- veículo, placa, ano, cor, Renavam e quilometragem;
- número da ordem de serviço;
- status atual;
- abertura, previsão, conclusão e entrega;
- serviços e peças com quantidades e valores;
- resumo de peças, mão de obra, desconto, acréscimo e total;
- observações e laudo técnico;
- histórico de movimentações da OS, com data/hora, status, responsável e observação quando disponíveis.

Esse é o relatório indicado para documentar o atendimento completo e a evolução administrativa/técnica da ordem.

> Os pagamentos são registrados e consultáveis na área interna e no módulo financeiro. A versão atual do PDF completo exibe o resumo financeiro da OS e o histórico de movimentações; não transforma cada pagamento em uma linha detalhada no PDF.

### 2. Histórico de serviços

Rotas:

```text
/portal/relatorios/servicos/pdf?veiculo=todos
/portal/relatorios/servicos/pdf?veiculo=2
```

Esse relatório é exclusivamente técnico. Ele mostra:

- veículo e placa;
- ordem de serviço como referência;
- data técnica do serviço, priorizando a data de execução ou conclusão;
- serviço realizado;
- peça trocada;
- quantidade;
- quilometragem associada ao atendimento;
- observações e laudo técnico quando registrados.

O histórico de serviços **não mostra**:

- pagamentos;
- forma de pagamento;
- aprovação de orçamento;
- horários das movimentações administrativas;
- usuários responsáveis por cada mudança de status;
- entrega da motocicleta;
- timeline administrativa;
- resumo financeiro da OS.

Assim, o relatório técnico responde a “o que foi feito, quais peças foram trocadas, quando e com qual quilometragem”, enquanto o relatório de atendimento documenta a evolução completa da ordem.

### 3. PDF individual legado

Também existe a rota individual:

```text
/portal/relatorios/manutencao/<id_da_os>/pdf
```

Ela gera o PDF de uma ordem específica a partir do ID interno da OS. O acesso continua protegido pela autenticação do portal.

## Rotas principais

### Rotas públicas e autenticação

| Método | Rota | Finalidade |
|---|---|---|
| `GET` | `/` | Página institucional |
| `GET` | `/oficina/login` | Login interno |
| `POST` | `/oficina/login` | Autenticação da equipe |
| `GET` | `/login` | Redirecionamento legado para o login interno |
| `GET` | `/portal` | Página institucional do portal |
| `GET` | `/portal/` | Alias da página institucional |
| `GET` | `/portal/login` | Alias legado para o login do cliente |
| `GET` | `/portal/minhamoto/login` | Login do cliente |
| `POST` | `/portal/minhamoto/login` | Autenticação por CPF/CNPJ |

### Área interna

| Método | Rota | Finalidade |
|---|---|---|
| `GET` | `/oficina/dashboard` | Dashboard da oficina |
| `GET` | `/dashboard` | Alias legado do dashboard |
| `GET` | `/ordem-servico` | Lista de ordens de serviço |
| `GET` | `/api/ordem-servico` | Dados paginados da lista de OS |
| `GET/POST` | `/ordem-servico/nova` | Criar OS |
| `GET` | `/ordem-servico/<oid>` | Detalhar uma OS |
| `POST` | `/ordem-servico/<oid>/editar` | Editar dados da OS |
| `POST` | `/ordem-servico/<oid>/status` | Alterar status da OS |
| `POST` | `/ordem-servico/<oid>/servicos` | Adicionar serviço à OS |
| `POST` | `/ordem-servico/<oid>/servicos/<item_id>/excluir` | Remover serviço |
| `POST` | `/ordem-servico/<oid>/pecas` | Adicionar peça à OS |
| `POST` | `/ordem-servico/<oid>/pecas/<item_id>/excluir` | Remover peça |
| `POST` | `/ordem-servico/<oid>/pagamento` | Registrar pagamento |
| `POST` | `/ordem-servico/<oid>/pagamento/<pid>/editar` | Editar pagamento |
| `GET` | `/financeiro` | Painel financeiro |
| `GET` | `/financeiro?situacao=pendente` | Filtrar cobranças pendentes |
| `GET` | `/financeiro?situacao=parcial` | Filtrar pagamentos parciais |
| `GET` | `/financeiro?situacao=pago` | Filtrar OS pagas |
| `GET` | `/relatorios` | Relatórios internos |
| `GET` | `/api/relatorios` | Dados dos relatórios internos |
| `GET` | `/relatorios/os/<oid>/pdf` | PDF interno de uma OS |
| `GET` | `/relatorios/resumo/pdf` | PDF interno de resumo |

### Clientes, usuários e configurações

| Método | Rota | Finalidade |
|---|---|---|
| `GET` | `/clientes` | Lista de clientes |
| `GET/POST` | `/clientes/novo` | Criar cliente |
| `GET` | `/clientes/<cid>` | Detalhe do cliente |
| `GET/POST` | `/clientes/<cid>/editar` | Editar cliente |
| `POST` | `/clientes/<cid>/excluir` | Excluir/desativar cliente |
| `GET/POST` | `/clientes/<cid>/contatos/novo` | Criar contato |
| `GET/POST` | `/clientes/contatos/<tid>/editar` | Editar contato |
| `POST` | `/clientes/contatos/<tid>/excluir` | Excluir contato |
| `POST` | `/clientes/contatos/<tid>/principal` | Definir contato principal |
| `GET/POST` | `/clientes/<cid>/enderecos/novo` | Criar endereço |
| `GET/POST` | `/clientes/enderecos/<eid>/editar` | Editar endereço |
| `POST` | `/clientes/enderecos/<eid>/excluir` | Excluir endereço |
| `POST` | `/clientes/enderecos/<eid>/principal` | Definir endereço principal |
| `GET/POST` | `/clientes/<cid>/veiculos/novo` | Criar veículo |
| `GET/POST` | `/clientes/veiculos/<vid>/editar` | Editar veículo |
| `POST` | `/clientes/veiculos/<vid>/excluir` | Excluir veículo |
| `GET` | `/usuarios` | Lista de usuários |
| `GET/POST` | `/usuarios/novo` | Criar usuário |
| `GET` | `/usuarios/<uid>` | Ver usuário |
| `GET/POST` | `/usuarios/<uid>/editar` | Editar usuário |
| `POST` | `/usuarios/<uid>/alternar` | Ativar ou desativar usuário |
| `POST` | `/usuarios/<uid>/excluir` | Excluir usuário |
| `GET/POST` | `/usuarios/<uid>/senha` | Alterar senha de usuário |
| `GET/POST` | `/perfil` | Consultar e atualizar perfil |
| `GET/POST` | `/mudar-senha` | Alterar senha do usuário atual |
| `GET` | `/configuracoes` | Configurações gerais |
| `POST` | `/configuracoes/manutencao/perfil` | Salvar perfil de manutenção |
| `POST` | `/configuracoes/manutencao/regra` | Criar regra de manutenção |
| `POST` | `/configuracoes/manutencao/regra/<regra_id>/status` | Ativar/desativar regra |
| `POST` | `/configuracoes/manutencao/veiculo` | Configurar manutenção por veículo |
| `POST` | `/configuracoes/manutencao/sincronizar` | Sincronizar agendas e avisos |
| `POST` | `/configuracoes/telegram` | Configurar Telegram |
| `POST` | `/configuracoes/gmail` | Configurar comunicação por e-mail |

### Portal do cliente

| Método | Rota | Finalidade |
|---|---|---|
| `GET` | `/portal/inicio` | Início do portal |
| `GET` | `/portal/servicos` | Lista de serviços/ordens |
| `GET` | `/portal/servicos/<oid>` | Detalhe do serviço |
| `POST` | `/portal/servicos/<oid>/aprovar` | Aprovar serviço/orçamento |
| `GET` | `/portal/orcamentos` | Lista de orçamentos |
| `GET` | `/portal/orcamentos/<orcamento_id>` | Detalhe do orçamento |
| `POST` | `/portal/orcamentos/<orcamento_id>/aprovar` | Aprovar orçamento |
| `GET` | `/portal/veiculos` | Lista de veículos do cliente |
| `GET` | `/portal/veiculos/<veiculo_id>` | Detalhe do veículo |
| `GET` | `/portal/notificacoes` | Lista de notificações |
| `POST` | `/portal/notificacoes/<notificacao_id>/ler` | Marcar notificação como lida |
| `GET` | `/portal/relatorios` | Central de relatórios |
| `GET` | `/portal/relatorios/completo/pdf` | PDF de histórico de atendimento |
| `GET` | `/portal/relatorios/servicos/pdf` | PDF de histórico técnico de serviços |
| `GET` | `/portal/relatorios/manutencao/<oid>/pdf` | PDF individual legado |
| `GET` | `/portal/sair` | Sair do portal |

### Logs e encerramento de sessão

| Método | Rota | Finalidade |
|---|---|---|
| `GET` | `/logs/usuarios` | Tela de logs de usuários |
| `GET` | `/api/logs/usuarios` | Dados dos logs de usuários |
| `GET` | `/logs/clientes` | Tela de logs de clientes |
| `GET` | `/api/logs/clientes` | Dados dos logs de clientes |
| `GET` | `/api/logs/clientes/historico` | Histórico de alterações de clientes |
| `GET` | `/api/logs/clientes/acessos` | Acessos ao portal |
| `GET` | `/logout` | Encerrar sessão interna |

## Banco de dados e entidades principais

O dump `db_ods.sql` contém tabelas para os principais domínios:

- `tb_usuario`, `tb_usuario_perfil` e `tb_usuario_sessao`: usuários, perfis e sessões internas;
- `tb_cliente`, `tb_cliente_contato` e `tb_endereco`: cadastro, contatos e endereços;
- `tb_veiculo`, `tb_veiculo_config` e `tb_veiculo_historico_km`: veículos e quilometragem;
- `tb_empresa`: dados da oficina usados nas telas e nos PDFs;
- `tb_ordem_servico`: ordens, status, datas, valores e observações;
- `tb_os_servico`: serviços vinculados à ordem;
- `tb_os_peca`: peças vinculadas à ordem;
- `tb_os_historico`: movimentações da ordem;
- `tb_os_pagamento`: pagamentos;
- `tb_servico` e `tb_peca`: catálogos de serviços e peças;
- `tb_status_os`: estados das ordens;
- `tb_orcamento`: orçamentos e aprovações;
- `tb_orcamento_item`: serviços e peças previstos no orçamento;
- `tb_agenda_manutencao` e tabelas de manutenção preventiva;
- `tb_notificacao`: notificações do portal;
- tabelas de logs e configurações.

As consultas devem continuar usando parâmetros do PyMySQL. Evite concatenar valores recebidos de formulários diretamente em SQL.

## Manutenção e diagnóstico

### Erro de banco desconhecido ou inexistente

Confira se o banco foi importado e se a variável está correta:

```powershell
$env:DB_NAME = "db_ods"
```

O nome `db_odb` aparece como padrão no código, mas o banco do dump é `db_ods`.

### Erro `ModuleNotFoundError`

Ative o ambiente virtual e reinstale as dependências:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Verificar sintaxe do Flask

```powershell
python -m py_compile app.py
```

### Porta 5000 ocupada

No PowerShell:

```powershell
Get-NetTCPConnection -LocalPort 5000 -State Listen
```

Encerre o processo responsável ou altere temporariamente a porta no final de `app.py`:

```python
app.run(debug=True, port=5001)
```

Nesse caso, acesse `http://localhost:5001`.

### PDF não abre ou aparece vazio

Verifique:

1. se o usuário está autenticado no portal;
2. se o cliente possui veículo e ordens cadastrados;
3. se os serviços e peças estão vinculados à OS;
4. se `fpdf2` está instalado;
5. se `static/img/logo-motoos.png` existe;
6. o log do servidor Flask.

### Rotas do portal redirecionando para login

Esse comportamento é esperado quando a sessão não possui `idCliente`. Faça login novamente em `/portal/minhamoto/login`.

## Segurança

Antes de publicar o sistema fora do ambiente local, faça os ajustes abaixo:

1. Troque `app.secret_key`, que atualmente está definida no código para desenvolvimento.
2. Não use `debug=True` em produção.
3. Use um servidor WSGI de produção, como Waitress ou Gunicorn, atrás de um proxy reverso HTTPS.
4. Defina uma senha forte para o usuário do banco e evite usar `root`.
5. Restrinja permissões do usuário do banco ao schema necessário.
6. Não versione senhas, tokens do Telegram, credenciais SMTP ou arquivos de backup.
7. Revogue tokens que tenham sido expostos em arquivos, históricos de terminal ou documentação.
8. Use HTTPS para proteger CPF/CNPJ, dados pessoais e sessões.
9. Revise permissões por perfil antes de liberar módulos administrativos.
10. Faça backup periódico do banco e teste a restauração.
11. Remova ou proteja logs que contenham CPF, IP, e-mail ou outros dados pessoais.
12. Atualize Flask, PyMySQL, fpdf2, Python e o servidor de banco regularmente.

O arquivo [`doc/api-token.md`](doc/api-token.md) contém orientações adicionais sobre o Telegram. Tokens reais não devem ser copiados para o README.

## Limitações conhecidas

- O projeto ainda mantém arquivos PHP legados junto da aplicação Flask.
- O padrão de `DB_NAME` em `app.py` diverge do nome do banco do dump; configure `DB_NAME=db_ods` explicitamente.
- O servidor embutido do Flask é apropriado para desenvolvimento, não para produção.
- O portal autentica o cliente somente por CPF/CNPJ; não existe senha de cliente na implementação atual.
- O PDF técnico foi propositalmente separado do relatório de atendimento e não exibe dados administrativos ou financeiros.
- O PDF completo apresenta o resumo financeiro da OS, mas os pagamentos individuais continuam sendo consultados na área interna/financeiro.
- Algumas tabelas do banco, como anexos, checklist e recursos avançados de orçamento, podem existir no schema sem estarem totalmente expostas em telas próprias.
- O sistema depende da qualidade dos dados cadastrados: sem data de execução, quilometragem, observação ou vínculo correto, esses campos podem aparecer vazios no relatório.

## Documentação complementar

- [`doc/implementacao.md`](doc/implementacao.md): status de implementação e pendências conhecidas.
- [`doc/doc.md`](doc/doc.md): escopo funcional e requisitos do módulo de ordens de serviço.
- [`doc/api-token.md`](doc/api-token.md): configuração segura do Telegram.

## Fluxo rápido para um novo ambiente

```powershell
cd C:\xampp\htdocs\desenvovimento\ifpi\ods

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

$env:DB_HOST = "127.0.0.1"
$env:DB_USER = "root"
$env:DB_PASSWORD = ""
$env:DB_NAME = "db_ods"

python -m py_compile app.py
python app.py
```

Depois, abra:

```text
Área interna: http://localhost:5000/oficina/login
Portal:       http://localhost:5000/portal/minhamoto/login
Relatórios:   http://localhost:5000/portal/relatorios
```

## Visão de startup

### Conceito do produto

O Conect Oficina pode evoluir de um sistema interno de ordens de serviço para uma plataforma SaaS especializada em oficinas de motocicletas.

O produto conecta três públicos:

1. **Oficina:** registra clientes, motos, serviços, peças, ordens, pagamentos e manutenções.
2. **Cliente final:** acompanha o que foi feito na motocicleta, consulta documentos, histórico de atendimento e próximas revisões.
3. **Canais de relacionamento:** site, aplicativo, WhatsApp e Telegram mantêm o cliente informado e ajudam a oficina a gerar novos atendimentos.

### Problema que a startup resolve

Muitas oficinas ainda dependem de cadernos, planilhas, mensagens dispersas e sistemas genéricos. Isso provoca:

- perda do histórico de serviços e peças;
- dificuldade para localizar dados de clientes e motocicletas;
- pouca transparência sobre o que foi executado;
- esquecimento de revisões e manutenções periódicas;
- baixa recorrência de clientes;
- retrabalho no atendimento;
- comunicação limitada após a entrega da motocicleta.

### Proposta de valor

> **Transformar cada atendimento da oficina em um relacionamento contínuo com o motociclista.**

O Conect Oficina deve permitir que a empresa registre e organize toda a operação, enquanto o cliente acessa informações confiáveis sobre sua motocicleta em qualquer canal autorizado.

Para a oficina, o valor está em:

- centralizar clientes, veículos, serviços, peças e ordens de serviço;
- reduzir tarefas manuais e perda de informações;
- acompanhar pagamentos, status e produtividade;
- manter um histórico técnico que valoriza o serviço prestado;
- lembrar o cliente da próxima revisão no momento adequado;
- aumentar retorno, fidelização e vendas de serviços;
- profissionalizar a comunicação da oficina.

Para o cliente, o valor está em:

- consultar o histórico de atendimentos;
- saber quais serviços foram executados e quais peças foram trocadas;
- visualizar datas, quilometragem e observações técnicas;
- receber avisos de revisão, troca de óleo e manutenção preventiva;
- acompanhar orçamentos e aprovar serviços;
- receber informações pelo site, aplicativo, WhatsApp ou Telegram;
- ter mais confiança, transparência e segurança na manutenção.

## Canvas de Modelo de Negócio

O Canvas abaixo representa o posicionamento recomendado para a evolução do Conect Oficina como startup.

| Bloco | Definição para o Conect Oficina |
|---|---|
| **Segmentos de clientes** | Oficinas de motos de pequeno e médio porte; redes de oficinas; centros automotivos que atendem motos; mecânicos autônomos em fase de profissionalização; clientes finais e motociclistas que desejam acompanhar a manutenção. |
| **Proposta de valor** | Plataforma especializada que organiza a operação da oficina e transforma o histórico técnico em um serviço digital para o cliente. Inclui OS, clientes, motos, peças, serviços, relatórios, manutenção preventiva e comunicação multicanal. |
| **Canais** | Sistema web responsivo; portal do cliente; aplicativo Android/iOS; WhatsApp oficial; Telegram; e-mail; notificações push; divulgação por parceiros, redes sociais e indicações. |
| **Relacionamento com clientes** | Autoatendimento pelo portal/app; notificações personalizadas; aprovação digital de orçamento; atendimento humano da oficina; suporte da plataforma; campanhas de revisão; histórico acessível durante toda a vida útil da motocicleta. |
| **Fontes de receita** | Assinatura mensal por oficina; planos por quantidade de usuários, clientes ou ordens; cobrança adicional por mensagens WhatsApp/SMS; plano premium com aplicativo personalizado, automações e relatórios avançados; implantação, treinamento e suporte especializado. |
| **Recursos principais** | Aplicação Flask/API; banco de dados; portal do cliente; geração de PDFs; catálogo de serviços e peças; regras de manutenção preventiva; integrações WhatsApp/Telegram/e-mail; marca e infraestrutura da plataforma; dados operacionais da oficina. |
| **Atividades principais** | Desenvolvimento e manutenção do produto; hospedagem e segurança; suporte às oficinas; evolução das integrações; processamento de notificações; melhoria dos relatórios; onboarding; análise de uso e retenção de clientes. |
| **Parcerias principais** | Provedores de hospedagem; Meta/WhatsApp Business; Telegram; provedores de e-mail e mensagens; distribuidores de peças; redes de oficinas; fabricantes e concessionárias; contadores, consultores e associações do setor. |
| **Estrutura de custos** | Desenvolvimento; hospedagem; banco de dados e backups; serviços de mensagens; domínio, certificados e monitoramento; suporte; vendas e marketing; conformidade com LGPD; treinamento e implantação. |

### Modelo de monetização recomendado

Uma estratégia inicial possível:

| Plano | Público | Possíveis recursos |
|---|---|---|
| **Essencial** | Oficina pequena | Clientes, motos, serviços, peças, OS e portal básico |
| **Profissional** | Oficina em crescimento | Manutenção preventiva, PDFs, pagamentos, notificações e relatórios |
| **Premium** | Rede ou oficina com maior volume | WhatsApp oficial, aplicativo com marca própria, automações, indicadores e múltiplos usuários |
| **Implantação** | Novas empresas | Importação de dados, configuração, treinamento e personalização |

Os valores devem ser definidos depois de entrevistas com oficinas, considerando volume de ordens, quantidade de usuários, custo das mensagens e suporte necessário.

## Análise FOFA (SWOT)

### Forças

- Posicionamento vertical claro: uma solução criada especificamente para oficinas de motocicletas.
- Proposta de valor fácil de comunicar: organizar a operação da oficina e manter o cliente conectado à manutenção da moto.
- Produto com utilidade para a oficina e para o motociclista, criando valor nos dois lados da relação comercial.
- Portal do cliente que amplia a transparência e diferencia a oficina no atendimento.
- Histórico digital da motocicleta que pode acompanhar o cliente durante toda a vida útil do veículo.
- Integração do fluxo comercial e operacional: cliente, moto, orçamento, OS, serviços, peças, pagamento e pós-venda.
- Aprovação digital de orçamentos, reduzindo atrito e acelerando a autorização do serviço.
- Relatórios e PDFs que ajudam a oficina a demonstrar profissionalismo e valor entregue.
- Base para relacionamento recorrente por revisões, lembretes e manutenção preventiva.
- Possibilidade de monetização por assinatura, planos, implantação, suporte e serviços adicionais.
- Operação inicial enxuta, com potencial de atender oficinas pequenas, redes e frotas.

### Fraquezas

- Marca ainda em fase de construção e com pouco reconhecimento fora do ambiente inicial.
- Processo comercial, canais de vendas e estratégia de aquisição de oficinas ainda precisam ser estruturados.
- Modelo de preços e disposição a pagar ainda dependem de entrevistas, pilotos e validação em campo.
- Ausência inicial de uma base ampla de clientes pagantes e de cases comerciais publicados.
- Equipe e capacidade de suporte podem ser limitadas durante a fase de expansão.
- A adoção exige mudança de hábito em oficinas acostumadas a papel, planilhas e mensagens dispersas.
- O valor percebido depende de a oficina manter os dados dos atendimentos atualizados.
- O negócio começa concentrado em um nicho específico, o que reduz o mercado inicial endereçável.
- Parcerias comerciais e canais de distribuição ainda precisam ser desenvolvidos.
- Indicadores de negócio, como churn, CAC, LTV, conversão e retenção, ainda precisam ser medidos de forma contínua.

### Oportunidades

- Digitalização de milhares de oficinas pequenas e médias que ainda operam com papel, planilhas ou conversas isoladas.
- Crescimento da frota de motocicletas e da demanda por manutenção frequente e previsível.
- Mercado pouco atendido por soluções verticais que entendam a rotina específica de motos.
- Venda de módulos adicionais para manutenção preventiva, campanhas, relatórios, pagamentos e comunicação.
- Recuperação de clientes inativos por lembretes e campanhas de revisão, criando receita para a oficina e para a plataforma.
- Integração comercial com WhatsApp Business, e-mail, Telegram e outros canais de relacionamento.
- Aplicativo ou carteira digital de manutenção como produto premium ou white-label.
- Parcerias com lojas de peças, distribuidores, seguradoras, clubes de motociclistas e concessionárias.
- Programas para redes de oficinas e franquias que precisam padronizar atendimento e histórico.
- Expansão para frotas de entregadores, locadoras, empresas de logística e negócios com motos próprias.
- Uso de indicadores agregados para ajudar oficinas a melhorar produtividade, recorrência e ticket médio.
- Expansão regional por representantes, associações do setor e parceiros de implantação.

### Ameaças

- Concorrência de ERPs generalistas, sistemas especializados, aplicativos baratos e soluções desenvolvidas pelas próprias redes.
- Resistência de oficinas que já investiram tempo e dinheiro em ferramentas concorrentes.
- Sensibilidade a preço em oficinas pequenas e dificuldade de demonstrar retorno logo no início da contratação.
- Baixa adesão de equipes que não incorporarem o registro digital à rotina diária.
- Dificuldade de alcançar o decisor em um mercado fragmentado e com vendas muito baseadas em indicação.
- Mudanças no comportamento do consumidor, que pode preferir resolver tudo por telefone ou WhatsApp.
- Aumento do custo ou alteração das regras comerciais de canais de comunicação utilizados no relacionamento.
- Entrada de grandes plataformas automotivas no segmento de motocicletas.
- Concentração de clientes em poucos grupos ou redes, aumentando o poder de negociação desses compradores.
- Cenários econômicos adversos que reduzam investimentos das oficinas em software e marketing.
- Falta de diferenciação caso a comunicação comercial apresente o produto apenas como um cadastro de ordens de serviço.

## Conclusões estratégicas

### Conclusão do diagnóstico

O Conect Oficina possui uma base funcional coerente com o problema e tem potencial para se tornar um produto vertical de relacionamento entre oficinas de motos e seus clientes. O principal diferencial não deve ser apenas “controlar ordens de serviço”, pois isso pode ser comparado a qualquer sistema de gestão. O diferencial deve ser o **histórico digital da motocicleta combinado com comunicação preventiva e recorrência de atendimento**.

O sistema deve ser apresentado como uma plataforma que acompanha a motocicleta antes, durante e depois da passagem pela oficina:

1. a oficina cadastra o cliente, a moto e a necessidade;
2. cria o orçamento e a ordem de serviço;
3. registra serviços, peças, quilometragem, fotos e observações;
4. informa o cliente e coleta aprovação;
5. entrega um histórico claro do atendimento;
6. calcula ou agenda a próxima manutenção;
7. envia lembretes pelo canal escolhido;
8. converte o lembrete em um novo atendimento.

Esse ciclo transforma um atendimento pontual em relacionamento recorrente e gera valor tanto operacional quanto comercial.

### Recomendação de posicionamento

O posicionamento recomendado é:

> **Conect Oficina: o sistema que organiza a oficina e mantém a motocicleta do cliente sempre conectada à manutenção certa.**

Mensagem para oficinas:

> Organize sua operação, reduza esquecimentos e faça seus clientes voltarem no momento certo.

Mensagem para motociclistas:

> Consulte tudo o que foi feito na sua moto e receba o próximo cuidado antes de virar um problema.

### Prioridades de evolução

#### Fase 1 — Produto mínimo comercializável

- transformar a aplicação em multiempresa, isolando os dados de cada oficina;
- criar onboarding simples para uma nova oficina;
- melhorar permissões por perfil;
- trocar a chave secreta fixa por configuração segura;
- separar configuração de desenvolvimento e produção;
- criar backup e restauração documentados;
- garantir cadastro completo de serviços, peças, quilometragem e datas;
- validar o fluxo completo de OS com cinco oficinas piloto.

#### Fase 2 — Relacionamento e retenção

- criar regras de manutenção por tempo e quilometragem;
- permitir configurar lembretes de revisão, óleo, pneus, freios e itens recorrentes;
- disponibilizar histórico de campanhas e mensagens enviadas;
- implementar consentimento e descadastro de comunicações;
- oferecer notificações por Telegram e e-mail de forma confiável;
- integrar WhatsApp Business pela API oficial;
- medir abertura, resposta, aprovação e retorno do cliente.

#### Fase 3 — Aplicativo e inteligência operacional

- lançar aplicativo ou PWA instalável para clientes;
- adicionar notificações push;
- permitir anexar fotos, notas e documentos da motocicleta;
- criar carteira digital de manutenção;
- fornecer indicadores de faturamento, retorno, ticket médio e clientes inativos;
- sugerir a próxima manutenção com base em histórico, tempo e quilometragem;
- criar aplicativo ou painel otimizado para mecânicos em serviço.

#### Fase 4 — Escala SaaS

- cobrança recorrente e gestão de planos;
- suporte multiunidade e redes de oficinas;
- importação de dados de planilhas e sistemas antigos;
- API pública e webhooks;
- central de auditoria, monitoramento e métricas;
- documentação de privacidade, termos de uso e processos LGPD;
- programa de parceiros e marketplace de serviços/peças.

### Indicadores que devem ser acompanhados

Para validar a startup, recomenda-se medir:

- oficinas cadastradas e oficinas ativas;
- tempo até o primeiro atendimento registrado;
- quantidade de OS por oficina;
- percentual de OS com serviço, peça, data e quilometragem completos;
- clientes convidados para o portal;
- clientes que acessaram o histórico;
- taxa de aprovação de orçamentos;
- taxa de abertura e resposta das notificações;
- clientes que retornaram após um lembrete;
- intervalo médio entre manutenções;
- receita recorrente mensal;
- custo de aquisição por oficina;
- cancelamento de planos;
- satisfação da oficina e do cliente final.

### Decisão final

O projeto deve seguir como uma **plataforma SaaS vertical para oficinas de motocicletas**, começando pelo núcleo já existente de clientes, veículos, ordens de serviço, portal e relatórios. A prioridade não é criar muitos módulos isolados, mas fechar o ciclo de valor:

```text
Cadastro → Atendimento → Registro técnico → Transparência → Lembrete → Retorno
```

Se o produto executar esse ciclo com simplicidade, segurança e comunicação confiável, poderá se diferenciar de um sistema comum de OS e se tornar uma ferramenta de fidelização e crescimento para oficinas de motos.

Antes de uma expansão comercial ampla, é necessário concluir a preparação para produção, principalmente multiempresa, segurança, LGPD, integrações oficiais, cobrança e testes com oficinas reais. A recomendação é validar o produto com um grupo pequeno de oficinas-piloto, medir o retorno dos lembretes e somente depois ampliar os planos e canais.
