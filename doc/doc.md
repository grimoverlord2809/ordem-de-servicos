## Sistema de Ordem de Serviço — Oficina de Motos

Na rota:

`http://127.0.0.1:5000/ordem-servico`

criar uma página completa para gerenciamento de **Ordens de Serviço (OS)** da oficina de motos.

A página deverá funcionar como o painel central do módulo, permitindo visualizar, pesquisar, filtrar, criar, editar, acompanhar e finalizar todas as ordens de serviço.

O sistema deve ter uma interface moderna, profissional e responsiva, com foco em facilidade de uso para recepcionistas, mecânicos e administradores.

---

# 1. Dashboard da Ordem de Serviço

No topo da página apresentar indicadores resumidos:

* **Total de OS**
* **Aguardando orçamento**
* **Orçamento enviado**
* **Aguardando aprovação**
* **OS aprovadas**
* **Em execução**
* **Aguardando peças**
* **Finalizadas**
* **Entregues**
* **Canceladas**

Os indicadores devem ser clicáveis e funcionar como filtros rápidos.

Exemplo:

> 🟠 8 Aguardando aprovação
> 🔵 5 Em execução
> 🟢 12 Finalizadas
> 🔴 2 Canceladas

---

# 2. Ações principais

Criar botões de ação de destaque:

### + Nova Ordem de Serviço

Abrir o cadastro de uma nova OS.

### Novo Orçamento

Permitir criar um orçamento sem necessariamente iniciar imediatamente uma OS.

### Clientes

Acessar o cadastro e histórico dos clientes.

### Motos

Consultar as motocicletas cadastradas.

### Serviços

Gerenciar serviços oferecidos pela oficina.

### Peças

Consultar peças e estoque.

### Relatórios

Acessar relatórios relacionados às ordens de serviço.

---

# 3. Lista de Ordens de Serviço

Abaixo dos indicadores apresentar a listagem de todas as OS.

Colunas sugeridas:

| Campo     | Descrição                  |
| --------- | -------------------------- |
| Nº OS     | Número identificador da OS |
| Data      | Data de abertura           |
| Cliente   | Nome do cliente            |
| Telefone  | Telefone do cliente        |
| Moto      | Marca/modelo               |
| Placa     | Placa da moto              |
| Serviço   | Resumo do serviço          |
| Mecânico  | Responsável                |
| Status    | Situação atual             |
| Valor     | Valor total                |
| Pagamento | Situação financeira        |
| Ações     | Operações disponíveis      |

A tabela deverá possuir:

* pesquisa por texto;
* filtros;
* ordenação;
* paginação;
* quantidade de registros por página;
* visualização em tabela;
* visualização em cards no mobile.

---

# 4. Pesquisa

Permitir pesquisar por:

* número da OS;
* nome do cliente;
* CPF/CNPJ;
* telefone;
* placa;
* modelo da moto;
* número do chassi;
* mecânico;
* serviço.

A pesquisa deve funcionar de forma dinâmica, sem necessidade de recarregar toda a página.

---

# 5. Filtros

Criar filtros para:

### Status

* Todos
* Orçamento
* Aguardando aprovação
* Aprovada
* Em execução
* Aguardando peças
* Aguardando retirada
* Finalizada
* Entregue
* Cancelada

### Período

* Hoje
* Ontem
* Últimos 7 dias
* Últimos 30 dias
* Este mês
* Mês anterior
* Personalizado

### Mecânico

Selecionar o responsável pela execução.

### Forma de pagamento

* Dinheiro
* PIX
* Cartão de débito
* Cartão de crédito
* Transferência
* Outro

### Situação financeira

* Pendente
* Parcialmente pago
* Pago
* Estornado

Criar também o botão:

**Limpar filtros**

Ao limpar, todos os filtros deverão retornar aos valores padrão.

---

# 6. Nova Ordem de Serviço

Ao clicar em **Nova Ordem de Serviço**, abrir uma tela ou modal estruturado por etapas.

## Etapa 1 — Cliente

Permitir:

* selecionar cliente existente;
* pesquisar cliente;
* cadastrar novo cliente;
* nome;
* CPF/CNPJ;
* telefone;
* WhatsApp;
* e-mail;
* endereço.

Após selecionar o cliente, mostrar suas informações resumidas e seu histórico de serviços.

---

# 7. Etapa 2 — Motocicleta

Selecionar uma moto já cadastrada ou cadastrar uma nova.

Dados:

* marca;
* modelo;
* versão;
* ano;
* cor;
* placa;
* RENAVAM;
* chassi;
* quilometragem atual;
* combustível;
* observações.

Ao selecionar a moto, mostrar:

**Histórico da motocicleta**

* quantidade de OS;
* último serviço;
* última quilometragem;
* serviços realizados;
* peças substituídas;
* valores anteriores.

---

# 8. Etapa 3 — Entrada da motocicleta

Registrar as condições da moto no momento da entrada.

Campos:

* quilometragem;
* nível de combustível;
* data/hora de entrada;
* responsável pelo recebimento;
* previsão de entrega;
* chave entregue;
* quantidade de chaves;
* acessórios deixados na moto;
* observações.

Criar checklist:

* ☐ Retrovisores
* ☐ Farol
* ☐ Lanterna
* ☐ Setas
* ☐ Painel
* ☐ Pneus
* ☐ Freios
* ☐ Carenagem
* ☐ Banco
* ☐ Escapamento
* ☐ Guidão
* ☐ Outros

