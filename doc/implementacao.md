# Status de Implementação do Conect Oficina

**Fonte do escopo:** `doc.md`  
**Data da revisão:** 19/09/2026  
**Critério:** uma tabela ou view existente no banco não é considerada funcionalidade concluída sem rota, regra de negócio e interface utilizável.

## Legenda

- ✅ **Implementado:** disponível e utilizável no sistema atual.
- 🟡 **Parcial:** existe uma parte funcional, mas ainda não atende todo o requisito.
- ⚠️ **Pendente:** ainda não foi implementado na aplicação.

## Resumo executivo

- ✅ Autenticação interna, usuários, perfil, clientes, contatos, endereços e veículos já possuem telas e rotas.
- ✅ Relatórios internos e geração de PDF de OS já existem.
- ✅ O dashboard `/ordem-servico` permite consultar OS, pesquisar, filtrar, paginar, abrir o detalhe e visualizar cards no mobile.
- 🟡 O banco já possui tabelas para orçamento, peças, anexos e checklist, mas esses recursos ainda não estão expostos integralmente.
- 🟡 O cadastro e o detalhe de OS estão disponíveis, com edição operacional, serviços e peças vinculados, recálculo financeiro, estoque básico, transições de status e pagamentos parciais; orçamento e entrega ainda faltam.
- ✅ A configuração de manutenção preventiva possui perfis de uso, regras, associação por motocicleta, cálculo de agenda, multiplicadores, sincronização e notificações internas.
- ⚠️ O ciclo completo da OS, desde a entrada da moto até a entrega, ainda não existe.
- ✅ O Portal do Cliente possui autenticação por CPF, dashboard, serviços, orçamentos, aprovação, motocicletas, histórico, notificações e relatórios básicos.

## 1. Base existente do sistema

| Área | Status | Situação atual |
|---|---|---|
| Login e sessão interna | ✅ | Login, logout, sessão permanente, bloqueio após tentativas e registro de sessão em `app.py`. |
| Dashboard geral | ✅ | Indicadores básicos de OS, clientes, peças e usuários. |
| Usuários | ✅ | Listagem, criação, edição, ativação, exclusão e troca de senha. |
| Perfil | ✅ | Dados do usuário, senha e atividades/sessões. |
| Clientes | ✅ | CRUD de clientes, contatos, endereços e veículos. |
| Histórico exibido no cliente | 🟡 | A página do cliente mostra uma lista resumida de OS e link para PDF, mas não oferece o histórico completo previsto no documento. |
| Relatórios | 🟡 | Há filtro por cliente, protocolo, CPF, período, modo individual/agrupado, API dinâmica e PDF consolidado. Faltam os relatórios operacionais e financeiros completos. |
| PDF de OS | 🟡 | Existe `/relatorios/os/<oid>/pdf` com dados principais, serviços e peças. Faltam a documentação completa, assinaturas, checklist, fotos e demais anexos previstos. |
| Permissões | 🟡 | Perfis são armazenados em `tb_usuario_perfil`, mas não há autorização por perfil aplicada às rotas e ações. |
| Interface base | ✅ | Layout compartilhado, identidade visual Conect Oficina, navegação, responsividade geral e dropdown do usuário. |

## 2. Dashboard `/ordem-servico`

