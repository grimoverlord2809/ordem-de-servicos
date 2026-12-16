<?php
require_once __DIR__ . '/config.php';

// Encerra sessão na tb_usuario_sessao
if (!empty($_SESSION['tokenSessao'])) {
    try {
        db()->prepare('UPDATE tb_usuario_sessao SET ativa = 0, dataLogout = NOW() WHERE tokenSessao = :t')
            ->execute([':t' => $_SESSION['tokenSessao']]);
    } catch (Throwable $e) {}
}

session_unset();
session_destroy();
header('Location: index.php?msg=' . urlencode('Sessão encerrada com sucesso.'));
exit;