---

# 9. Registro fotográfico

Permitir anexar fotos da motocicleta no momento da entrada.

Categorias:

* Frente
* Traseira
* Lateral direita
* Lateral esquerda
* Painel
* Quilometragem
* Danos existentes
* Outros

As fotos deverão ficar vinculadas à OS.

---

# 10. Diagnóstico

Criar área para o mecânico registrar:

### Reclamação do cliente

Exemplo:

> Cliente informa que a moto está falhando ao acelerar.

### Diagnóstico técnico

Campo de texto para detalhar o problema identificado.

### Causa identificada

Registrar a causa do problema.

### Solução recomendada

Descrever o reparo recomendado.

---

# 11. Serviços

Permitir adicionar vários serviços à OS.

Cada serviço deverá possuir:

* serviço;
* descrição;
* quantidade;
* valor unitário;
* desconto;
* valor total;
* mecânico responsável;
* observações.

Exemplo:

> Troca de óleo — R$ 80,00
> Regulagem de corrente — R$ 50,00
> Revisão do sistema de freios — R$ 120,00

Permitir:

* adicionar;
* editar;
* remover;
* aplicar desconto;
* alterar quantidade.

---

# 12. Peças e produtos

Permitir adicionar peças utilizadas na OS.

Campos:

* produto;
* código;
* quantidade;
* estoque disponível;
* valor unitário;
* desconto;
* valor total.

O sistema deverá consultar o estoque antes de permitir a utilização da peça.

Quando uma peça for efetivamente utilizada, registrar a movimentação correspondente no estoque.

Não realizar baixa definitiva apenas pela criação do orçamento.

A baixa deverá ocorrer conforme a regra definida para o momento de utilização/aprovação da peça.

---

# 13. Orçamento

A OS deverá possuir um orçamento detalhado.

Mostrar:

### Serviços

Subtotal dos serviços.

### Peças

Subtotal das peças.

### Descontos

Desconto aplicado.

### Acréscimos

Caso existam.

### Total

**R$ 0,00**

Permitir:

* gerar orçamento;
* editar orçamento;
* imprimir;
* gerar PDF;
* enviar ao cliente;
* registrar aprovação;
* registrar reprovação;
* registrar observação do cliente.

---

# 14. Aprovação do orçamento

O sistema deverá registrar:

* data da aprovação;
* horário;
* usuário responsável;
* forma de aprovação;
* observação.

Possíveis situações:

* Aguardando aprovação
* Aprovado
* Reprovado
* Aprovado parcialmente

Se o cliente aprovar somente parte dos serviços, permitir selecionar quais itens foram aprovados.

---

# 15. Orçamento enviado ao cliente

Permitir enviar o orçamento por:

* WhatsApp;
* e-mail;
* impressão;
* PDF.

Criar um histórico:

> 18/09/2026 10:30 — Orçamento enviado para o cliente.

Registrar também:

* usuário que enviou;
* data/hora;
* canal utilizado.

---

# 16. Execução do serviço

Após aprovação, permitir iniciar a execução.

Status:

**Em execução**

Registrar:

* mecânico responsável;
* data/hora de início;
* serviços realizados;
* peças utilizadas;
* observações;
* problemas adicionais encontrados.

---

# 17. Serviços adicionais

Durante a manutenção, o mecânico poderá identificar novos problemas.

Criar ação:

### + Adicionar serviço adicional

O sistema deverá criar um novo orçamento complementar.

O serviço adicional deverá passar novamente pelo processo de aprovação do cliente antes de ser executado, conforme configuração da oficina.

---

# 18. Controle de peças

Mostrar:

* peças previstas;
* peças aprovadas;
* peças utilizadas;
* peças pendentes;
* peças devolvidas.

Registrar cada movimentação.

Exemplo:

> Pastilha de freio
> Prevista: 1
> Utilizada: 1
> Estoque: baixada

---

# 19. Checklist de manutenção

Criar checklist configurável.

Exemplo:

### Motor

* ☐ Óleo
* ☐ Filtro de óleo
* ☐ Vela
* ☐ Sistema de arrefecimento
* ☐ Vazamentos

### Freios

* ☐ Pastilhas
* ☐ Disco
* ☐ Fluido
* ☐ Sistema hidráulico

### Transmissão

* ☐ Corrente
* ☐ Coroa
* ☐ Pinhão
* ☐ Regulagem

### Elétrica

* ☐ Bateria
* ☐ Farol
* ☐ Lanterna
* ☐ Setas
* ☐ Buzina

Permitir marcar:

* OK
* Necessita atenção
* Necessita substituição
* Não se aplica

---

# 20. Controle de andamento

A OS deverá possuir uma linha do tempo.

Exemplo:

**18/09 08:30**
OS aberta.

**18/09 08:45**
Moto recebida.

**18/09 09:10**
Diagnóstico iniciado.

**18/09 09:40**
Orçamento criado.

**18/09 10:00**
Orçamento enviado ao cliente.

**18/09 10:30**
Orçamento aprovado.

**18/09 10:40**
Serviço iniciado.

**18/09 14:30**
Serviço finalizado.

**18/09 15:00**
Moto entregue.

Toda alteração importante deverá gerar um registro no histórico.

---