| Requisito do `doc.md` | Status | Implementação atual / pendência |
|---|---|---|
| Rota principal | ✅ | Existe a rota protegida `/ordem-servico`. |
| Total de OS | 🟡 | A contagem continua disponível no retorno JSON, mas os cards foram removidos da interface do dashboard para concentrar a tela na listagem. |
| Indicadores por status | 🟡 | Os cards foram removidos da interface conforme a reorganização do módulo; o filtro por status permanece disponível no formulário AJAX. |
| Pesquisa por texto | 🟡 | Pesquisa no servidor por OS, cliente, CPF/CNPJ, telefones, placa, modelo, mecânico e serviço. O schema atual de `tb_veiculo` não possui coluna `chassi`. |
| Pesquisa dinâmica sem recarregar | ✅ | `main.js` consulta `/api/ordem-servico` via AJAX, aplica debounce na busca textual e atualiza tabela/cards sem recarregar a página. |
| Filtro por status | ✅ | Cards e select filtram via AJAX; o estado da consulta é atualizado sem gerar `?status=...`. |
| Filtro por período | 🟡 | Hoje, ontem, 7 dias, 30 dias, mês atual e mês anterior existem. Período personalizado ainda falta. |
| Filtro por mecânico | ✅ | Implementado com os responsáveis técnicos ativos. |
| Filtro por forma de pagamento | ⚠️ | O dashboard ainda não filtra por dinheiro, PIX, débito, crédito, transferência ou outro. |
| Filtro por situação financeira | ✅ | Pendente, parcial e pago estão implementados. Estornado ainda falta. |
| Limpar filtros | ✅ | Botão restaura a consulta padrão via AJAX. |
| Ordenação | ⚠️ | Não há ordenação escolhida pelo usuário; a lista usa apenas data de abertura decrescente. |
| Paginação | ✅ | Paginação AJAX e quantidade por página estão implementadas, com limite entre 5 e 50 registros. |
| Tabela desktop | ✅ | Lista OS, data, cliente, telefone, moto, placa, serviço, técnico, status, valor, pagamento e ações básicas. |
| Cards mobile | ✅ | A tabela é substituída por cards em telas menores. |
| Ações da listagem | 🟡 | Detalhe, PDF e cliente estão disponíveis. As ações operacionais ficam no detalhe; orçamento, serviços, peças, fotos, duplicação e cancelamento dedicado ainda faltam. |
| Botão Nova OS | ✅ | Abre o formulário de abertura e gera uma OS persistida. |
| Atalho Clientes | ✅ | Acesso à área de clientes existe. |
| Atalho Motos | 🟡 | Veículos são gerenciados dentro da página do cliente; não há área independente de motos. |
| Atalho Serviços | ⚠️ | Não há tela de gerenciamento de serviços. |
| Atalho Peças/Estoque | ⚠️ | O menu mostra Estoque, mas ainda sem rota funcional. |
| Atalho Relatórios | ✅ | Link para relatórios existente. |

## 3. Ciclo da Ordem de Serviço

