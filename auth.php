<?php
require_once __DIR__ . '/config.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Location: index.php');
    exit;
}

$login = trim($_POST['login'] ?? '');
$senha = $_POST['senha'] ?? '';

if ($login === '' || $senha === '') {
    header('Location: index.php?erro=' . urlencode('Informe login e senha.'));
    exit;
}

try {
    $pdo = db();

    // Busca usuário pelo login
    $stmt = $pdo->prepare('SELECT * FROM tb_usuario WHERE login = :login LIMIT 1');
    $stmt->execute([':login' => $login]);
    $user = $stmt->fetch();

    if (!$user) {
        header('Location: index.php?erro=' . urlencode('Usuário ou senha inválidos.'));
        exit;
    }

    if ((int)$user['ativo'] !== 1) {
        header('Location: index.php?erro=' . urlencode('Usuário desativado. Procure o administrador.'));
        exit;
    }

    // Bloqueio temporário por tentativas
    if (!empty($user['bloqueadoAte']) && strtotime($user['bloqueadoAte']) > time()) {
        header('Location: index.php?erro=' . urlencode('Usuário bloqueado até ' . date('d/m/Y H:i', strtotime($user['bloqueadoAte'])) . '.'));
        exit;
    }

    // Valida senha: suporta senha_hash em SHA256 (padrão atual do banco),
    // password_hash() e a coluna legada `senha` em texto puro.
    $ok = false;
    if (!empty($user['senha_hash'])) {
        if (hash('sha256', $senha) === $user['senha_hash']) $ok = true;
        elseif (password_verify($senha, $user['senha_hash'])) $ok = true;
    }
    if (!$ok && isset($user['senha']) && $senha === $user['senha']) $ok = true;

    if (!$ok) {
        $tent = (int)$user['tentativasLogin'] + 1;
        if ($tent >= 5) {
            // 5 erros → bloqueia 15 minutos
            $bloq = date('Y-m-d H:i:s', time() + 15 * 60);
            $pdo->prepare('UPDATE tb_usuario SET tentativasLogin = :t, bloqueadoAte = :b WHERE idUsuario = :id')
                ->execute([':t' => $tent, ':b' => $bloq, ':id' => $user['idUsuario']]);
            header('Location: index.php?erro=' . urlencode('Muitas tentativas. Bloqueado por 15 minutos.'));
        } else {
            $pdo->prepare('UPDATE tb_usuario SET tentativasLogin = :t WHERE idUsuario = :id')
                ->execute([':t' => $tent, ':id' => $user['idUsuario']]);
            header('Location: index.php?erro=' . urlencode("Usuário ou senha inválidos. Tentativa $tent de 5."));
        }
        exit;
    }

    // Login OK: zera tentativas, atualiza ultimoLogin
    $pdo->prepare("UPDATE tb_usuario SET tentativasLogin = 0, bloqueadoAte = NULL, ultimoLogin = NOW() WHERE idUsuario = :id")
        ->execute([':id' => $user['idUsuario']]);

    // Registra sessão na tb_usuario_sessao (se a tabela existir)
    try {
        $token = bin2hex(random_bytes(32));
        $pdo->prepare('INSERT INTO tb_usuario_sessao (idUsuario, tokenSessao, ipAddress, userAgent) VALUES (:u, :t, :ip, :ua)')
            ->execute([
                ':u'  => $user['idUsuario'],
                ':t'  => $token,
                ':ip' => $_SERVER['REMOTE_ADDR'] ?? null,
                ':ua' => substr($_SERVER['HTTP_USER_AGENT'] ?? '', 0, 200),
            ]);
        $_SESSION['tokenSessao'] = $token;
    } catch (Throwable $e) { /* tabela opcional: ignora */ }

    // Perfis do usuário (tb_usuario_perfil)
    try {
        $p = $pdo->prepare('SELECT perfil FROM tb_usuario_perfil WHERE idUsuario = :id AND ativo = 1');
        $p->execute([':id' => $user['idUsuario']]);
        $_SESSION['perfis'] = $p->fetchAll(PDO::FETCH_COLUMN);
    } catch (Throwable $e) { $_SESSION['perfis'] = []; }

    $_SESSION['idUsuario'] = $user['idUsuario'];
    $_SESSION['login']     = $user['login'];
    $_SESSION['nome']      = $user['nome'];
    $_SESSION['email']     = $user['email'];

    header('Location: dashboard.php');
    exit;

} catch (PDOException $e) {
    error_log($e->getMessage());
    header('Location: index.php?erro=' . urlencode('Não foi possível acessar o sistema. Tente novamente.'));
    exit;
}