# 21. Controle de status

Implementar fluxo de status:

```text
Orçamento
   ↓
Aguardando aprovação
   ↓
Aprovada
   ↓
Em execução
   ↓
Aguardando peças
   ↓
Serviço concluído
   ↓
Aguardando retirada
   ↓
Entregue
```

Também permitir:

```text
Cancelada
```

O sistema deverá impedir transições incompatíveis e registrar quem realizou cada alteração.

---

# 22. Entrega da motocicleta

Antes da entrega, apresentar um resumo:

### Cliente

Nome e telefone.

### Motocicleta

Marca, modelo e placa.

### Serviços realizados

Lista completa.

### Peças substituídas

Lista completa.

### Valores

Subtotal, desconto e total.

### Pagamento

Situação financeira.

Registrar:

* data/hora da entrega;
* responsável pela entrega;
* responsável pela retirada;
* observações;
* assinatura do cliente.

---

# 23. Pagamento

Permitir registrar pagamentos:

* PIX;
* dinheiro;
* débito;
* crédito;
* transferência;
* outras formas.

Permitir pagamento parcial.

Exemplo:

**Total:** R$ 850,00
**Pago:** R$ 500,00
**Restante:** R$ 350,00

Controlar automaticamente:

* pendente;
* parcialmente pago;
* pago;
* estornado.

---

# 24. Nota e documentos

Permitir anexar à OS:

* orçamento;
* nota fiscal;
* comprovante de pagamento;
* documentos;
* fotos;
* outros arquivos.

Todos os arquivos deverão ficar vinculados à respectiva OS.

---

# 25. Impressão

Criar impressão profissional da OS contendo:

* dados da oficina;
* número da OS;
* cliente;
* motocicleta;
* diagnóstico;
* serviços;
* peças;
* valores;
* condições;
* observações;
* assinatura do cliente;
* assinatura do responsável.

Também permitir gerar PDF.

---

# 26. Histórico do cliente

Na página do cliente, mostrar todas as OS relacionadas.

Exemplo:

| OS      | Data       | Moto         | Serviço |  Valor | Status   |
| ------- | ---------- | ------------ | ------- | -----: | -------- |
| #000125 | 18/09/2026 | Honda CG 160 | Revisão | R$ 650 | Entregue |
| #000098 | 10/06/2026 | Honda CG 160 | Freios  | R$ 320 | Entregue |

---

# 27. Histórico da motocicleta

Cada motocicleta deverá possuir seu próprio histórico.

Mostrar:

* todas as OS;
* quilometragem;
* serviços;
* peças substituídas;
* problemas encontrados;
* valores;
* datas;
* mecânicos responsáveis.

Isso permitirá consultar toda a manutenção realizada naquela moto.

---

# 28. Ações disponíveis na listagem

Cada OS deverá possuir um menu de ações:

* Visualizar
* Editar
* Continuar OS
* Gerar orçamento
* Imprimir
* Gerar PDF
* Enviar orçamento
* Alterar status
* Adicionar serviço
* Adicionar peça
* Registrar pagamento
* Adicionar fotos
* Ver histórico
* Duplicar OS
* Cancelar

Ações destrutivas deverão exigir confirmação.

---

# 29. Visualização detalhada da OS

Ao abrir uma OS, criar uma página completa contendo abas:

### Resumo

Informações gerais da OS.

### Cliente

Dados do cliente.

### Motocicleta

Dados da moto.

### Diagnóstico

Problema e diagnóstico técnico.

### Serviços

Serviços executados.

### Peças

Peças utilizadas.

### Orçamento

Valores e aprovação.

### Checklist

Checklist da manutenção.

### Fotos

Registro fotográfico.

### Pagamentos

Histórico financeiro.

### Documentos

Arquivos anexados.

### Histórico

Linha do tempo de alterações.

---

# 30. Alertas

O sistema deverá apresentar alertas para situações importantes:

* orçamento aguardando aprovação;
* peça sem estoque;
* OS parada há muito tempo;
* prazo de entrega próximo;
* prazo de entrega ultrapassado;
* pagamento pendente;
* serviço adicional aguardando aprovação;
* moto aguardando retirada.

---

# 31. Controle de prazos

Registrar:

* data de abertura;
* previsão de diagnóstico;
* previsão de início;
* previsão de conclusão;
* data real de conclusão;
* data de entrega.

Destacar OS atrasadas.

---

# 32. Responsabilidade e auditoria

Todas as ações importantes deverão registrar:

* usuário;
* data;
* horário;
* ação realizada;
* informação anterior;
* nova informação.

Exemplo:

> João alterou o status de "Aguardando aprovação" para "Aprovada" em 18/09/2026 às 10:42.

---

# 33. Permissões

Preparar o sistema para trabalhar com diferentes perfis:

### Administrador

Acesso completo.

### Recepção

Clientes, motos, abertura de OS, orçamento e entrega.

### Mecânico

Diagnóstico, serviços, checklist, peças e andamento da execução.

### Financeiro

Pagamentos, valores e relatórios financeiros.

Cada perfil deverá visualizar somente as funcionalidades permitidas.

---

# 34. Relatórios

Criar módulo de relatórios com:

* OS por período;
* faturamento;
* serviços mais realizados;
* peças mais utilizadas;
* clientes;
* motos;
* mecânicos;
* OS canceladas;
* OS finalizadas;
* OS em aberto;
* serviços adicionais;
* ticket médio;
* formas de pagamento;
* valores pendentes.