| Etapa do documento | Status | Situação atual |
|---|---|---|
| Nova OS em etapas | 🟡 | Rota e formulário inicial estão disponíveis para cliente, motocicleta, entrada e diagnóstico; edição por etapas ainda falta. |
| Seleção/cadastro de cliente | ✅ | A abertura seleciona clientes ativos e pode ser iniciada com cliente pré-selecionado a partir do cadastro. |
| Seleção/cadastro de motocicleta | ✅ | A abertura lista as motos do cliente e valida o vínculo antes de persistir a OS. Cadastro de nova moto dentro do fluxo ainda falta. |
| Histórico da moto na abertura | ⚠️ | Não é apresentado durante a abertura da OS. |
| Entrada da motocicleta | 🟡 | Formulário registra quilometragem, combustível, responsável, previsão, prioridade, origem e observações; chaves e acessórios ainda não têm campos estruturados. |
| Checklist de entrada | ⚠️ | Não há interface de checklist de condições da moto. |
| Fotos da entrada | ⚠️ | Não há upload, categorização ou visualização de fotos. |
| Diagnóstico | 🟡 | Formulário registra reclamação e laudo técnico inicial; causa e solução ainda faltam. |
| Serviços da OS | 🟡 | O detalhe permite inclusão, edição e remoção, aplica preço padrão ou ajustado, recalcula mão de obra e registra o evento no histórico; execução e serviços adicionais ainda faltam. |
| Peças e produtos | 🟡 | O detalhe permite inclusão, edição e remoção, aplica preço padrão ou ajustado, valida estoque, baixa/devolve saldo e recalcula os totais; estados de aprovação/utilização e movimentação detalhada ainda faltam. |
| Orçamento detalhado | ⚠️ | Não há tela para gerar, editar, imprimir ou enviar orçamento. |
| Aprovação/reprovação | ⚠️ | Não há fluxo de aprovação, reprovação ou aprovação parcial. |
| Orçamento enviado | ⚠️ | Não há envio por WhatsApp/e-mail nem histórico de canal de envio. |
| Execução do serviço | ⚠️ | Não há início/fim de execução, mecânico responsável ou registro de problemas adicionais. |
| Serviços adicionais | ⚠️ | Não há orçamento complementar nem aprovação adicional. |
| Controle de peças | 🟡 | A OS controla consumo básico diretamente no estoque e devolve o saldo ao editar ou remover; estados prevista/aprovada/utilizada/devolvida e movimentação detalhada ainda faltam. |
| Checklist de manutenção | ⚠️ | A tabela existe, mas não há checklist configurável ou preenchimento por OS. |
| Linha do tempo | 🟡 | Detalhe exibe o histórico e registra abertura, edição, status, pagamento, serviços e peças; os eventos de orçamento, execução, anexos e entrega ainda faltam. |
| Transições de status | 🟡 | O detalhe aplica uma máquina de transições permitidas, registra o evento em `tb_os_historico` e grava datas de conclusão/entrega; regras de aprovação e operação completa ainda faltam. |
| Entrega da motocicleta | ⚠️ | Não há resumo de entrega, quilometragem de saída, assinatura ou responsável pela retirada. |
| Pagamentos | 🟡 | O detalhe permite registrar pagamentos parciais ou totais, valida o saldo, atualiza a forma principal e registra o histórico; estorno e comprovante ainda faltam. |
| Documentos e anexos | ⚠️ | A tabela de anexos existe, mas não há upload, download, categorias ou vínculo pela interface. |
| Impressão completa | 🟡 | PDF básico existe; impressão completa com checklist, fotos, assinaturas e documentação ainda falta. |
| Histórico do cliente | 🟡 | Há resumo de OS na tela do cliente; faltam filtros, detalhes, peças, serviços, quilometragem e histórico completo. |
| Histórico da motocicleta | ⚠️ | Não há página ou timeline própria da motocicleta. |
| Tela detalhada com abas | 🟡 | Rota de detalhe exibe resumo, cliente, moto, diagnóstico, serviços, peças, pagamentos e histórico, além de edição, status e pagamento; abas e demais ações de continuidade ainda faltam. |

## 4. Regras, operação e gestão

| Requisito | Status | Situação atual |
|---|---|---|
| Alertas operacionais | 🟡 | Existe `tb_notificacao`, mas não há geração nem tela para aprovação pendente, estoque, atraso, pagamento ou retirada. |
| Controle de prazos | 🟡 | A OS possui campos de datas consultados no PDF/dashboard, mas não há regras de atraso, previsões completas ou alertas. |
| Auditoria da OS | 🟡 | A abertura, edição, alteração de status, pagamento, serviços e peças gravam eventos em `tb_os_historico`; orçamento, anexos e entrega ainda não têm auditoria completa. |
| Perfis e permissões | 🟡 | Perfis podem ser cadastrados, mas as permissões de Administrador, Recepção, Mecânico e Financeiro não são aplicadas. |
| Relatórios operacionais | 🟡 | Relatório básico de OS existe; faltam faturamento, serviços/peças mais usados, mecânicos, canceladas, finalizadas, abertas, adicionais, ticket médio, formas de pagamento e pendências. |
| Indicadores financeiros | ⚠️ | Dashboard não apresenta faturamento do dia/semana/mês, valor em aberto, recebido, descontos ou ticket médio. |
| Status e contraste visual | ✅ | Badges e cores foram aplicados no dashboard, mantendo a identidade visual existente. |
| Responsividade do módulo | ✅ | Dashboard desktop e mobile possuem layouts distintos; fluxos internos ainda não existem para serem adaptados. |
| Numeração automática | ✅ | A abertura gera sequência anual no formato `OS-AAAA-000001` a partir dos registros existentes. |
| Regras de integridade | 🟡 | A abertura e as ações do detalhe validam vínculos, enumerações, quilometragem, transições, saldo de pagamento e estoque das peças; regras de orçamento, cancelamento e exclusão ampla ainda faltam. |
| Validação e mensagens | ✅ | O formulário inicial valida campos obrigatórios, enumerações, quilometragem, vínculo cliente/moto e exibe mensagens de erro/sucesso. |

