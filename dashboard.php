<?php
require_once __DIR__ . '/config.php';
if (empty($_SESSION['idUsuario'])) {
    header('Location: index.php?erro=' . urlencode('Faça login para continuar.'));
    exit;
}
?>
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dashboard — Conect Oficina</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="container">
  <div class="card">
    <div class="topbar">
      <h2>Olá, <?= htmlspecialchars($_SESSION['nome']) ?></h2>
      <a href="logout.php">Sair</a>
    </div>
    <div class="info">
      <b>Login:</b> <?= htmlspecialchars($_SESSION['login']) ?><br>
      <b>E-mail:</b> <?= htmlspecialchars($_SESSION['email']) ?><br>
      <b>ID:</b> <?= (int)$_SESSION['idUsuario'] ?><br>
      <b>Perfis:</b> <?= htmlspecialchars(implode(', ', $_SESSION['perfis'] ?? []) ?: '—') ?>
    </div>
    <p class="hint">Login validado com sucesso</p>
  </div>
</div>
</body>
</html>
