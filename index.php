<?php require_once __DIR__ . '/config.php';
// Se já logado, vai ao dashboard
if (!empty($_SESSION['idUsuario'])) {
    header('Location: dashboard.php');
    exit;
}
$erro = $_GET['erro'] ?? '';
$msg  = $_GET['msg'] ?? '';
?>
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Login — Conect Oficina</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="container">
  <div class="card">
    <div class="brand">
      <div class="logo">ODS</div>
      <h1>Bem-vindo</h1>
      <p>Acesse para continuar no sistema</p>
    </div>

    <?php if ($erro): ?>
      <div class="alert error"><?= htmlspecialchars($erro) ?></div>
    <?php endif; ?>
    <?php if ($msg): ?>
      <div class="alert success"><?= htmlspecialchars($msg) ?></div>
    <?php endif; ?>

    <form action="auth.php" method="POST" autocomplete="off">
      <label for="login">Login</label>
      <input type="text" id="login" name="login" placeholder="Ex: stenio" required autofocus maxlength="50">

      <label for="senha">Senha</label>
      <div class="pass-wrap">
        <input type="password" id="senha" name="senha" placeholder="Sua senha" required>
        <button type="button" id="togglePass" title="Mostrar/ocultar"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><use href="static/img/icons.svg#i-eye-off"/></svg></button>
      </div>

      <button type="submit" class="btn">Entrar</button>
    </form>

    <p class="hint">Sistema de Gestão Conect Oficina</p>
  </div>
</div>
<script>
document.getElementById('togglePass').onclick = () => {
  const i = document.getElementById('senha');
  i.type = i.type === 'password' ? 'text' : 'password';
};
</script>
</body>
</html>