## 5. Estrutura de dados já disponível

Estas estruturas existem no banco, mas ainda precisam ser conectadas às rotas e telas do módulo:

- ✅ `tb_ordem_servico`, `tb_status_os`, `tb_responsavel_tecnico`.
- 🟡 `tb_orcamento` e `tb_orcamento_item`.
- 🟡 `tb_os_servico`, `tb_os_peca`, `tb_os_pagamento`.
- 🟡 `tb_os_anexo`, `tb_os_checklist`, `tb_os_comentario`, `tb_os_historico`.
- 🟡 `tb_peca`, `tb_peca_categoria`, `tb_fornecedor`; ✅ `tb_peca_manutencao`.
- ✅ `tb_agenda_manutencao`, `tb_regra_manutencao`, `tb_veiculo_historico_km`.
- 🟡 `tb_notificacao` e views de dashboard/histórico/manutenção.

A existência dessas tabelas reduz o trabalho de modelagem, mas não substitui as regras de negócio, endpoints, permissões, formulários, testes e telas.

## 6. Portal do Cliente

O portal está disponível em `/portal`, com sessão própria baseada no cliente autenticado. As consultas ficam limitadas ao cliente da sessão e o layout é responsivo.

| Área | Status | Pendências principais |
|---|---|---|
| Acesso CPF + placa | 🟡 | Login por CPF/CNPJ e sessão de cliente estão disponíveis; validação adicional por placa ainda falta. |
| Segurança do portal | 🟡 | Sessão, expiração de 8 horas, filtro por cliente e logout estão disponíveis; autenticação complementar e token dedicado ainda faltam. |
| Dashboard do cliente | ✅ | Exibe motos, OS concluídas/em andamento, última manutenção, orçamentos, manutenções e notificações. |
| Minhas motocicletas | ✅ | Lista motos, quilometragem, última manutenção e manutenções programadas. |
| Detalhe da motocicleta | ✅ | Exibe resumo, histórico de quilometragem, OS e manutenção preventiva. |
| Acompanhamento da OS | ✅ | Lista serviços, status, valores, datas e acesso ao detalhe da OS. |
| Timeline para o cliente | 🟡 | Histórico de status é exibido quando existe; eventos completos de cada etapa ainda dependem do ciclo interno da OS. |
| Aprovação de orçamento | 🟡 | Consulta de itens e aprovação total estão disponíveis; reprovação, aprovação parcial, esclarecimentos e auditoria de IP ainda faltam. |
| Documentação completa | ⚠️ | Solicitação, geração e disponibilização de OS, orçamento, checklist, fotos, peças, serviços e comprovantes. |
| Histórico em PDF | ⚠️ | PDF consolidado de manutenção da motocicleta. |
| Histórico de quilometragem | ✅ | Histórico por motocicleta é exibido no portal. Validação de regressão ainda falta. |
| Manutenção preventiva | ✅ | Configuração interna permite perfis de uso, regras, associação por moto, cálculo automático com multiplicadores, sincronização e notificações internas; solicitação e agendamento pelo cliente ainda faltam. |
| Solicitação de serviço | ⚠️ | Formulário para problema, moto, quilometragem, fotos e preferência de atendimento. |
| Agendamento | ⚠️ | Agenda disponível, solicitação e confirmação pela oficina. |
| Feedback pós-entrega | ⚠️ | Nota, comentário e vínculo com a OS. |
| Notificações | 🟡 | Lista, contador, marcação como lida e normalização de textos legados estão disponíveis; canais externos e geração automática de todos os eventos ainda faltam. |
| Preferências e consentimento | ⚠️ | Canais e categorias de comunicação configuráveis pelo cliente. |
| QR Code e link seguro | ⚠️ | Token seguro, validade e acesso protegido à OS. |
| Integração interno/portal | 🟡 | O portal consulta os dados internos e a aprovação total sincroniza orçamento, OS e histórico; atualização automática de todos os eventos ainda falta. |
| Mobile do portal | 🟡 | Layout responsivo está disponível; uso de câmera para fotos ainda falta. |