Permitir exportar os resultados.

---

# 35. Indicadores financeiros

No dashboard apresentar:

* faturamento do dia;
* faturamento da semana;
* faturamento do mês;
* valor em aberto;
* valor recebido;
* descontos concedidos;
* quantidade de OS;
* ticket médio.

---

# 36. Status visual

Utilizar cores e badges para facilitar a identificação.

Exemplo:

* 🟡 Orçamento
* 🟠 Aguardando aprovação
* 🔵 Aprovada
* 🟣 Em execução
* 🟤 Aguardando peças
* 🟢 Finalizada
* 🟢 Entregue
* 🔴 Cancelada

As cores devem manter boa acessibilidade e contraste.

---

# 37. Interface

A interface deverá utilizar uma identidade visual profissional para uma **oficina de motos**, utilizando principalmente:

* vermelho como cor de destaque;
* branco;
* tons escuros para elementos estruturais;
* cinza para informações secundárias.

O vermelho deve ser utilizado principalmente para:

* botões principais;
* indicadores importantes;
* status de atenção;
* elementos de destaque.

Evitar utilizar vermelho em excesso para não prejudicar a hierarquia visual.

A interface deverá ser:

* moderna;
* limpa;
* responsiva;
* rápida;
* intuitiva;
* adequada para desktop, tablet e celular.

---

# 38. Experiência mobile

No celular:

* transformar a tabela em cards;
* manter o botão **+ Nova OS** sempre acessível;
* permitir ações rápidas;
* utilizar menus compactos;
* facilitar consulta de placa e cliente;
* permitir anexar fotos diretamente pela câmera;
* adaptar formulários para telas pequenas.

---

# 39. Numeração da OS

Criar numeração automática e sequencial.

Exemplo:

```text
OS-2026-000001
OS-2026-000002
OS-2026-000003
```

O número deverá ser único.

---

# 40. Regras importantes

O sistema deverá:

* impedir OS duplicada indevidamente;
* impedir utilização de peça sem estoque disponível;
* preservar histórico das alterações;
* não apagar definitivamente registros que já possuam movimentações;
* exigir confirmação para cancelamento;
* registrar usuário e data/hora das alterações;
* preservar os dados financeiros;
* manter rastreabilidade das peças;
* manter histórico completo da motocicleta;
* validar os dados antes de salvar;
* informar erros de forma clara ao usuário.

---

# 41. Experiência geral

O fluxo principal deverá ser simples:

```text
Cliente
   ↓
Motocicleta
   ↓
Entrada
   ↓
Diagnóstico
   ↓
Orçamento
   ↓
Aprovação
   ↓
Execução
   ↓
Checklist
   ↓
Peças + Serviços
   ↓
Finalização
   ↓
Pagamento
   ↓
Entrega
```

O objetivo é que toda a vida útil da ordem de serviço seja controlada pelo sistema, desde a chegada da motocicleta até sua entrega ao cliente.

---

# 42. Estrutura da página `/ordem-servico`

A página principal deverá seguir aproximadamente esta estrutura:

```text
┌─────────────────────────────────────────────────────────────┐
│ Ordem de Serviço                         [+ Nova OS]         │
│ Gestão completa das ordens de serviço                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│ [ Total ] [ Orçamento ] [ Aprovação ] [ Execução ]          │
│ [ Finalizadas ] [ Entregues ] [ Canceladas ]                │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│ 🔎 Pesquisar OS, cliente, placa...                           │
│                                                             │
│ [Status] [Período] [Mecânico] [Pagamento] [Limpar filtros]  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│ Nº OS | Cliente | Moto | Placa | Mecânico | Status | Valor │
│                                                             │
│ #0001 | João    | CG   | ABC1  | Carlos   | Execução | ... │
│ #0002 | Maria   | Biz  | XYZ2  | Pedro    | Aprovada | ... │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

A partir dessa página, o usuário deverá conseguir acessar praticamente todas as operações relacionadas às ordens de serviço sem precisar navegar por várias telas diferentes.


# Portal do Cliente e Histórico de Manutenção

Além do módulo interno de Ordem de Serviço, o sistema deverá possuir uma área exclusiva para o **cliente acompanhar suas motocicletas, ordens de serviço, orçamentos, serviços realizados, documentos, quilometragem e próximas manutenções**.

O objetivo é permitir que o cliente tenha acesso transparente a todo o histórico de suas motocicletas e receba notificações automáticas durante todo o processo de atendimento.

---

# 1. Acesso do cliente

Criar uma página exclusiva para o cliente acessar suas informações.

Exemplo de rota:

`/cliente`

ou

`/portal-cliente`

A tela inicial deverá solicitar:

### CPF

Campo para CPF do cliente.

### Placa da motocicleta

Campo para placa da moto.

Botão:

**Consultar minha motocicleta**

O sistema deverá validar os dois dados antes de liberar o acesso.

Não exibir nenhuma informação caso CPF e placa não correspondam.

---

# 2. Segurança do acesso

O CPF + placa deverá ser utilizado somente para localizar o cadastro inicial.

Após a validação, o sistema deverá criar uma sessão segura para o cliente.

Não solicitar CPF e placa novamente a cada página.

Para aumentar a segurança, poderá ser implementado posteriormente:

* código de verificação enviado por WhatsApp;
* código enviado por SMS;
* código enviado por e-mail;
* autenticação por link temporário;
* senha do cliente.

Nunca exibir CPF completo ou informações sensíveis desnecessariamente.

---

# 3. Dashboard do cliente

Após o acesso, apresentar um painel simples e intuitivo.

Exemplo:

```text
Olá, João!

