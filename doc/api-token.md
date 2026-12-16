# Telegram — configuração segura

O token do bot **não deve ser armazenado neste arquivo nem versionado**.

Configure-o no ambiente da aplicação:

```text
O token foi removido deste arquivo. Configure TELEGRAM_BOT_TOKEN no ambiente ou na tela de configura??es.

8834308093:AAHRyN5O_1x--ZigZAdqB8h3KcfgmYl0hws
TELEGRAM_CHAT_ID=chat-id-do-destinatario
```

Também é possível informar o token e o `chat_id` na tela **Configurações → Comunicação**.

Para descobrir o `chat_id`, abra o bot no Telegram, envie `/start` e use o identificador
da conversa. O bot não consegue iniciar uma conversa usando apenas o telefone do cliente.

O token que estava neste arquivo foi exposto e deve ser revogado no BotFather antes de
usar o bot em produção.