## 7. Rotas e telas que já existem

- ✅ `/`, `/login`, `/logout`.
- ✅ `/dashboard`.
- ✅ `/clientes` e CRUD relacionado a clientes, contatos, endereços e veículos.
- ✅ `/usuarios` e CRUD relacionado a usuários e senhas.
- ✅ `/perfil`, atividades e mudança de senha.
- ✅ `/relatorios` e `/api/relatorios`.
- ✅ `/relatorios/os/<oid>/pdf` e `/relatorios/resumo/pdf`.
- ✅ `/ordem-servico` para consulta do dashboard.
- 🟡 `/ordem-servico/nova` para abertura e `/ordem-servico/<oid>` para detalhe operacional parcial, incluindo serviços e peças básicos.
- ✅ `/ordem-servico/<oid>/editar`, `/ordem-servico/<oid>/status` e `/ordem-servico/<oid>/pagamento`.
- ✅ `/ordem-servico/<oid>/servicos` e `/ordem-servico/<oid>/servicos/<item_id>/excluir`.
- ✅ `/ordem-servico/<oid>/pecas` e `/ordem-servico/<oid>/pecas/<item_id>/excluir`.
- ✅ `/portal` e `/portal/inicio` para autenticação e dashboard do cliente.
- ✅ `/portal/servicos`, `/portal/servicos/<oid>`, `/portal/orcamentos` e `/portal/orcamentos/<id>/aprovar`.
- ✅ `/portal/veiculos`, `/portal/veiculos/<id>`, `/portal/notificacoes` e `/portal/relatorios`.
- 🟡 A edição, alteração de status, pagamento, serviços e peças já possuem rotas protegidas; ainda faltam rotas dedicadas para orçamento, anexos, checklist, estorno, cancelamento com motivo e entrega completa.

## 8. Próxima ordem recomendada de implementação

### Prioridade 0 — tornar a OS operacional

1. Ampliar a nova OS para etapas completas: cliente, motocicleta, entrada, checklist, fotos e diagnóstico.
2. Evoluir a tela detalhada da OS com abas e ações de continuidade.
3. Evoluir os serviços e peças para orçamento detalhado, aprovação, estados operacionais e movimentação completa de estoque.
4. Integrar as transições existentes aos fluxos de aprovação, execução, cancelamento e entrega, ampliando o histórico e a auditoria.
5. Completar aprovação parcial, reprovação e orçamento complementar.
6. Completar pagamentos com estorno/comprovante e implementar finalização, entrega e assinatura.

### Prioridade 1 — completar a operação interna

1. Upload de fotos e documentos.
2. Checklist de entrada e manutenção.
3. Histórico completo de cliente e motocicleta.
4. Alertas de atraso, aprovação, estoque, pagamento e retirada.
5. Permissões por perfil.
6. Relatórios e indicadores financeiros.
7. Busca dinâmica, ordenação, filtros de forma de pagamento e período personalizado.

### Prioridade 2 — Portal do Cliente

1. Reforçar o acesso com placa, token seguro e autenticação complementar.
2. Completar a timeline com eventos gerados pelo ciclo interno da OS.
3. Implementar reprovação, aprovação parcial e esclarecimentos do orçamento.
4. Disponibilizar documentos, PDFs, fotos e histórico consolidado.
5. Automatizar manutenção preventiva, alertas, solicitação de serviço e agendamento.
6. Integrar canais externos, preferências de comunicação e feedback pós-entrega.

## Conclusão

O Conect Oficina já possui uma base administrativa funcional, um dashboard de consulta de OS e um Portal do Cliente utilizável. O próximo marco real é transformar a OS de um registro parcialmente consultável em um processo completo e rastreável, ampliando depois documentos, pagamentos, notificações e recursos de atendimento no portal.