Suas motocicletas
────────────────────────────────

🏍 Honda CG 160
ABC1D23
8.450 km

Status:
Nenhum serviço em andamento

────────────────────────────────

🏍 Yamaha Fazer 250
XYZ4E56
21.320 km

🔵 OS #000125
Revisão em andamento
```

Apresentar também:

* quantidade de motos cadastradas;
* OS em andamento;
* últimos serviços;
* próximas manutenções;
* alertas;
* documentos disponíveis.

---

# 4. Minhas motocicletas

O cliente poderá visualizar todas as motocicletas vinculadas ao seu CPF.

Cada moto deverá apresentar:

* marca;
* modelo;
* versão;
* ano;
* cor;
* placa;
* quilometragem atual;
* data da última manutenção;
* próxima manutenção recomendada;
* quantidade de OS;
* histórico de serviços.

Exemplo:

```text
Honda CG 160 Fan
Placa: ABC1D23
Ano: 2024
Quilometragem: 8.450 km

Última manutenção:
10/09/2026

Próxima revisão:
10.000 km
```

---

# 5. Detalhes da motocicleta

Criar uma página exclusiva para cada motocicleta.

Abas:

### Resumo

Informações atuais da moto.

### Histórico

Todas as manutenções realizadas.

### Ordens de Serviço

Todas as OS vinculadas.

### Peças

Peças substituídas.

### Serviços

Serviços executados.

### Quilometragem

Histórico de quilometragem.

### Documentos

Documentos relacionados à moto.

### Próximas manutenções

Serviços preventivos previstos.

---

# 6. Acompanhamento da Ordem de Serviço

O cliente poderá acompanhar uma OS em tempo real.

Exemplo:

```text
OS #000125

Honda CG 160
ABC1D23

━━━━━━━━━━━━━━━━━━━━

✓ Moto recebida
✓ Diagnóstico realizado
✓ Orçamento elaborado
✓ Orçamento aprovado
● Serviço em execução
○ Finalização
○ Entrega
```

Cada etapa deverá possuir:

* status;
* data;
* horário;
* descrição;
* observação quando necessário.

---

# 7. Linha do tempo da OS

Criar uma timeline detalhada.

Exemplo:

### 08:30

🏍 Motocicleta recebida

> Sua motocicleta foi recebida pela oficina.

### 09:15

🔧 Diagnóstico iniciado

> Nossa equipe iniciou a avaliação da motocicleta.

### 10:20

📋 Orçamento disponível

> O orçamento foi elaborado e está aguardando sua aprovação.

### 10:35

✅ Orçamento aprovado

> O orçamento foi aprovado e o serviço será iniciado.

### 11:00

🔧 Serviço iniciado

> Os serviços aprovados foram iniciados.

### 14:30

🏁 Serviço finalizado

> Os serviços foram concluídos.

### 15:00

🏍 Moto disponível para retirada

> Sua motocicleta está pronta para ser retirada.

---

# 8. Bot de notificações

O sistema deverá possuir um serviço de notificações automáticas para o cliente.

O bot deverá enviar mensagens sempre que ocorrerem eventos importantes.

Canais que poderão ser utilizados:

* WhatsApp;
* Telegram;
* e-mail;
* SMS, caso configurado.

O sistema deverá permitir configurar quais eventos geram notificações.

---

# 9. Notificação de entrada

Quando a motocicleta for recebida:

> Olá, João!
> Sua motocicleta Honda CG 160, placa ABC1D23, foi recebida em nossa oficina.
>
> OS: #000125
> Quilometragem registrada: 8.450 km
>
> Em breve iniciaremos o diagnóstico.

---

# 10. Notificação de diagnóstico

Após o diagnóstico:

> Olá, João!
>
> O diagnóstico da sua Honda CG 160 foi concluído.
>
> Identificamos alguns serviços necessários e estamos preparando o orçamento.
>
> Assim que estiver disponível, enviaremos para sua aprovação.

---

# 11. Notificação de orçamento

Quando o orçamento estiver disponível:

> Olá, João!
>
> O orçamento da OS #000125 está disponível.
>
> Total: R$ 850,00
>
> Acesse o portal para consultar os serviços e peças detalhadamente e realizar a aprovação.

Criar um link seguro para acesso ao orçamento.

---

# 12. Aprovação do orçamento

O cliente deverá conseguir visualizar:

### Serviços

* descrição;
* quantidade;
* valor;
* observações.

### Peças

* peça;
* quantidade;
* valor;
* observações.

### Resumo

```text
Serviços:       R$ 500,00
Peças:          R$ 400,00
Desconto:       R$ 50,00
────────────────────────
Total:          R$ 850,00
```

Botões:

**Aprovar orçamento**

**Recusar orçamento**

**Solicitar esclarecimento**

---

# 13. Aprovação parcial

Permitir que o cliente aprove somente determinados itens.

Exemplo:

```text
☑ Troca de óleo
☑ Pastilha de freio
☐ Troca de pneu
☑ Regulagem de corrente
```

O sistema deverá registrar exatamente quais itens foram aprovados.

---

# 14. Registro da aprovação

Ao aprovar:

* data;
* horário;
* cliente;
* itens aprovados;
* IP/sessão, quando aplicável;
* canal utilizado;
* observação.

Registrar tudo no histórico da OS.

---

# 15. Notificação de serviço iniciado

Quando a oficina iniciar a execução:

> Olá, João!
>
> O serviço da sua Honda CG 160 foi iniciado.
>
> OS #000125
>
> Nossa equipe já está trabalhando na motocicleta.

---

# 16. Notificação de problema adicional

Caso seja identificado um problema adicional:

> Durante a manutenção da sua motocicleta identificamos uma necessidade adicional.
>
> Serviço: Substituição da pastilha traseira
>
> Valor adicional: R$ 180,00
>
> Acesse o portal para visualizar os detalhes e decidir se deseja autorizar o serviço.

O sistema deverá aguardar a aprovação do cliente antes de executar o serviço adicional, conforme configuração da oficina.

---

# 17. Notificação de serviço concluído

Quando finalizar:

> Olá, João!
>
> Os serviços da sua Honda CG 160 foram concluídos.
>
> OS #000125
>
> A motocicleta está pronta para retirada.
>
> Valor final: R$ 850,00

---

# 18. Notificação de pagamento

Após registrar o pagamento:

> Pagamento confirmado!
>
> OS #000125
>
> Valor recebido: R$ 850,00
>
> Obrigado pela preferência.

---

# 19. Notificação de entrega

Após entregar:

> Sua motocicleta foi entregue com sucesso.
>
> OS #000125
>
> Quilometragem na entrega: 8.462 km
>
> O histórico completo dos serviços realizados já está disponível no seu portal.

---

# 20. Documentação completa da OS

O cliente deverá poder solicitar e consultar a documentação completa de uma OS.

Criar botão:

**Solicitar documentação completa**

A documentação poderá incluir:

* ordem de serviço;
* orçamento;
* aprovação;
* diagnóstico;
* checklist;
* serviços realizados;
* peças substituídas;
* fotos de entrada;
* fotos durante o serviço;
* fotos de conclusão;
* comprovantes;
* pagamentos;
* observações;
* quilometragem de entrada;
* quilometragem de saída;
* data de entrada;
* data de conclusão;
* data de entrega.

---

# 21. Geração do histórico em PDF

Criar opção:

**Baixar histórico completo**

Gerar um PDF profissional contendo toda a manutenção da motocicleta.

Exemplo:

```text
HISTÓRICO DE MANUTENÇÃO

Cliente:
João da Silva

Motocicleta:
Honda CG 160 Fan

Placa:
ABC1D23

Chassi:
**************

────────────────────────

OS #000125
18/09/2026

Quilometragem:
8.450 km → 8.462 km

Serviços:
- Troca de óleo
- Regulagem de corrente
- Revisão dos freios

Peças:
- Óleo 10W30
- Filtro de óleo
- Pastilha de freio

Valor:
R$ 850,00

Status:
Concluída
```

---

# 22. Solicitação de documentação

O cliente poderá solicitar documentos antigos.

Exemplo:

```text
Solicitar documentação

OS: #000125

☑ Ordem de serviço
☑ Orçamento
☑ Checklist
☑ Fotos
☑ Peças
☑ Serviços
☑ Comprovante de pagamento

[Solicitar documentos]
```

O sistema deverá registrar a solicitação.

A oficina poderá:

* aprovar;
* gerar automaticamente;
* disponibilizar;
* enviar por e-mail;
* enviar pelo WhatsApp.

---

# 23. Histórico de quilometragem

A quilometragem deverá ser armazenada em todos os momentos relevantes.

Exemplo:

```text
10/01/2026 — 5.200 km
15/03/2026 — 6.100 km
20/06/2026 — 7.350 km
18/09/2026 — 8.450 km
```

O sistema deverá construir automaticamente o histórico.

---

# 24. Validação da quilometragem

O sistema deverá verificar inconsistências.

Exemplo:

Última quilometragem:

**8.450 km**

Novo registro:

**7.900 km**

Exibir alerta:

> A quilometragem informada é inferior ao último registro. Verifique o valor antes de continuar.

A alteração deverá exigir confirmação e ficar registrada no histórico.

---

# 25. Manutenção preventiva

Criar um sistema de manutenção preventiva.

Cada serviço poderá possuir regras de periodicidade.

Exemplo:

### Troca de óleo

A cada:

**5.000 km**

ou

**6 meses**

o que ocorrer primeiro.

### Filtro de óleo

A cada:

**10.000 km**

### Revisão

A cada:

**10.000 km**

ou período configurado.

---

# 26. Cálculo automático da próxima manutenção

Com base na quilometragem atual:

```text
Atual:
8.450 km

Troca de óleo:
Próxima em 10.000 km

Restam:
1.550 km
```

Também considerar tempo.

Exemplo:

```text
Última troca:
18/03/2026

Periodicidade:
6 meses

Próxima:
18/09/2026
```

---

# 27. Alertas para o cliente

O sistema deverá gerar alertas automáticos:

### Próximo da manutenção

> Sua motocicleta está próxima da próxima troca de óleo.

### Manutenção vencida

> A manutenção preventiva da sua motocicleta está pendente.

### Quilometragem atingida

> Sua motocicleta atingiu a quilometragem recomendada para a próxima revisão.

### Tempo atingido

> Já passou o período recomendado para a próxima manutenção.

---

# 28. Notificações inteligentes

O sistema deverá permitir configurar antecedência.

Exemplo:

### Troca de óleo

Notificar:

* 500 km antes;
* 100 km antes;
* no vencimento.

### Revisão

Notificar:

* 30 dias antes;
* 7 dias antes;
* no vencimento.

O administrador poderá alterar essas regras.

---

# 29. Histórico de peças

Para cada motocicleta guardar:

* peça instalada;
* fabricante;
* código;
* data;
* quilometragem;
* OS;
* quantidade;
* valor;
* fornecedor, quando aplicável.

Exemplo:

```text
Pastilha de freio
Instalada: 18/09/2026
Quilometragem: 8.450 km
OS: #000125
```

Isso permitirá prever futuras substituições.

---

# 30. Histórico de serviços

Guardar:

* serviço;
* data;
* quilometragem;
* OS;
* mecânico;
* observações;
* valor.

Exemplo:

```text
Troca de óleo
18/09/2026
8.450 km
OS #000125
```

---

# 31. Várias motocicletas por cliente

Um mesmo cliente poderá possuir várias motos.

Exemplo:

```text
João da Silva

Minhas motocicletas:

🏍 Honda CG 160
ABC1D23

🏍 Yamaha Fazer 250
XYZ4E56

🏍 Honda XRE 300
DEF7G89
```

O cliente poderá alternar entre elas.

---

# 32. Histórico geral do cliente

Criar também uma visão consolidada:

```text
Histórico do cliente

Total de motocicletas: 3
Total de OS: 18
Serviços realizados: 42
Última visita: 18/09/2026
```

Permitir filtrar o histórico por motocicleta.

---

# 33. Carteira de documentos

Criar uma área:

**Meus documentos**

Onde o cliente poderá encontrar:

* OS;
* orçamentos;
* notas;
* comprovantes;
* certificados;
* relatórios;
* históricos;
* documentos da motocicleta.

---

# 34. Solicitação de serviço

Além de acompanhar OS existentes, o cliente poderá solicitar um novo atendimento.

Criar botão:

**Solicitar serviço**

O cliente poderá informar:

* motocicleta;
* tipo de serviço;
* descrição do problema;
* quilometragem atual;
* preferência de data;
* fotos;
* observações.

Exemplo:

> Minha moto está apresentando dificuldade para ligar pela manhã.

A solicitação deverá chegar ao painel da oficina para análise.

---

# 35. Solicitação de agendamento

Permitir futuramente:

**Agendar manutenção**

O cliente poderá selecionar:

* motocicleta;
* serviço;
* data;
* horário disponível.

A oficina deverá confirmar o agendamento.

---

# 36. Lembretes automáticos

O sistema poderá enviar:

> Olá, João! Está chegando o momento da revisão da sua Honda CG 160. A última revisão foi realizada aos 5.000 km e sua moto está próxima dos 10.000 km.

Também:

> Sua troca de óleo está próxima. Deseja solicitar um novo atendimento?

O cliente poderá clicar:

**Agendar manutenção**

---

# 37. Feedback após a entrega

Após a OS ser encerrada, enviar uma mensagem:

> Como foi sua experiência com nosso atendimento?

Permitir avaliação:

⭐⭐⭐⭐⭐

E campo:

> Conte-nos como foi sua experiência.

Registrar a avaliação vinculada à OS.

---

# 38. Comunicação centralizada

Todas as mensagens deverão ser registradas no sistema.

Criar histórico:

```text
Comunicações

18/09 08:30
WhatsApp
OS recebida

18/09 10:20
WhatsApp
Orçamento enviado

18/09 10:35
Portal
Orçamento aprovado

18/09 11:00
WhatsApp
Serviço iniciado

18/09 14:30
WhatsApp
Serviço finalizado
```

---

# 39. Preferências de comunicação

O cliente poderá escolher quais canais deseja utilizar:

* ☑ WhatsApp
* ☑ E-mail
* ☐ SMS
* ☐ Telegram

Também poderá configurar categorias de notificações.

---

# 40. Controle de consentimento

O sistema deverá manter registro das preferências de comunicação do cliente e permitir que ele altere essas preferências.

O envio de mensagens deverá respeitar as configurações cadastradas.

---

# 41. Portal responsivo

O Portal do Cliente deverá ser pensado prioritariamente para celular.

O cliente deverá conseguir:

* consultar sua moto;
* acompanhar OS;
* aprovar orçamento;
* consultar documentos;
* baixar PDF;
* visualizar fotos;
* consultar histórico;
* solicitar serviços;
* acompanhar manutenção;

sem precisar utilizar computador.

---

# 42. QR Code

Cada OS poderá possuir um QR Code.

Ao escanear:

```text
QR CODE
    ↓
Portal da OS
    ↓
Autenticação
    ↓
Acompanhamento
```

O QR Code não deverá expor informações privadas diretamente.

---

# 43. Link seguro da OS

Ao enviar um orçamento ou atualização, gerar um link seguro para o cliente.

Exemplo:

```text
Sua OS está disponível para consulta.

[Ver minha OS]
```

O link deverá utilizar um token seguro e possuir validade/configuração adequada.

---

# 44. Dashboard de manutenção preventiva

No portal apresentar:

```text
MANUTENÇÕES

🟢 Troca de óleo
Próxima: 10.000 km
Faltam: 1.550 km

🟡 Revisão
Próxima: 10.000 km
Faltam: 1.550 km

🔴 Fluido de freio
Recomendado verificar
```

---

# 45. Histórico completo da motocicleta

A motocicleta deverá funcionar como um verdadeiro **prontuário de manutenção**.

Tudo deverá permanecer associado à moto:

```text
MOTOCICLETA
     │
     ├── Dados cadastrais
     │
     ├── Quilometragem
     │
     ├── Ordens de Serviço
     │      ├── OS 001
     │      ├── OS 015
     │      └── OS 125
     │
     ├── Serviços
     │
     ├── Peças
     │
     ├── Fotos
     │
     ├── Documentos
     │
     ├── Diagnósticos
     │
     └── Manutenções futuras
```

---

# 46. Integração com o sistema interno

O Portal do Cliente não deverá possuir informações independentes.

Ele deverá consumir os mesmos dados utilizados pelo sistema interno.

Quando o funcionário alterar:

```text
OS → Em execução
```

o cliente deverá visualizar:

```text
Sua motocicleta está em execução.
```

Quando:

```text
OS → Finalizada
```

o cliente deverá visualizar:

```text
Serviço finalizado.
```

Quando:

```text
Pagamento → Pago
```

o cliente deverá visualizar:

```text
Pagamento confirmado.
```

Dessa forma, o sistema terá uma única fonte de dados.

---

# 47. Arquitetura geral

O sistema deverá ser estruturado em três grandes áreas:

```text
┌──────────────────────────────────────────────┐
│              SISTEMA DA OFICINA              │
│                                              │
│ Clientes                                     │
│ Motocicletas                                 │
│ Ordens de Serviço                            │
│ Orçamentos                                   │
│ Serviços                                     │
│ Peças / Estoque                              │
│ Financeiro                                   │
│ Relatórios                                   │
└──────────────────────┬───────────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │    API / DB     │
              └────────┬───────┘
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
┌───────────────────┐    ┌────────────────────┐
│  PORTAL CLIENTE   │    │ SISTEMA DE ALERTAS │
│                   │    │                    │
│ OS                │    │ WhatsApp           │
│ Motos             │    │ E-mail             │
│ Documentos        │    │ Telegram           │
│ Histórico         │    │ SMS                │
│ Manutenções       │    │                    │
└───────────────────┘    └────────────────────┘
```

---

# 48. Resultado esperado

O sistema deverá funcionar como uma plataforma completa de relacionamento entre oficina e cliente.

A oficina terá controle sobre:

* clientes;
* motocicletas;
* ordens de serviço;
* diagnósticos;
* orçamentos;
* aprovações;
* serviços;
* peças;
* estoque;
* pagamentos;
* documentos;
* histórico;
* manutenção preventiva.

Enquanto o cliente terá acesso a:

* suas motocicletas;
* suas OS;
* andamento dos serviços;
* orçamento;
* aprovação;
* fotos;
* diagnóstico;
* peças utilizadas;
* serviços realizados;
* pagamentos;
* documentos;
* histórico de quilometragem;
* histórico completo da motocicleta;
* próximas manutenções;
* alertas;
* solicitações de serviço;
* agendamento.

O objetivo final é criar um **histórico permanente da motocicleta**, independentemente de quantas vezes ela retornar à oficina.

Cada nova manutenção deverá acrescentar informações ao histórico, permitindo que o sistema acompanhe a evolução da motocicleta ao longo do tempo e avise o cliente quando estiver próximo o momento de realizar uma manutenção preventiva.


**Bot do Telegram**
**Gmail para clientes**

crie tab navagtion somente para ele 

Como COmunicação | tambem vamos ter tab somente configuracao de km (quando sera proxima manutencao )

exemplo u usuario regiistra que seu cliente (podera fazer proximo revisao com tanto km )

exemplo 
usuario define a cada 5mil km 

entao todos seus cliente 
a cada 5mil km define isso 

ainda tem o tempo pois temos diferentes tipo de cliente 

exemplo cliente Ana Lee é cliente "Comum"
usa seu veiculo apenas para trabalho e passeios 

mas vamos ter clientes que sao entregadores e motorista de aplicativo ou seja sao cliente que rodam mais no seu veiculo 

ou exemplo 

comum roda 5mil km em 6 meses 
ja cliente (Avançado por exemplo) roda 5mil em 2 meses 
entao logo ele precisara ir mais cedo a para revisao todas essas informações deveram ser registra 

pois o sistema enviara mensagems para eles informando algo para prover seus serviços de revisao da empresa 


http://127.0.0.1:5000/portal/relatorios  é roteito de tudo que foi trocado na moto, km registrados na ultima manutencao, informações do cliente, empresa, e da moto, usuario pode escolher imprimir de forma indivual cada manutencao ou de forma completa (agrupada) assim como exibe relatorio de todos seus veiculos usuario acessa http://127.0.0.1:5000/portal/relatorios escolhe veiculo, entao sistema lista de acordo comm filtro mencionados historico de manutencao realizado etc 

