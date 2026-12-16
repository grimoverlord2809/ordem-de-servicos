"""Conect Oficina — app Flask conectado ao db_ods.tb_usuario."""
import hashlib
import re
import secrets
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import wraps

import pymysql
from pymysql.cursors import DictCursor
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, make_response, jsonify,
)

app = Flask(__name__, template_folder="templates", static_folder="static")
# Layout do projeto: parciais em templates/ e páginas em views/<tela>/
# (ChoiceLoader enxerga os dois diretórios)
from jinja2 import ChoiceLoader, FileSystemLoader
import os as _os
_base = _os.path.dirname(_os.path.abspath(__file__))
app.jinja_loader = ChoiceLoader([
    FileSystemLoader(_os.path.join(_base, "templates")),
    FileSystemLoader(_base),  # permite "views/login/login.html" etc.
])
app.secret_key = "conect-oficina-dev-key-troque-em-producao"
app.permanent_session_lifetime = timedelta(hours=8)

DB = dict(
    host=_os.getenv("DB_HOST", "localhost"),
    user=_os.getenv("DB_USER", "root"),
    password=_os.getenv("DB_PASSWORD", ""),
    database=_os.getenv("DB_NAME", "db_odb"),
    charset="utf8mb4", cursorclass=DictCursor, autocommit=True,
)


def db():
    return pymysql.connect(**DB)


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def login_required(f):
    @wraps(f)
    def w(*a, **kw):
        if not session.get("idUsuario"):
            flash("Faça login para continuar.", "error")
            return redirect(url_for("login"))
        return f(*a, **kw)
    return w


MESES_PT = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
              "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


@app.template_filter("brl")
def brl_f(v):
    try:
        v = float(v or 0)
    except (TypeError, ValueError):
        v = 0.0
    return "R$ {:,.2f}".format(v).replace(",", "X").replace(".", ",").replace("X", ".")


@app.template_filter("dmy")
def dmy_f(v):
    if not v:
        return "-"
    if isinstance(v, str):
        return f"{v[8:10]}/{v[5:7]}/{v[0:4]}" if len(v) >= 10 else v
    return v.strftime("%d/%m/%Y")


@app.template_filter("iniciais")
def iniciais_f(nome):
    parts = (nome or "").split()
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


@app.template_filter("portal_texto")
def portal_texto_f(value):
    """Corrige textos legados gravados com UTF-8 interpretado como CP437."""
    if not isinstance(value, str):
        return value or ""
    value = value.replace("ÔÜá´©Å ALERTA", "ALERTA")
    if any(marker in value for marker in ("├", "┬", "ÔÜ", "Ã", "Â", "â")):
        for source_encoding in ("cp437", "latin1"):
            try:
                decoded = value.encode(source_encoding).decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
            if decoded != value:
                return decoded
    return value


@app.template_filter("portal_status")
def portal_status_f(value):
    value = portal_texto_f(value or "")
    replacements = {
        "APROVACAO": "APROVAÇÃO",
        "Aprovacao": "Aprovação",
        "aprovacao": "aprovação",
        "ORCAMENTO": "ORÇAMENTO",
        "Orcamento": "Orçamento",
        "EXECUCAO": "EXECUÇÃO",
        "Execucao": "Execução",
        "execucao": "execução",
        "CONCLUIDA": "CONCLUÍDA",
        "Concluida": "Concluída",
        "concluida": "concluída",
        "PECA": "PEÇA",
        "Peca": "Peça",
        "peca": "peça",
        "SERVICO": "SERVIÇO",
        "Servico": "Serviço",
    }
    for source, target in replacements.items():
        value = value.replace(source, target)
    return value


@app.template_filter("display_value")
def display_value_f(value, fallback="—"):
    """Exibe um valor amigável em fichas, evitando None/null vazios na interface."""
    if value is None or str(value).strip().lower() in ("", "none", "null"):
        return fallback
    return value


def optional_form_value(value):
    """Converte campos opcionais vazios ou legados ('None') em NULL."""
    text = (value or "").strip()
    return None if text.lower() in ("", "none", "null") else text


def data_extenso(v):
    if not v:
        return "-"
    if isinstance(v, str):
        v = v[:10].split("T")[0]
        try:
            a, m, d = int(v[0:4]), int(v[5:7]), int(v[8:10])
        except (ValueError, IndexError):
            return v
    else:
        a, m, d = v.year, v.month, v.day
    return f"{d} de {MESES_PT[m]} de {a}"


@app.context_processor
def inject_globals():
    try:
        if session.get("idUsuario"):
            con = db()
            try:
                with con.cursor() as cur:
                    cur.execute(
                        "SELECT COUNT(*) c FROM tb_ordem_servico"
                        " WHERE idStatus NOT IN (8, 9, 10)")
                    n = cur.fetchone()["c"]
            finally:
                con.close()
            return {"notif_count": n}
    except Exception:
        pass
    return {"notif_count": 0}


# ---------- PÁGINA INSTITUCIONAL ----------
@app.get("/")
def institucional():
    return render_template("views/site/index.html")


# ---------- LOGIN ----------
@app.get("/oficina/login")
def login():
    if session.get("idUsuario"):
        return redirect(url_for("dashboard"))
    remembered = request.cookies.get("remember_login", "")
    return render_template("views/login/login.html", remembered=remembered)


@app.get("/login")  # legado -> rota principal /oficina/login
def login_legado():
    return redirect(url_for("login"))


@app.post("/oficina/login")
def do_login():
    ident = (request.form.get("ident") or "").strip()   # login ou e-mail
    senha = request.form.get("senha") or ""
    lembrar = request.form.get("lembrar") == "on"

    if not ident or not senha:
        flash("Informe usuário e senha.", "error")
        return redirect(url_for("login"))

    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT * FROM tb_usuario WHERE login=%s OR email=%s LIMIT 1",
                (ident, ident),
            )
            user = cur.fetchone()

        if not user:
            flash("Usuário ou senha inválidos.", "error")
            return redirect(url_for("login"))

        if int(user.get("ativo") or 0) != 1:
            flash("Usuário desativado. Procure o administrador.", "error")
            return redirect(url_for("login"))

        bloqueado = user.get("bloqueadoAte")
        if bloqueado and isinstance(bloqueado, datetime) and bloqueado > datetime.now():
            flash(f"Bloqueado até {bloqueado:%d/%m/%Y %H:%M}.", "error")
            return redirect(url_for("login"))

        ok = False
        sh = user.get("senha_hash") or ""
        if sh and (sha256(senha) == sh):
            ok = True
        if not ok and (senha == (user.get("senha") or "")):
            ok = True

        with con.cursor() as cur:
            if not ok:
                tent = int(user.get("tentativasLogin") or 0) + 1
                if tent >= 5:
                    bloq = datetime.now() + timedelta(minutes=15)
                    cur.execute(
                        "UPDATE tb_usuario SET tentativasLogin=%s, bloqueadoAte=%s WHERE idUsuario=%s",
                        (tent, bloq, user["idUsuario"]),
                    )
                    flash("Muitas tentativas. Bloqueado por 15 minutos.", "error")
                else:
                    cur.execute(
                        "UPDATE tb_usuario SET tentativasLogin=%s WHERE idUsuario=%s",
                        (tent, user["idUsuario"]),
                    )
                    flash(f"Usuário ou senha inválidos. Tentativa {tent} de 5.", "error")
                return redirect(url_for("login"))

            cur.execute(
                "UPDATE tb_usuario SET tentativasLogin=0, bloqueadoAte=NULL,"
                " ultimoLogin=NOW() WHERE idUsuario=%s",
                (user["idUsuario"],),
            )
            try:
                token = secrets.token_hex(32)
                cur.execute(
                    "INSERT INTO tb_usuario_sessao (idUsuario, tokenSessao, ipAddress, userAgent)"
                    " VALUES (%s,%s,%s,%s)",
                    (user["idUsuario"], token,
                     request.remote_addr, (request.user_agent.string or "")[:200]),
                )
                session["tokenSessao"] = token
            except Exception:
                pass
            try:
                cur.execute(
                    "SELECT perfil FROM tb_usuario_perfil WHERE idUsuario=%s AND ativo=1",
                    (user["idUsuario"],),
                )
                perfis = [r["perfil"] for r in cur.fetchall()]
            except Exception:
                perfis = []

        session.permanent = True
        session["idUsuario"] = user["idUsuario"]
        session["login"] = user["login"]
        session["nome"] = user["nome"]
        session["email"] = user["email"]
        session["perfis"] = perfis

        resp = make_response(redirect(url_for("dashboard")))
        if lembrar:
            resp.set_cookie("remember_login", ident, max_age=30 * 86400)
        else:
            resp.delete_cookie("remember_login")
        return resp
    finally:
        con.close()


@app.post("/login")  # legado -> rota principal /oficina/login
def do_login_legado():
    return redirect(url_for("login"))


# ---------- DASHBOARD (area administrativa da oficina) ----------
@app.get("/oficina/dashboard")
@login_required
def dashboard():
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) c FROM tb_ordem_servico")
            n_os = cur.fetchone()["c"]
            cur.execute("SELECT COUNT(*) c FROM tb_cliente")
            n_cli = cur.fetchone()["c"]
            cur.execute("SELECT COUNT(*) c FROM tb_peca")
            n_pec = cur.fetchone()["c"]
            cur.execute("SELECT COUNT(*) c FROM tb_usuario WHERE ativo=1")
            n_usr = cur.fetchone()["c"]
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, c.nome AS cliente,"
                " o.dataAbertura, o.valorTotal, o.idStatus, v.modelo, v.placa,"
                " s.descricao AS status, s.cor AS status_cor"
                " FROM tb_ordem_servico o JOIN tb_cliente c ON c.idCliente=o.idCliente"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " ORDER BY o.idOrdemServico DESC LIMIT 6"
            )
            ultimas = cur.fetchall()
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, c.nome AS cliente,"
                " o.dataAbertura, o.valorTotal, o.idStatus, v.modelo, v.placa,"
                " s.descricao AS status, s.cor AS status_cor"
                " FROM tb_ordem_servico o JOIN tb_cliente c ON c.idCliente=o.idCliente"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " WHERE o.idStatus IN (1, 4, 6, 7)"
                " ORDER BY o.dataAbertura ASC LIMIT 5"
            )
            atencao = cur.fetchall()
            cur.execute(
                "SELECT s.idStatus, s.descricao, s.cor, COUNT(o.idOrdemServico) AS total"
                " FROM tb_status_os s LEFT JOIN tb_ordem_servico o ON o.idStatus=s.idStatus"
                " GROUP BY s.idStatus, s.descricao, s.cor ORDER BY s.ordem"
            )
            status_counts = cur.fetchall()
    finally:
        con.close()
    status_totals = {int(item["idStatus"]): int(item["total"] or 0)
                     for item in status_counts}
    os_abertas = sum(total for status_id, total in status_totals.items()
                     if status_id not in (8, 9, 10))
    os_atencao = sum(status_totals.get(status_id, 0) for status_id in (1, 4, 6, 7))
    os_execucao = status_totals.get(5, 0)
    return render_template("views/dashboard/dashboard.html", n_os=n_os, n_cli=n_cli,
                           n_pec=n_pec, n_usr=n_usr, ultimas=ultimas, atencao=atencao,
                           os_abertas=os_abertas, os_atencao=os_atencao,
                           os_execucao=os_execucao, status_counts=status_counts,
                           page_title="Dashboard", active="dashboard")


@app.get("/dashboard")  # legado -> /oficina/dashboard
@login_required
def dashboard_legado():
    return redirect(url_for("dashboard"))


# ---------- ORDENS DE SERVIÇO ----------
OS_STATUS_FILTERS = (
    ("", "Todos os status"),
    ("1", "Aguardando aprovação"),
    ("2", "Orçamento aprovado"),
    ("3", "Orçamento reprovado"),
    ("4", "Em análise"),
    ("5", "Em execução"),
    ("6", "Aguardando peça"),
    ("7", "Pausada"),
    ("8", "Concluída"),
    ("9", "Cancelada"),
    ("10", "Entregue"),
)

OS_STATUS_TRANSITIONS = {
    1: {2, 3, 4, 9},
    2: {4, 5, 6, 9},
    3: set(),
    4: {5, 6, 7, 9},
    5: {6, 7, 8, 9},
    6: {5, 7, 8, 9},
    7: {5, 6, 9},
    8: {10},
    9: set(),
    10: set(),
}

PAYMENT_OPTIONS = ("PIX", "Dinheiro", "Débito", "Crédito", "Transferência", "Outro")


def _os_dashboard_filters():
    q = (request.args.get("q") or "").strip()
    status = (request.args.get("status") or "").strip()
    periodo = (request.args.get("periodo") or "").strip()
    tecnico = (request.args.get("tecnico") or "").strip()
    pagamento = (request.args.get("pagamento") or "").strip()
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page") or 10)
    except (TypeError, ValueError):
        per_page = 10
    return q, status, periodo, tecnico, pagamento, page, min(max(per_page, 5), 50)


def _os_dashboard_data(q="", status="", periodo="", tecnico="", pagamento="", page=1, per_page=10):
    where, params = [], []
    if q:
        term = f"%{q}%"
        where.append(
            "(o.numeroOS LIKE %s OR c.nome LIKE %s OR c.cpfCnpj LIKE %s "
            "OR c.telefone LIKE %s OR c.whatsapp LIKE %s OR v.placa LIKE %s "
            "OR v.modelo LIKE %s OR r.nome LIKE %s "
            "OR EXISTS (SELECT 1 FROM tb_os_servico osq "
            "JOIN tb_servico svq ON svq.idServico=osq.idServico "
            "WHERE osq.idOrdemServico=o.idOrdemServico AND svq.descricao LIKE %s))"
        )
        params.extend([term] * 9)
    if status:
        where.append("o.idStatus=%s")
        params.append(status)
    if tecnico:
        where.append("o.idResponsavelTecnico=%s")
        params.append(tecnico)
    if periodo:
        period_map = {
            "hoje": "DATE(o.dataAbertura)=CURDATE()",
            "ontem": "DATE(o.dataAbertura)=DATE_SUB(CURDATE(), INTERVAL 1 DAY)",
            "7": "o.dataAbertura >= DATE_SUB(NOW(), INTERVAL 7 DAY)",
            "30": "o.dataAbertura >= DATE_SUB(NOW(), INTERVAL 30 DAY)",
            "mes": "YEAR(o.dataAbertura)=YEAR(CURDATE()) AND MONTH(o.dataAbertura)=MONTH(CURDATE())",
            "mes-anterior": "o.dataAbertura >= DATE_FORMAT(CURDATE() - INTERVAL 1 MONTH, '%Y-%m-01') AND o.dataAbertura < DATE_FORMAT(CURDATE(), '%Y-%m-01')",
        }
        if periodo in period_map:
            where.append(period_map[periodo])

    base_from = (
        " FROM tb_ordem_servico o"
        " JOIN tb_cliente c ON c.idCliente=o.idCliente"
        " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
        " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
        " LEFT JOIN tb_responsavel_tecnico r ON r.idResponsavelTecnico=o.idResponsavelTecnico"
        " LEFT JOIN (SELECT idOrdemServico, SUM(valor) AS pago"
        " FROM tb_os_pagamento GROUP BY idOrdemServico) pg"
        " ON pg.idOrdemServico=o.idOrdemServico"
    )
    payment_condition = {
        "pendente": "COALESCE(pg.pago, 0)=0",
        "parcial": "COALESCE(pg.pago, 0)>0 AND COALESCE(pg.pago, 0)<o.valorTotal",
        "pago": "COALESCE(pg.pago, 0)>=o.valorTotal AND o.valorTotal>0",
    }.get(pagamento)
    if payment_condition:
        where.append(payment_condition)
    clause = " WHERE " + " AND ".join(where) if where else ""
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total" + base_from + clause, params)
            total = int((cur.fetchone() or {}).get("total") or 0)
            cur.execute(
                "SELECT o.idOrdemServico, o.idCliente, o.numeroOS, o.dataAbertura, o.dataPrevisaoConclusao,"
                " o.valorTotal, o.formaPagamento, o.idStatus, c.nome AS cliente, c.telefone,"
                " v.marca, v.modelo, v.placa, s.descricao AS status, s.cor AS status_cor,"
                " r.nome AS tecnico, COALESCE(pg.pago, 0) AS pago,"
                " GROUP_CONCAT(DISTINCT sv.descricao ORDER BY sv.descricao SEPARATOR ' | ') AS servicos"
                + base_from
                + " LEFT JOIN tb_os_servico os ON os.idOrdemServico=o.idOrdemServico"
                + " LEFT JOIN tb_servico sv ON sv.idServico=os.idServico"
                + clause
                + " GROUP BY o.idOrdemServico ORDER BY o.dataAbertura DESC LIMIT %s OFFSET %s",
                tuple(params) + (per_page, (page - 1) * per_page),
            )
            rows = cur.fetchall()
            cur.execute(
                "SELECT s.idStatus, s.descricao, s.cor, COUNT(o.idOrdemServico) AS total"
                " FROM tb_status_os s LEFT JOIN tb_ordem_servico o ON o.idStatus=s.idStatus"
                " GROUP BY s.idStatus, s.descricao, s.cor ORDER BY s.ordem"
            )
            status_counts = cur.fetchall()
            cur.execute(
                "SELECT idResponsavelTecnico, nome FROM tb_responsavel_tecnico"
                " WHERE ativo=1 ORDER BY nome"
            )
            tecnicos = cur.fetchall()
    finally:
        con.close()
    return rows, total, status_counts, tecnicos


@app.get("/ordem-servico")
@login_required
def ordem_servico():
    q, status, periodo, tecnico, pagamento, page, per_page = _os_dashboard_filters()
    oss, total, status_counts, tecnicos = _os_dashboard_data(
        q, status, periodo, tecnico, pagamento, page, per_page)
    return render_template(
        "views/ordem_servico/ordem_servico.html",
        oss=oss, total=total, status_counts=status_counts, tecnicos=tecnicos,
        status_filters=OS_STATUS_FILTERS,
        filters={"q": q, "status": status, "periodo": periodo,
                 "tecnico": tecnico, "pagamento": pagamento,
                 "page": page, "per_page": per_page},
        pages=max((total + per_page - 1) // per_page, 1),
        page_title="Ordens de Serviço", active="ordem-servico")


@app.get("/financeiro")
@login_required
def financeiro():
    """Painel financeiro das ordens de serviço e seus pagamentos."""
    q = (request.args.get("q") or "").strip()
    status = (request.args.get("status") or "").strip()
    situacao = (request.args.get("situacao") or "").strip()
    forma = (request.args.get("forma") or "").strip()
    data_ini = (request.args.get("data_ini") or "").strip()
    data_fim = (request.args.get("data_fim") or "").strip()
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    per_page = 15

    where, params = [], []
    if q:
        term = f"%{q}%"
        where.append(
            "(o.numeroOS LIKE %s OR c.nome LIKE %s OR c.cpfCnpj LIKE %s "
            "OR c.telefone LIKE %s OR v.placa LIKE %s OR v.modelo LIKE %s)"
        )
        params.extend([term] * 6)
    if status:
        where.append("o.idStatus=%s")
        params.append(status)
    else:
        # Só entram no contas a receber as OS que já avançaram do orçamento.
        # Aguardando aprovação, reprovadas e canceladas não são cobranças ativas.
        where.append("o.idStatus NOT IN (1,3,9)")
    if forma:
        where.append("o.formaPagamento=%s")
        params.append(forma)
    if data_ini:
        where.append("DATE(o.dataAbertura) >= %s")
        params.append(data_ini)
    if data_fim:
        where.append("DATE(o.dataAbertura) <= %s")
        params.append(data_fim)
    if situacao == "pendente":
        where.append("COALESCE(pg.pago, 0)=0")
    elif situacao == "parcial":
        where.append("COALESCE(pg.pago, 0)>0 AND COALESCE(pg.pago, 0)<o.valorTotal")
    elif situacao == "pago":
        where.append("COALESCE(pg.pago, 0)>=o.valorTotal AND o.valorTotal>0")

    base_from = (
        " FROM tb_ordem_servico o"
        " JOIN tb_cliente c ON c.idCliente=o.idCliente"
        " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
        " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
        " LEFT JOIN (SELECT idOrdemServico, SUM(valor) AS pago, COUNT(*) AS pagamentos,"
        " MAX(dataPagamento) AS ultimoPagamento FROM tb_os_pagamento"
        " GROUP BY idOrdemServico) pg ON pg.idOrdemServico=o.idOrdemServico"
    )
    clause = " WHERE " + " AND ".join(where) if where else ""
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS totalOs, COALESCE(SUM(o.valorTotal),0) AS faturado,"
                " COALESCE(SUM(COALESCE(pg.pago,0)),0) AS recebido,"
                " COALESCE(SUM(GREATEST(o.valorTotal-COALESCE(pg.pago,0),0)),0) AS pendente"
                + base_from + clause, params)
            resumo = cur.fetchone() or {}
            cur.execute(
                "SELECT SUM(CASE WHEN COALESCE(pg.pago,0)=0 THEN 1 ELSE 0 END) AS pendentes,"
                " SUM(CASE WHEN COALESCE(pg.pago,0)>0 AND COALESCE(pg.pago,0)<o.valorTotal THEN 1 ELSE 0 END) AS parciais,"
                " SUM(CASE WHEN COALESCE(pg.pago,0)>=o.valorTotal AND o.valorTotal>0 THEN 1 ELSE 0 END) AS pagos"
                + base_from + clause, params)
            situacoes = cur.fetchone() or {}
            cur.execute(
                "SELECT COALESCE(NULLIF(o.formaPagamento,''),'Não informado') AS forma, COUNT(*) AS total"
                + base_from + clause + " GROUP BY COALESCE(NULLIF(o.formaPagamento,''),'Não informado') ORDER BY total DESC",
                params)
            formas = cur.fetchall()
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, o.dataAbertura, o.valorTotal,"
                " o.valorPecas, o.valorMaoDeObra, o.valorDesconto, o.valorAcrescimo,"
                " o.formaPagamento, c.nome AS cliente, c.cpfCnpj, v.marca, v.modelo, v.placa,"
                " s.descricao AS status, s.cor AS status_cor, COALESCE(pg.pago,0) AS pago,"
                " COALESCE(pg.pagamentos,0) AS pagamentos, pg.ultimoPagamento,"
                " COALESCE((SELECT GROUP_CONCAT(DISTINCT CONCAT(svf.descricao, ' (x', osf.quantidade, ')')"
                " ORDER BY svf.descricao SEPARATOR ' + ')"
                "  FROM tb_os_servico osf JOIN tb_servico svf ON svf.idServico=osf.idServico"
                "  WHERE osf.idOrdemServico=o.idOrdemServico),"
                " (SELECT GROUP_CONCAT(DISTINCT CONCAT(oif.descricao, ' (x', oif.quantidade, ')')"
                " ORDER BY oif.descricao SEPARATOR ' + ')"
                "  FROM tb_orcamento_item oif WHERE oif.idOrcamento=o.idOrcamento AND oif.tipo='SERVICO')) AS servicosCobrados,"
                " COALESCE((SELECT GROUP_CONCAT(DISTINCT CONCAT(pf.descricao, ' (x', opf.quantidade, ')')"
                " ORDER BY pf.descricao SEPARATOR ' + ')"
                "  FROM tb_os_peca opf JOIN tb_peca pf ON pf.idPeca=opf.idPeca"
                "  WHERE opf.idOrdemServico=o.idOrdemServico),"
                " (SELECT GROUP_CONCAT(DISTINCT CONCAT(oip.descricao, ' (x', oip.quantidade, ')')"
                " ORDER BY oip.descricao SEPARATOR ' + ')"
                "  FROM tb_orcamento_item oip WHERE oip.idOrcamento=o.idOrcamento AND oip.tipo='PECA')) AS pecasCobradas"
                + base_from + clause
                + " ORDER BY o.dataAbertura DESC LIMIT %s OFFSET %s",
                tuple(params) + (per_page, (page - 1) * per_page))
            lancamentos = cur.fetchall()
            cur.execute("SELECT COUNT(*) AS total" + base_from + clause, params)
            total = int((cur.fetchone() or {}).get("total") or 0)
    finally:
        con.close()

    for item in lancamentos:
        total_os = Decimal(str(item.get("valorTotal") or 0))
        pago = Decimal(str(item.get("pago") or 0))
        saldo = max(total_os - pago, Decimal("0"))
        if total_os > 0 and pago >= total_os:
            item["situacao"] = "pago"
            item["situacao_label"] = "Pago"
        elif pago > 0:
            item["situacao"] = "parcial"
            item["situacao_label"] = "Pagamento parcial"
        else:
            item["situacao"] = "pendente"
            item["situacao_label"] = "Pendente"
        item["saldo"] = saldo
        itens = [item.get("servicosCobrados"), item.get("pecasCobradas")]
        item["cobranca_resumo"] = " + ".join(str(value) for value in itens if value) or "Serviços e peças da OS"

    return render_template(
        "views/financeiro/financeiro.html", resumo=resumo, situacoes=situacoes,
        formas=formas, lancamentos=lancamentos, total=total, page=page,
        pages=max((total + per_page - 1) // per_page, 1), per_page=per_page,
        filters={"q": q, "status": status, "situacao": situacao, "forma": forma,
                 "data_ini": data_ini, "data_fim": data_fim},
        status_filters=OS_STATUS_FILTERS, payment_options=PAYMENT_OPTIONS,
        page_title="Financeiro", active="financeiro")


@app.get("/api/ordem-servico")
@login_required
def api_ordem_servico():
    q, status, periodo, tecnico, pagamento, page, per_page = _os_dashboard_filters()
    oss, total, status_counts, _tecnicos = _os_dashboard_data(
        q, status, periodo, tecnico, pagamento, page, per_page)
    items = []
    for o in oss:
        items.append({
            "idOrdemServico": o["idOrdemServico"],
            "idCliente": o["idCliente"],
            "numeroOS": o["numeroOS"],
            "dataAbertura": dmy_f(o["dataAbertura"]),
            "cliente": o["cliente"],
            "telefone": o.get("telefone"),
            "marca": o.get("marca"),
            "modelo": o.get("modelo"),
            "placa": o.get("placa"),
            "servicos": o.get("servicos"),
            "tecnico": o.get("tecnico"),
            "status": o.get("status"),
            "status_cor": o.get("status_cor"),
            "valorTotal": brl_f(o.get("valorTotal")),
            "valorTotalNumero": float(o.get("valorTotal") or 0),
            "pago": float(o.get("pago") or 0),
            "detail_url": url_for("ordem_servico_detalhe", oid=o["idOrdemServico"]),
            "pdf_url": url_for("os_pdf", oid=o["idOrdemServico"]),
            "client_url": url_for("cliente_ver", cid=o["idCliente"]),
        })
    return jsonify({
        "ok": True,
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": max((total + per_page - 1) // per_page, 1),
        "status_counts": [
            {"idStatus": item["idStatus"], "descricao": item["descricao"],
             "cor": item.get("cor"), "total": int(item["total"] or 0)}
            for item in status_counts
        ],
    })


@app.get("/api/clientes/busca")
@login_required
def api_clientes_busca():
    """Pesquisa clientes para a abertura de OS por nome, CPF/CNPJ ou telefone."""
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify({"ok": True, "items": []})
    term = f"%{q}%"
    digits = re.sub(r"\D", "", q)
    cpf_term = f"%{digits}%" if digits else term
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT c.idCliente, c.nome, c.cpfCnpj, c.telefone,"
                " v.idVeiculo, v.placa, v.marca, v.modelo"
                " FROM tb_cliente c LEFT JOIN tb_veiculo v ON v.idCliente=c.idCliente"
                " WHERE c.ativo=1 AND (c.nome LIKE %s OR c.cpfCnpj LIKE %s"
                " OR REPLACE(REPLACE(REPLACE(REPLACE(c.cpfCnpj,'.',''),'-',''),'/',''),' ','') LIKE %s"
                " OR c.telefone LIKE %s)"
                " ORDER BY c.nome, v.placa LIMIT 80",
                (term, term, cpf_term, term))
            rows = cur.fetchall()
    finally:
        con.close()
    grouped = {}
    for row in rows:
        client = grouped.setdefault(row["idCliente"], {
            "idCliente": row["idCliente"], "nome": row["nome"],
            "cpfCnpj": row.get("cpfCnpj") or "", "telefone": row.get("telefone") or "",
            "veiculos": []})
        if row.get("idVeiculo"):
            client["veiculos"].append({
                "idVeiculo": row["idVeiculo"], "placa": row.get("placa") or "",
                "marca": row.get("marca") or "", "modelo": row.get("modelo") or ""})
    return jsonify({"ok": True, "items": list(grouped.values())})


OS_TANQUE_OPTIONS = ("Vazio", "1/4", "1/2", "3/4", "Cheio")
OS_PRIORITY_OPTIONS = ("Baixa", "Normal", "Alta", "Urgente")
OS_ORIGIN_OPTIONS = ("Walk-in", "Telefone", "WhatsApp", "Site", "Indicacao")


def _os_form_context(form_data=None):
    data = {
        "idCliente": "", "idVeiculo": "", "idResponsavelTecnico": "",
        "dataPrevisaoConclusao": "", "kmAbertura": "", "tanqueCombustivel": "1/2",
        "prioridade": "Normal", "origemOS": "Walk-in", "reclamacao": "",
        "laudoTecnico": "", "observacao": "",
    }
    if form_data:
        data.update(form_data)
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT idCliente, nome, cpfCnpj FROM tb_cliente"
                " WHERE ativo=1 ORDER BY nome")
            clientes = cur.fetchall()
            cur.execute(
                "SELECT v.idVeiculo, v.idCliente, v.placa, v.marca, v.modelo,"
                " v.anoFabricacao, c.nome AS cliente"
                " FROM tb_veiculo v JOIN tb_cliente c ON c.idCliente=v.idCliente"
                " WHERE c.ativo=1 ORDER BY c.nome, v.placa")
            veiculos = cur.fetchall()
            cur.execute(
                "SELECT idResponsavelTecnico, nome FROM tb_responsavel_tecnico"
                " WHERE ativo=1 ORDER BY nome")
            tecnicos = cur.fetchall()
    finally:
        con.close()
    return data, clientes, veiculos, tecnicos


def _os_next_number(cur):
    prefix = f"OS-{datetime.now().year}-"
    cur.execute(
        "SELECT numeroOS FROM tb_ordem_servico WHERE numeroOS LIKE %s",
        (prefix + "%",))
    largest = 0
    for row in cur.fetchall():
        try:
            largest = max(largest, int(str(row["numeroOS"]).rsplit("-", 1)[1]))
        except (KeyError, IndexError, TypeError, ValueError):
            continue
    return f"{prefix}{largest + 1:06d}"


def _os_datetime_value(value):
    value = (value or "").strip()
    return value.replace("T", " ")[:19] if value else None


@app.get("/ordem-servico/nova")
@login_required
def ordem_servico_nova():
    cliente_id = (request.args.get("cliente_id") or request.args.get("idCliente") or "").strip()
    veiculo_id = (request.args.get("veiculo_id") or request.args.get("idVeiculo") or "").strip()
    form_data = {"idCliente": cliente_id, "idVeiculo": veiculo_id} if cliente_id or veiculo_id else None
    data, clientes, veiculos, tecnicos = _os_form_context(form_data)
    return render_template(
        "views/ordem_servico/form.html", form_data=data, clientes=clientes,
        veiculos=veiculos, tecnicos=tecnicos, page_title="Nova Ordem de Serviço",
        active="ordem-servico", notoolbar=True)


@app.post("/ordem-servico/nova")
@login_required
def ordem_servico_criar():
    form_data = {key: (request.form.get(key) or "").strip() for key in (
        "idCliente", "idVeiculo", "idResponsavelTecnico", "dataPrevisaoConclusao",
        "kmAbertura", "tanqueCombustivel", "prioridade", "origemOS",
        "reclamacao", "laudoTecnico", "observacao")}
    form_data["tanqueCombustivel"] = form_data["tanqueCombustivel"] or "1/2"
    form_data["prioridade"] = form_data["prioridade"] or "Normal"
    form_data["origemOS"] = form_data["origemOS"] or "Walk-in"

    try:
        client_id = int(form_data["idCliente"])
        vehicle_id = int(form_data["idVeiculo"])
    except (TypeError, ValueError):
        flash("Selecione um cliente e uma motocicleta.", "error")
        data, clientes, veiculos, tecnicos = _os_form_context(form_data)
        return render_template(
            "views/ordem_servico/form.html", form_data=data, clientes=clientes,
            veiculos=veiculos, tecnicos=tecnicos,
            page_title="Nova Ordem de Serviço", active="ordem-servico",
            notoolbar=True), 400

    km = None
    if form_data["kmAbertura"]:
        try:
            km = int(form_data["kmAbertura"])
            if km < 0:
                raise ValueError
        except ValueError:
            flash("A quilometragem deve ser um número inteiro maior ou igual a zero.", "error")
            data, clientes, veiculos, tecnicos = _os_form_context(form_data)
            return render_template(
                "views/ordem_servico/form.html", form_data=data, clientes=clientes,
                veiculos=veiculos, tecnicos=tecnicos,
                page_title="Nova Ordem de Serviço", active="ordem-servico",
                notoolbar=True), 400

    if form_data["tanqueCombustivel"] not in OS_TANQUE_OPTIONS:
        flash("Nível de combustível inválido.", "error")
        return redirect(url_for("ordem_servico_nova"))
    if form_data["prioridade"] not in OS_PRIORITY_OPTIONS:
        flash("Prioridade inválida.", "error")
        return redirect(url_for("ordem_servico_nova"))
    if form_data["origemOS"] not in OS_ORIGIN_OPTIONS:
        flash("Origem do atendimento inválida.", "error")
        return redirect(url_for("ordem_servico_nova"))

    technician_id = None
    if form_data["idResponsavelTecnico"]:
        try:
            technician_id = int(form_data["idResponsavelTecnico"])
        except ValueError:
            flash("Mecânico responsável inválido.", "error")
            return redirect(url_for("ordem_servico_nova"))

    telegram_text = None
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute(
                "SELECT c.idCliente, c.nome, v.idVeiculo, v.modelo, v.placa FROM tb_cliente c"
                " JOIN tb_veiculo v ON v.idCliente=c.idCliente"
                " WHERE c.idCliente=%s AND v.idVeiculo=%s AND c.ativo=1 LIMIT 1",
                (client_id, vehicle_id))
            cliente_moto = cur.fetchone()
            if not cliente_moto:
                con.rollback()
                flash("A motocicleta selecionada não pertence ao cliente informado.", "error")
                data, clientes, veiculos, tecnicos = _os_form_context(form_data)
                return render_template(
                    "views/ordem_servico/form.html", form_data=data, clientes=clientes,
                    veiculos=veiculos, tecnicos=tecnicos,
                    page_title="Nova Ordem de Serviço", active="ordem-servico",
                    notoolbar=True), 400
            if technician_id is not None:
                cur.execute(
                    "SELECT idResponsavelTecnico FROM tb_responsavel_tecnico"
                    " WHERE idResponsavelTecnico=%s AND ativo=1 LIMIT 1",
                    (technician_id,))
                if not cur.fetchone():
                    con.rollback()
                    flash("Mecânico responsável não encontrado.", "error")
                    return redirect(url_for("ordem_servico_nova"))

            numero = _os_next_number(cur)
            entrada_observacao = []
            if form_data["reclamacao"]:
                entrada_observacao.append("Reclamação do cliente: " + form_data["reclamacao"])
            if form_data["observacao"]:
                entrada_observacao.append("Observações da entrada: " + form_data["observacao"])
            cur.execute(
                "INSERT INTO tb_ordem_servico (numeroOS, idCliente, idVeiculo,"
                " idResponsavelTecnico, idStatus, dataPrevisaoConclusao, kmAbertura,"
                " kmAtual, tanqueCombustivel, prioridade, origemOS, observacao,"
                " laudoTecnico, valorPecas, valorMaoDeObra, valorDesconto,"
                " valorAcrescimo, valorTotal, parcelas)"
                " VALUES (%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s,%s,%s,0,0,0,0,0,1)",
                (numero, client_id, vehicle_id, technician_id,
                 _os_datetime_value(form_data["dataPrevisaoConclusao"]), km, km,
                 form_data["tanqueCombustivel"], form_data["prioridade"],
                 form_data["origemOS"], "\n".join(entrada_observacao) or None,
                 form_data["laudoTecnico"] or None))
            oid = cur.lastrowid
            cur.execute(
                "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario,"
                " observacao, kmAtual) VALUES (%s,1,%s,%s,%s)",
                (oid, session.get("idUsuario"), "OS aberta", km))
            telegram_text = _telegram_os_text(
                {"numeroOS": numero, "cliente": cliente_moto["nome"],
                 "modelo": cliente_moto.get("modelo"), "placa": cliente_moto.get("placa")},
                "Aguardando aprovação", observacao=form_data["reclamacao"],
                evento="Novo orçamento/OS criado")
        con.commit()
    except pymysql.MySQLError:
        con.rollback()
        flash("Não foi possível abrir a ordem de serviço. Verifique os dados e tente novamente.", "error")
        data, clientes, veiculos, tecnicos = _os_form_context(form_data)
        return render_template(
            "views/ordem_servico/form.html", form_data=data, clientes=clientes,
            veiculos=veiculos, tecnicos=tecnicos,
            page_title="Nova Ordem de Serviço", active="ordem-servico",
            notoolbar=True), 400
    finally:
        con.close()

    _notify_telegram(telegram_text)
    flash(f"{numero} aberta com sucesso.", "success")
    return redirect(url_for("ordem_servico_detalhe", oid=oid))


@app.get("/ordem-servico/<int:oid>")
@login_required
def ordem_servico_detalhe(oid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT o.*, c.nome AS cliente, c.cpfCnpj, c.email AS cli_email,"
                " c.telefone AS cli_tel, c.whatsapp AS cli_whats, v.placa, v.marca,"
                " v.modelo, v.anoFabricacao, v.cor, s.descricao AS status,"
                " s.cor AS status_cor, r.nome AS responsavel"
                " FROM tb_ordem_servico o JOIN tb_cliente c ON c.idCliente=o.idCliente"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " LEFT JOIN tb_responsavel_tecnico r"
                " ON r.idResponsavelTecnico=o.idResponsavelTecnico"
                " WHERE o.idOrdemServico=%s LIMIT 1", (oid,))
            ordem = cur.fetchone()
            if not ordem:
                flash("Ordem de serviço não encontrada.", "error")
                return redirect(url_for("ordem_servico"))
            cur.execute(
                "SELECT os.idOsServico, os.idServico, os.quantidade, os.valorUnitario,"
                " os.valorTotal, os.observacao, s.descricao AS servico FROM tb_os_servico os"
                " JOIN tb_servico s ON s.idServico=os.idServico"
                " WHERE os.idOrdemServico=%s ORDER BY os.idOsServico", (oid,))
            servicos = cur.fetchall()
            cur.execute(
                "SELECT op.idOsPeca, op.idPeca, op.quantidade, op.valorUnitario,"
                " op.valorTotal, op.observacao, p.descricao AS peca, p.codigo,"
                " p.estoqueAtual FROM tb_os_peca op"
                " JOIN tb_peca p ON p.idPeca=op.idPeca"
                " WHERE op.idOrdemServico=%s ORDER BY op.idOsPeca", (oid,))
            pecas = cur.fetchall()
            cur.execute(
                "SELECT idServico, codigo, descricao, categoria, valorMaoDeObra"
                " FROM tb_servico WHERE ativo=1 ORDER BY descricao")
            servicos_catalogo = cur.fetchall()
            cur.execute(
                "SELECT idPeca, codigo, descricao, marca, valorVenda, estoqueAtual"
                " FROM tb_peca WHERE ativo=1 ORDER BY descricao")
            pecas_catalogo = cur.fetchall()
            cur.execute(
                "SELECT idPagamento, formaPagamento, valor, parcelas, valorParcela,"
                " dataPagamento, observacao FROM tb_os_pagamento"
                " WHERE idOrdemServico=%s ORDER BY dataPagamento DESC", (oid,))
            pagamentos = cur.fetchall()
            cur.execute(
                "SELECT COALESCE(SUM(valor), 0) AS total FROM tb_os_pagamento"
                " WHERE idOrdemServico=%s", (oid,))
            total_pago = (cur.fetchone() or {}).get("total") or 0
            cur.execute(
                "SELECT idStatus, descricao, cor FROM tb_status_os"
                " WHERE ativo=1 ORDER BY ordem, idStatus")
            status_options = cur.fetchall()
            cur.execute(
                "SELECT idResponsavelTecnico, nome FROM tb_responsavel_tecnico"
                " WHERE ativo=1 ORDER BY nome")
            tecnicos = cur.fetchall()
            cur.execute(
                "SELECT h.dataMovimentacao, h.observacao, s.descricao,"
                " u.nome AS usuario FROM tb_os_historico h"
                " LEFT JOIN tb_status_os s ON s.idStatus=h.idStatus"
                " LEFT JOIN tb_usuario u ON u.idUsuario=h.idUsuario"
                " WHERE h.idOrdemServico=%s ORDER BY h.dataMovimentacao DESC, h.idOsHistorico DESC",
                (oid,))
            historico = cur.fetchall()
    finally:
        con.close()
    return render_template(
        "views/ordem_servico/ver.html", o=ordem, servicos=servicos,
        pecas=pecas, pagamentos=pagamentos, historico=historico,
        total_pago=total_pago, payment_options=PAYMENT_OPTIONS,
        status_options=status_options,
        tecnicos=tecnicos,
        servicos_catalogo=servicos_catalogo,
        pecas_catalogo=pecas_catalogo,
        next_statuses=OS_STATUS_TRANSITIONS.get(int(ordem["idStatus"] or 1), set()),
        page_title=ordem["numeroOS"], active="ordem-servico", notoolbar=True)


def _os_redirect_detail(oid):
    return redirect(url_for("ordem_servico_detalhe", oid=oid))


def _os_payment_redirect(oid):
    if request.form.get("return_to") == "/financeiro":
        return redirect(url_for("financeiro"))
    return _os_redirect_detail(oid)


def _os_decimal(value, field_name):
    try:
        amount = Decimal((value or "").strip().replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError(f"O campo {field_name} deve ser um valor válido.") from exc
    if amount < 0:
        raise ValueError(f"O campo {field_name} não pode ser negativo.")
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _os_recalcular_totais(cur, oid):
    cur.execute(
        "SELECT COALESCE(SUM(valorTotal), 0) AS total FROM tb_os_servico"
        " WHERE idOrdemServico=%s", (oid,))
    mao_de_obra = Decimal(str((cur.fetchone() or {}).get("total") or 0))
    cur.execute(
        "SELECT COALESCE(SUM(valorTotal), 0) AS total FROM tb_os_peca"
        " WHERE idOrdemServico=%s", (oid,))
    pecas = Decimal(str((cur.fetchone() or {}).get("total") or 0))
    cur.execute(
        "SELECT COALESCE(valorDesconto, 0) AS desconto,"
        " COALESCE(valorAcrescimo, 0) AS acrescimo FROM tb_ordem_servico"
        " WHERE idOrdemServico=%s LIMIT 1", (oid,))
    valores = cur.fetchone()
    if not valores:
        raise ValueError("Ordem de serviço não encontrada.")
    desconto = Decimal(str(valores["desconto"] or 0))
    acrescimo = Decimal(str(valores["acrescimo"] or 0))
    total = max(Decimal("0.00"), pecas + mao_de_obra - desconto + acrescimo)
    cur.execute(
        "UPDATE tb_ordem_servico SET valorPecas=%s, valorMaoDeObra=%s,"
        " valorTotal=%s, updatedAt=NOW() WHERE idOrdemServico=%s",
        (pecas, mao_de_obra, total, oid))
    return pecas, mao_de_obra, total


def _os_registrar_historico(cur, oid, observacao):
    cur.execute("SELECT idStatus FROM tb_ordem_servico WHERE idOrdemServico=%s", (oid,))
    status = cur.fetchone()
    if not status:
        raise ValueError("Ordem de serviço não encontrada.")
    cur.execute(
        "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario, observacao)"
        " VALUES (%s,%s,%s,%s)",
        (oid, status["idStatus"], session.get("idUsuario"), observacao))


@app.post("/ordem-servico/<int:oid>/servicos")
@login_required
def ordem_servico_servico_salvar(oid):
    try:
        item_id = _form_int("idOsServico", minimum=1)
        service_id = _form_int("idServico", minimum=1)
        quantity = _form_int("quantidade", minimum=1)
        unit_price = _os_decimal(request.form.get("valorUnitario"), "valor unitário") \
            if (request.form.get("valorUnitario") or "").strip() else None
    except ValueError as exc:
        flash(str(exc), "error")
        return _os_redirect_detail(oid)
    observation = (request.form.get("observacao") or "").strip() or None
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute("SELECT idOrdemServico FROM tb_ordem_servico WHERE idOrdemServico=%s", (oid,))
            if not cur.fetchone():
                con.rollback()
                flash("Ordem de serviço não encontrada.", "error")
                return redirect(url_for("ordem_servico"))
            cur.execute(
                "SELECT valorMaoDeObra, descricao FROM tb_servico"
                " WHERE idServico=%s AND ativo=1 LIMIT 1", (service_id,))
            service = cur.fetchone()
            if not service:
                con.rollback()
                flash("Serviço não encontrado ou inativo.", "error")
                return _os_redirect_detail(oid)
            unit_price = unit_price if unit_price is not None else Decimal(str(service["valorMaoDeObra"] or 0))
            total = (unit_price * quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if item_id:
                cur.execute(
                    "UPDATE tb_os_servico SET idServico=%s, quantidade=%s, valorUnitario=%s,"
                    " valorTotal=%s, observacao=%s, updatedAt=NOW()"
                    " WHERE idOsServico=%s AND idOrdemServico=%s",
                    (service_id, quantity, unit_price, total, observation, item_id, oid))
                if cur.rowcount != 1:
                    con.rollback()
                    flash("Serviço da OS não encontrado.", "error")
                    return _os_redirect_detail(oid)
                history = f"Serviço atualizado: {service['descricao']}"
            else:
                cur.execute(
                    "INSERT INTO tb_os_servico (idOrdemServico, idServico, quantidade,"
                    " valorUnitario, valorTotal, observacao) VALUES (%s,%s,%s,%s,%s,%s)",
                    (oid, service_id, quantity, unit_price, total, observation))
                history = f"Serviço adicionado: {service['descricao']}"
            _os_recalcular_totais(cur, oid)
            _os_registrar_historico(cur, oid, history)
        con.commit()
    except (pymysql.MySQLError, ValueError):
        con.rollback()
        flash("Não foi possível salvar o serviço da OS.", "error")
        return _os_redirect_detail(oid)
    finally:
        con.close()
    flash("Serviço salvo com sucesso.", "success")
    return _os_redirect_detail(oid)


@app.post("/ordem-servico/<int:oid>/servicos/<int:item_id>/excluir")
@login_required
def ordem_servico_servico_excluir(oid, item_id):
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute(
                "DELETE FROM tb_os_servico WHERE idOsServico=%s AND idOrdemServico=%s",
                (item_id, oid))
            if cur.rowcount != 1:
                con.rollback()
                flash("Serviço da OS não encontrado.", "error")
                return _os_redirect_detail(oid)
            _os_recalcular_totais(cur, oid)
            _os_registrar_historico(cur, oid, "Serviço removido")
        con.commit()
    except (pymysql.MySQLError, ValueError):
        con.rollback()
        flash("Não foi possível remover o serviço da OS.", "error")
        return _os_redirect_detail(oid)
    finally:
        con.close()
    flash("Serviço removido com sucesso.", "success")
    return _os_redirect_detail(oid)


@app.post("/ordem-servico/<int:oid>/pecas")
@login_required
def ordem_servico_peca_salvar(oid):
    try:
        item_id = _form_int("idOsPeca", minimum=1)
        part_id = _form_int("idPeca", minimum=1)
        quantity = _form_int("quantidade", minimum=1)
        unit_price = _os_decimal(request.form.get("valorUnitario"), "valor unitário") \
            if (request.form.get("valorUnitario") or "").strip() else None
    except ValueError as exc:
        flash(str(exc), "error")
        return _os_redirect_detail(oid)
    observation = (request.form.get("observacao") or "").strip() or None
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute("SELECT idOrdemServico FROM tb_ordem_servico WHERE idOrdemServico=%s", (oid,))
            if not cur.fetchone():
                con.rollback()
                flash("Ordem de serviço não encontrada.", "error")
                return redirect(url_for("ordem_servico"))
            old_part_id = old_quantity = None
            if item_id:
                cur.execute(
                    "SELECT idPeca, quantidade FROM tb_os_peca"
                    " WHERE idOsPeca=%s AND idOrdemServico=%s FOR UPDATE", (item_id, oid))
                old_item = cur.fetchone()
                if not old_item:
                    con.rollback()
                    flash("Peça da OS não encontrada.", "error")
                    return _os_redirect_detail(oid)
                old_part_id, old_quantity = old_item["idPeca"], int(old_item["quantidade"])
            cur.execute(
                "SELECT idPeca, descricao, valorVenda, estoqueAtual FROM tb_peca"
                " WHERE idPeca=%s AND ativo=1 FOR UPDATE", (part_id,))
            part = cur.fetchone()
            if not part:
                con.rollback()
                flash("Peça não encontrada ou inativa.", "error")
                return _os_redirect_detail(oid)
            unit_price = unit_price if unit_price is not None else Decimal(str(part["valorVenda"] or 0))
            if item_id and old_part_id == part_id:
                difference = quantity - old_quantity
                if difference > int(part["estoqueAtual"] or 0):
                    con.rollback()
                    flash("Estoque insuficiente para a nova quantidade.", "error")
                    return _os_redirect_detail(oid)
                if difference:
                    cur.execute("UPDATE tb_peca SET estoqueAtual=estoqueAtual-%s WHERE idPeca=%s",
                                (difference, part_id))
            else:
                if int(part["estoqueAtual"] or 0) < quantity:
                    con.rollback()
                    flash("Estoque insuficiente para esta peça.", "error")
                    return _os_redirect_detail(oid)
                if item_id:
                    cur.execute("UPDATE tb_peca SET estoqueAtual=estoqueAtual+%s WHERE idPeca=%s",
                                (old_quantity, old_part_id))
                cur.execute("UPDATE tb_peca SET estoqueAtual=estoqueAtual-%s WHERE idPeca=%s",
                            (quantity, part_id))
            total = (unit_price * quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if item_id:
                cur.execute(
                    "UPDATE tb_os_peca SET idPeca=%s, quantidade=%s, valorUnitario=%s,"
                    " valorTotal=%s, observacao=%s, updatedAt=NOW()"
                    " WHERE idOsPeca=%s AND idOrdemServico=%s",
                    (part_id, quantity, unit_price, total, observation, item_id, oid))
                history = f"Peça atualizada: {part['descricao']}"
            else:
                cur.execute(
                    "INSERT INTO tb_os_peca (idOrdemServico, idPeca, quantidade,"
                    " valorUnitario, valorTotal, observacao) VALUES (%s,%s,%s,%s,%s,%s)",
                    (oid, part_id, quantity, unit_price, total, observation))
                history = f"Peça adicionada: {part['descricao']}"
            _os_recalcular_totais(cur, oid)
            _os_registrar_historico(cur, oid, history)
        con.commit()
    except (pymysql.MySQLError, ValueError):
        con.rollback()
        flash("Não foi possível salvar a peça da OS.", "error")
        return _os_redirect_detail(oid)
    finally:
        con.close()
    flash("Peça salva com sucesso.", "success")
    return _os_redirect_detail(oid)


@app.post("/ordem-servico/<int:oid>/pecas/<int:item_id>/excluir")
@login_required
def ordem_servico_peca_excluir(oid, item_id):
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute(
                "SELECT idPeca, quantidade FROM tb_os_peca"
                " WHERE idOsPeca=%s AND idOrdemServico=%s FOR UPDATE", (item_id, oid))
            item = cur.fetchone()
            if not item:
                con.rollback()
                flash("Peça da OS não encontrada.", "error")
                return _os_redirect_detail(oid)
            cur.execute("UPDATE tb_peca SET estoqueAtual=estoqueAtual+%s WHERE idPeca=%s",
                        (item["quantidade"], item["idPeca"]))
            cur.execute("DELETE FROM tb_os_peca WHERE idOsPeca=%s AND idOrdemServico=%s",
                        (item_id, oid))
            _os_recalcular_totais(cur, oid)
            _os_registrar_historico(cur, oid, "Peça removida e estoque devolvido")
        con.commit()
    except (pymysql.MySQLError, ValueError):
        con.rollback()
        flash("Não foi possível remover a peça da OS.", "error")
        return _os_redirect_detail(oid)
    finally:
        con.close()
    flash("Peça removida e estoque devolvido.", "success")
    return _os_redirect_detail(oid)


@app.post("/ordem-servico/<int:oid>/editar")
@login_required
def ordem_servico_editar(oid):
    prioridade = (request.form.get("prioridade") or "Normal").strip()
    origem = (request.form.get("origemOS") or "Walk-in").strip()
    tanque = (request.form.get("tanqueCombustivel") or "1/2").strip()
    if prioridade not in OS_PRIORITY_OPTIONS or origem not in OS_ORIGIN_OPTIONS or tanque not in OS_TANQUE_OPTIONS:
        flash("Dados da OS inválidos.", "error")
        return _os_redirect_detail(oid)
    try:
        km_atual = int((request.form.get("kmAtual") or "").strip())
        if km_atual < 0:
            raise ValueError
    except ValueError:
        flash("A quilometragem deve ser um número inteiro maior ou igual a zero.", "error")
        return _os_redirect_detail(oid)
    tecnico_raw = (request.form.get("idResponsavelTecnico") or "").strip()
    try:
        tecnico_id = int(tecnico_raw) if tecnico_raw else None
    except ValueError:
        flash("Mecânico responsável inválido.", "error")
        return _os_redirect_detail(oid)
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute("SELECT idStatus FROM tb_ordem_servico WHERE idOrdemServico=%s LIMIT 1", (oid,))
            ordem = cur.fetchone()
            if not ordem:
                con.rollback()
                flash("Ordem de serviço não encontrada.", "error")
                return redirect(url_for("ordem_servico"))
            if tecnico_id is not None:
                cur.execute(
                    "SELECT idResponsavelTecnico FROM tb_responsavel_tecnico"
                    " WHERE idResponsavelTecnico=%s AND ativo=1 LIMIT 1", (tecnico_id,))
                if not cur.fetchone():
                    flash("Mecânico responsável não encontrado.", "error")
                    return _os_redirect_detail(oid)
            cur.execute(
                "UPDATE tb_ordem_servico SET idResponsavelTecnico=%s,"
                " dataPrevisaoConclusao=%s, kmAtual=%s, tanqueCombustivel=%s,"
                " prioridade=%s, origemOS=%s, observacao=%s, laudoTecnico=%s, updatedAt=NOW()"
                " WHERE idOrdemServico=%s",
                (tecnico_id, _os_datetime_value(request.form.get("dataPrevisaoConclusao")),
                 km_atual, tanque, prioridade, origem,
                 (request.form.get("observacao") or "").strip() or None,
                 (request.form.get("laudoTecnico") or "").strip() or None, oid))
            cur.execute(
                "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario,"
                " observacao, kmAtual) VALUES (%s,%s,%s,%s,%s)",
                (oid, ordem["idStatus"], session.get("idUsuario"),
                 "Dados da OS atualizados", km_atual))
        con.commit()
    except pymysql.MySQLError:
        con.rollback()
        flash("Não foi possível atualizar a OS. Verifique os dados e tente novamente.", "error")
        return _os_redirect_detail(oid)
    finally:
        con.close()
    flash("Dados da OS atualizados com sucesso.", "success")
    return _os_redirect_detail(oid)


@app.post("/ordem-servico/<int:oid>/status")
@login_required
def ordem_servico_status(oid):
    try:
        novo_status = int((request.form.get("idStatus") or "").strip())
    except ValueError:
        flash("Status inválido.", "error")
        return _os_redirect_detail(oid)
    observacao = (request.form.get("observacao") or "").strip() or None
    telegram_text = None
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute(
                "SELECT o.idStatus, o.idOrcamento, o.numeroOS, c.nome AS cliente,"
                " v.placa, v.modelo"
                " FROM tb_ordem_servico o JOIN tb_cliente c ON c.idCliente=o.idCliente"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " WHERE o.idOrdemServico=%s LIMIT 1", (oid,))
            ordem = cur.fetchone()
            if not ordem:
                con.rollback()
                flash("Ordem de serviço não encontrada.", "error")
                return redirect(url_for("ordem_servico"))
            atual = int(ordem["idStatus"] or 1)
            if novo_status == atual:
                con.rollback()
                flash("A OS já está nesse status.", "error")
                return _os_redirect_detail(oid)
            if novo_status not in OS_STATUS_TRANSITIONS.get(atual, set()):
                con.rollback()
                flash("Transição de status não permitida para esta OS.", "error")
                return _os_redirect_detail(oid)
            cur.execute("SELECT descricao FROM tb_status_os WHERE idStatus=%s AND ativo=1 LIMIT 1", (novo_status,))
            destino = cur.fetchone()
            if not destino:
                con.rollback()
                flash("Status de destino inválido.", "error")
                return _os_redirect_detail(oid)
            fields = ["idStatus=%s", "updatedAt=NOW()"]
            params = [novo_status]
            if novo_status == 8:
                fields.append("dataConclusao=COALESCE(dataConclusao, NOW())")
            if novo_status == 10:
                fields.append("dataEntrega=COALESCE(dataEntrega, NOW())")
            params.append(oid)
            cur.execute("UPDATE tb_ordem_servico SET " + ", ".join(fields) + " WHERE idOrdemServico=%s", params)
            budget_status = {2: "APROVADO", 3: "REPROVADO", 9: "CANCELADO"}.get(novo_status)
            if ordem.get("idOrcamento") and budget_status:
                budget_fields = ["status=%s", "updatedAt=NOW()"]
                budget_params = [budget_status]
                if novo_status == 2:
                    budget_fields += ["aprovadoPor=%s", "dataAprovacao=NOW()", "motivoReprovacao=NULL"]
                    budget_params.append(session.get("nome") or "Oficina")
                elif novo_status == 3:
                    budget_fields += ["aprovadoPor=NULL", "dataAprovacao=NULL", "motivoReprovacao=%s"]
                    budget_params.append(observacao or "Orçamento reprovado pela oficina")
                elif novo_status == 9:
                    budget_fields += ["motivoReprovacao=%s"]
                    budget_params.append(observacao or "Orçamento cancelado pela oficina")
                budget_params.append(ordem["idOrcamento"])
                cur.execute(
                    "UPDATE tb_orcamento SET " + ", ".join(budget_fields)
                    + " WHERE idOrcamento=%s", budget_params)
            history_note = observacao or ("Status alterado para " + destino["descricao"])
            cur.execute(
                "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario, observacao)"
                " VALUES (%s,%s,%s,%s)",
                (oid, novo_status, session.get("idUsuario"), history_note))
            telegram_text = _telegram_os_text(
                ordem, destino["descricao"], observacao,
                evento="Status da OS atualizado")
        con.commit()
    except pymysql.MySQLError:
        con.rollback()
        flash("Não foi possível atualizar o status da OS.", "error")
        return _os_redirect_detail(oid)
    finally:
        con.close()
    _notify_telegram(telegram_text)
    flash("Status da OS atualizado com sucesso.", "success")
    return _os_redirect_detail(oid)


@app.post("/ordem-servico/<int:oid>/pagamento")
@login_required
def ordem_servico_pagamento(oid):
    forma = (request.form.get("formaPagamento") or "").strip()
    if forma not in PAYMENT_OPTIONS:
        flash("Forma de pagamento inválida.", "error")
        return _os_payment_redirect(oid)
    try:
        valor = Decimal((request.form.get("valor") or "").strip().replace(",", "."))
        parcelas = int((request.form.get("parcelas") or "1").strip())
        if valor <= 0 or parcelas < 1:
            raise ValueError
    except (InvalidOperation, ValueError):
        flash("Informe um valor de pagamento válido.", "error")
        return _os_payment_redirect(oid)
    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute(
                "SELECT valorTotal FROM tb_ordem_servico WHERE idOrdemServico=%s LIMIT 1", (oid,))
            ordem = cur.fetchone()
            if not ordem:
                con.rollback()
                flash("Ordem de serviço não encontrada.", "error")
                return redirect(url_for("ordem_servico"))
            cur.execute(
                "SELECT COALESCE(SUM(valor), 0) AS total FROM tb_os_pagamento"
                " WHERE idOrdemServico=%s", (oid,))
            pago = Decimal(str((cur.fetchone() or {}).get("total") or 0))
            total = Decimal(str(ordem["valorTotal"] or 0))
            if total <= 0 or pago + valor > total:
                con.rollback()
                flash("O pagamento não pode ultrapassar o saldo da OS.", "error")
                return _os_payment_redirect(oid)
            cur.execute(
                "INSERT INTO tb_os_pagamento (idOrdemServico, formaPagamento, valor,"
                " parcelas, valorParcela, observacao, criadoPor) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (oid, forma, valor, parcelas, valor / parcelas,
                 (request.form.get("observacao") or "").strip() or None,
                 session.get("idUsuario")))
            cur.execute("UPDATE tb_ordem_servico SET formaPagamento=%s, updatedAt=NOW() WHERE idOrdemServico=%s",
                        (forma, oid))
            cur.execute("SELECT idStatus FROM tb_ordem_servico WHERE idOrdemServico=%s", (oid,))
            status_id = cur.fetchone()["idStatus"]
            cur.execute(
                "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario, observacao)"
                " VALUES (%s,%s,%s,%s)",
                (oid, status_id, session.get("idUsuario"),
                 f"Pagamento registrado: {forma} - {brl_f(valor)}"))
        con.commit()
    except pymysql.MySQLError:
        con.rollback()
        flash("Não foi possível registrar o pagamento.", "error")
        return _os_payment_redirect(oid)
    finally:
        con.close()
    flash("Pagamento registrado com sucesso.", "success")
    return _os_payment_redirect(oid)


@app.post("/ordem-servico/<int:oid>/pagamento/<int:pid>/editar")
@login_required
def ordem_servico_pagamento_editar(oid, pid):
    forma = (request.form.get("formaPagamento") or "").strip()
    if forma not in PAYMENT_OPTIONS:
        flash("Forma de pagamento inválida.", "error")
        return _os_payment_redirect(oid)
    try:
        valor = Decimal((request.form.get("valor") or "").strip().replace(",", "."))
        parcelas = int((request.form.get("parcelas") or "1").strip())
        if valor <= 0 or parcelas < 1:
            raise ValueError
    except (InvalidOperation, ValueError):
        flash("Informe um valor de pagamento válido.", "error")
        return _os_payment_redirect(oid)

    con = db()
    try:
        con.begin()
        with con.cursor() as cur:
            cur.execute(
                "SELECT p.idPagamento, o.valorTotal, o.idStatus FROM tb_os_pagamento p"
                " JOIN tb_ordem_servico o ON o.idOrdemServico=p.idOrdemServico"
                " WHERE p.idPagamento=%s AND p.idOrdemServico=%s LIMIT 1 FOR UPDATE",
                (pid, oid))
            pagamento = cur.fetchone()
            if not pagamento:
                con.rollback()
                flash("Pagamento não encontrado.", "error")
                return _os_payment_redirect(oid)
            cur.execute(
                "SELECT COALESCE(SUM(valor),0) AS total FROM tb_os_pagamento"
                " WHERE idOrdemServico=%s AND idPagamento<>%s", (oid, pid))
            outros = Decimal(str((cur.fetchone() or {}).get("total") or 0))
            total_os = Decimal(str(pagamento["valorTotal"] or 0))
            if total_os <= 0 or outros + valor > total_os:
                con.rollback()
                flash("O pagamento atualizado não pode ultrapassar o total da OS.", "error")
                return _os_payment_redirect(oid)
            cur.execute(
                "UPDATE tb_os_pagamento SET formaPagamento=%s, valor=%s, parcelas=%s,"
                " valorParcela=%s, observacao=%s WHERE idPagamento=%s AND idOrdemServico=%s",
                (forma, valor, parcelas, valor / parcelas,
                 (request.form.get("observacao") or "").strip() or None, pid, oid))
            cur.execute(
                "UPDATE tb_ordem_servico SET formaPagamento=%s, updatedAt=NOW()"
                " WHERE idOrdemServico=%s", (forma, oid))
            cur.execute(
                "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario, observacao)"
                " VALUES (%s,%s,%s,%s)",
                (oid, pagamento["idStatus"], session.get("idUsuario"),
                 f"Pagamento editado: {forma} - {brl_f(valor)}"))
        con.commit()
    except pymysql.MySQLError:
        con.rollback()
        flash("Não foi possível editar o pagamento.", "error")
        return _os_payment_redirect(oid)
    finally:
        con.close()
    flash("Pagamento atualizado com sucesso.", "success")
    return _os_payment_redirect(oid)


# ---------- USUÁRIOS ----------
@app.get("/usuarios")
@login_required
def usuarios():
    q = (request.args.get("q") or "").strip()
    con = db()
    try:
        with con.cursor() as cur:
            if q:
                like = f"%{q}%"
                cur.execute(
                    "SELECT u.*, GROUP_CONCAT(p.perfil SEPARATOR ', ') AS perfis"
                    " FROM tb_usuario u LEFT JOIN tb_usuario_perfil p"
                    " ON p.idUsuario=u.idUsuario AND p.ativo=1"
                    " WHERE u.login LIKE %s OR u.nome LIKE %s OR u.email LIKE %s"
                    " GROUP BY u.idUsuario ORDER BY u.nome",
                    (like, like, like),
                )
            else:
                cur.execute(
                    "SELECT u.*, GROUP_CONCAT(p.perfil SEPARATOR ', ') AS perfis"
                    " FROM tb_usuario u LEFT JOIN tb_usuario_perfil p"
                    " ON p.idUsuario=u.idUsuario AND p.ativo=1"
                    " GROUP BY u.idUsuario ORDER BY u.nome"
                )
            lista = cur.fetchall()
    finally:
        con.close()
    return render_template("views/usuarios/usuarios.html", usuarios=lista, q=q,
                           page_title="Usuários", active="usuarios")


# ---------- USUÁRIOS: ver / novo / editar / ativar / excluir / senha ----------
def get_usuario(uid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT u.*, GROUP_CONCAT(p.perfil SEPARATOR ', ') AS perfis"
                " FROM tb_usuario u LEFT JOIN tb_usuario_perfil p"
                " ON p.idUsuario=u.idUsuario AND p.ativo=1"
                " WHERE u.idUsuario=%s GROUP BY u.idUsuario", (uid,))
            return cur.fetchone()
    finally:
        con.close()


def save_perfil(cur, uid, perfil):
    cur.execute("UPDATE tb_usuario_perfil SET ativo=0 WHERE idUsuario=%s", (uid,))
    perfil = (perfil or "").strip()
    if perfil:
        cur.execute(
            "INSERT INTO tb_usuario_perfil (idUsuario, perfil, ativo)"
            " VALUES (%s,%s,1)", (uid, perfil))


def perfis_existentes():
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT DISTINCT perfil FROM tb_usuario_perfil ORDER BY perfil")
            return [r["perfil"] for r in cur.fetchall()]
    except Exception:
        return []
    finally:
        con.close()


@app.get("/usuarios/novo")
@login_required
def usuario_novo():
    return render_template("views/usuarios/form.html", u=None,
                           perfis_list=perfis_existentes(),
                           page_title="Novo usuário", active="usuarios")


@app.post("/usuarios/novo")
@login_required
def usuario_criar():
    login = (request.form.get("login") or "").strip()
    nome = (request.form.get("nome") or "").strip()
    email = (request.form.get("email") or "").strip()
    telefone = (request.form.get("telefone") or "").strip()
    senha = request.form.get("senha") or ""
    perfil = (request.form.get("perfil") or "").strip()
    if not login or not nome or not email or not senha:
        flash("Preencha login, nome, e-mail e senha.", "error")
        return redirect(url_for("usuario_novo"))
    if len(senha) < 4:
        flash("A senha deve ter ao menos 4 caracteres.", "error")
        return redirect(url_for("usuario_novo"))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idUsuario FROM tb_usuario WHERE login=%s OR email=%s LIMIT 1",
                        (login, email))
            if cur.fetchone():
                flash("Login ou e-mail já cadastrado.", "error")
                return redirect(url_for("usuario_novo"))
            cur.execute(
                "INSERT INTO tb_usuario (login, nome, email, telefone, senha, senha_hash, ativo)"
                " VALUES (%s,%s,%s,%s,%s,%s,1)",
                (login, nome, email, telefone or None, senha, sha256(senha)))
            save_perfil(cur, cur.lastrowid, perfil)
        flash(f"Usuário {login} cadastrado com sucesso!", "success")
        return redirect(url_for("usuarios"))
    finally:
        con.close()


@app.get("/usuarios/<int:uid>")
@login_required
def usuario_ver(uid):
    u = get_usuario(uid)
    if not u:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("usuarios"))
    con = db()
    try:
        with con.cursor() as cur:
            try:
                cur.execute(
                    "SELECT tokenSessao, ipAddress, dataLogin, dataLogout, ativa"
                    " FROM tb_usuario_sessao WHERE idUsuario=%s"
                    " ORDER BY dataLogin DESC LIMIT 5", (uid,))
                sessoes = cur.fetchall()
            except Exception:
                sessoes = []
    finally:
        con.close()
    return render_template("views/usuarios/ver.html", u=u, sessoes=sessoes,
                           page_title=f"Usuário: {u['login']}", active="usuarios")


@app.get("/usuarios/<int:uid>/editar")
@login_required
def usuario_editar(uid):
    u = get_usuario(uid)
    if not u:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("usuarios"))
    return render_template("views/usuarios/form.html", u=u,
                           perfis_list=perfis_existentes(),
                           page_title=f"Editar: {u['login']}", active="usuarios")


@app.post("/usuarios/<int:uid>/editar")
@login_required
def usuario_atualizar(uid):
    u = get_usuario(uid)
    if not u:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("usuarios"))
    nome = (request.form.get("nome") or "").strip()
    email = (request.form.get("email") or "").strip()
    telefone = (request.form.get("telefone") or "").strip()
    perfil = (request.form.get("perfil") or "").strip()
    if not nome or not email:
        flash("Preencha nome e e-mail.", "error")
        return redirect(url_for("usuario_editar", uid=uid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idUsuario FROM tb_usuario WHERE email=%s AND idUsuario<>%s LIMIT 1",
                        (email, uid))
            if cur.fetchone():
                flash("E-mail já usado por outro usuário.", "error")
                return redirect(url_for("usuario_editar", uid=uid))
            cur.execute(
                "UPDATE tb_usuario SET nome=%s, email=%s, telefone=%s WHERE idUsuario=%s",
                (nome, email, telefone or None, uid))
            save_perfil(cur, uid, perfil)
        if uid == session.get("idUsuario"):
            session["nome"] = nome
            session["email"] = email
        flash("Usuário atualizado com sucesso!", "success")
        return redirect(url_for("usuario_ver", uid=uid))
    finally:
        con.close()


@app.post("/usuarios/<int:uid>/alternar")
@login_required
def usuario_alternar(uid):
    if uid == session.get("idUsuario"):
        flash("Você não pode desativar seu próprio usuário.", "error")
        return redirect(url_for("usuarios"))
    u = get_usuario(uid)
    if not u:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("usuarios"))
    novo = 0 if int(u["ativo"] or 0) == 1 else 1
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("UPDATE tb_usuario SET ativo=%s WHERE idUsuario=%s", (novo, uid))
    finally:
        con.close()
    flash(f"Usuário {u['login']} {'reativado' if novo else 'desativado'}!", "success")
    return redirect(url_for("usuarios"))


@app.post("/usuarios/<int:uid>/excluir")
@login_required
def usuario_excluir(uid):
    if uid == session.get("idUsuario"):
        flash("Você não pode excluir seu próprio usuário.", "error")
        return redirect(url_for("usuarios"))
    u = get_usuario(uid)
    if not u:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("usuarios"))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("DELETE FROM tb_usuario_perfil WHERE idUsuario=%s", (uid,))
            try:
                cur.execute("DELETE FROM tb_usuario_sessao WHERE idUsuario=%s", (uid,))
            except Exception:
                pass
            try:
                cur.execute("DELETE FROM tb_usuario WHERE idUsuario=%s", (uid,))
            except pymysql.err.IntegrityError:
                flash(f"Não foi possível excluir {u['login']}: há registros vinculados."
                      " Desative o usuário em vez disso.", "error")
                return redirect(url_for("usuarios"))
        flash(f"Usuário {u['login']} excluído!", "success")
        return redirect(url_for("usuarios"))
    finally:
        con.close()


@app.get("/usuarios/<int:uid>/senha")
@login_required
def usuario_senha(uid):
    u = get_usuario(uid)
    if not u:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("usuarios"))
    return render_template("views/usuarios/senha.html", u=u,
                           page_title=f"Senha: {u['login']}", active="usuarios")


@app.post("/usuarios/<int:uid>/senha")
@login_required
def usuario_senha_salvar(uid):
    u = get_usuario(uid)
    if not u:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for("usuarios"))
    nova = request.form.get("nova") or ""
    conf = request.form.get("conf") or ""
    if len(nova) < 4:
        flash("A nova senha deve ter ao menos 4 caracteres.", "error")
        return redirect(url_for("usuario_senha", uid=uid))
    if nova != conf:
        flash("A confirmação não confere.", "error")
        return redirect(url_for("usuario_senha", uid=uid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "UPDATE tb_usuario SET senha=%s, senha_hash=%s,"
                " tentativasLogin=0, bloqueadoAte=NULL, deveRedefinirSenha=0"
                " WHERE idUsuario=%s", (nova, sha256(nova), uid))
    finally:
        con.close()
    flash(f"Senha de {u['login']} alterada com sucesso!", "success")
    return redirect(url_for("usuario_ver", uid=uid))


# ---------- PERFIL / MUDAR SENHA (usuário logado) ----------
@app.template_filter("dmyhms")
def dmyhms_f(v):
    if not v:
        return "—"
    if isinstance(v, str):
        return f"{v[8:10]}/{v[5:7]}/{v[0:4]} às {v[11:19]}" if len(v) >= 19 else v
    return v.strftime("%d/%m/%Y às %H:%M:%S")


@app.get("/perfil")
@login_required
def perfil():
    u = get_usuario(session["idUsuario"])
    con = db()
    try:
        with con.cursor() as cur:
            try:
                cur.execute(
                    "SELECT tokenSessao, ipAddress, dataLogin, dataLogout, ativa"
                    " FROM tb_usuario_sessao WHERE idUsuario=%s"
                    " ORDER BY dataLogin DESC LIMIT 5", (session["idUsuario"],))
                sessoes = cur.fetchall()
            except Exception:
                sessoes = []
    finally:
        con.close()
    return render_template("views/perfil/perfil.html", u=u, sessoes=sessoes,
                           page_title="Meu perfil", active="perfil", notoolbar=True,
                           crumbs=[("Usuários", url_for("usuarios")), ("Meu perfil", None)])


def _eventos_atividades(uid, limit_sessoes=500):
    """Monta a linha do tempo de atividades do usuário a partir das sessões."""
    con = db()
    try:
        with con.cursor() as cur:
            try:
                cur.execute(
                    "SELECT ipAddress, dataLogin, dataLogout"
                    " FROM tb_usuario_sessao WHERE idUsuario=%s"
                    " ORDER BY dataLogin DESC LIMIT %s", (uid, int(limit_sessoes)))
                sessoes = cur.fetchall()
            except Exception:
                sessoes = []
    finally:
        con.close()
    evs = []
    for s in sessoes:
        dl, do = s.get("dataLogin"), s.get("dataLogout")
        if dl:
            evs.append({"dt": dl, "ip": s.get("ipAddress"),
                        "acao": "Login",
                        "descricao": "Acesso ao sistema realizado com sucesso."})
        if do:
            evs.append({"dt": do, "ip": s.get("ipAddress"),
                        "acao": "Logout",
                        "descricao": "Sessão encerrada no sistema."})
    def _key(e):
        try:
            return e["dt"].strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            return str(e["dt"] or "")
    evs.sort(key=_key, reverse=True)
    return evs


def _ev_to_json(e):
    dt = e.get("dt")
    try:
        br = dt.strftime("%d/%m/%Y às %H:%M:%S") if hasattr(dt, "strftime") else str(dt or "-")
        iso = dt.strftime("%Y-%m-%dT%H:%M:%S") if hasattr(dt, "strftime") else ""
    except Exception:
        br, iso = str(dt or "-"), ""
    return {"data_hora": br, "data_iso": iso, "ip": e.get("ip") or "-",
            "acao": e.get("acao"), "descricao": e.get("descricao"), "status": "Sucesso"}


@app.get("/perfil/atividades/")
@login_required
def perfil_atividades():
    u = get_usuario(session["idUsuario"])
    return render_template("views/perfil/atividades.html", u=u,
                           page_title="Minhas atividades", active="perfil", notoolbar=True,
                           crumbs=[("Usuários", url_for("usuarios")),
                                   ("Meu perfil", url_for("perfil")),
                                   ("Atividades", None)])


@app.get("/api/perfil/atividades")
@login_required
def api_perfil_atividades():
    """JSON das atividades do usuário logado (para a tabela AJAX com paginação)."""
    t0 = datetime.now()
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page") or 15)
    except (TypeError, ValueError):
        per_page = 15
    per_page = min(max(per_page, 5), 100)
    evs = _eventos_atividades(session["idUsuario"])
    total = len(evs)
    pages = max((total + per_page - 1) // per_page, 1)
    page = min(page, pages)
    ini = (page - 1) * per_page
    items = [_ev_to_json(e) for e in evs[ini:ini + per_page]]
    resp = make_response(jsonify({
        "ok": True, "page": page, "per_page": per_page,
        "total": total, "pages": pages,
        "ms": int((datetime.now() - t0).total_seconds() * 1000),
        "atividades": items,
    }))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.post("/perfil")
@login_required
def perfil_salvar():
    uid = session["idUsuario"]
    nome = (request.form.get("nome") or "").strip()
    email = (request.form.get("email") or "").strip()
    telefone = (request.form.get("telefone") or "").strip()
    if not nome or not email:
        flash("Preencha nome e e-mail.", "error")
        return redirect(url_for("perfil"))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idUsuario FROM tb_usuario WHERE email=%s AND idUsuario<>%s LIMIT 1",
                        (email, uid))
            if cur.fetchone():
                flash("E-mail já usado por outro usuário.", "error")
                return redirect(url_for("perfil"))
            cur.execute(
                "UPDATE tb_usuario SET nome=%s, email=%s, telefone=%s WHERE idUsuario=%s",
                (nome, email, telefone or None, uid))
        session["nome"] = nome
        session["email"] = email
        flash("Perfil atualizado com sucesso!", "success")
        return redirect(url_for("perfil"))
    finally:
        con.close()


@app.get("/mudar-senha")
@login_required
def mudar_senha():
    return redirect(url_for("perfil") + "#seguranca")


@app.post("/mudar-senha")
@login_required
def mudar_senha_salvar():
    atual = request.form.get("atual") or ""
    nova = request.form.get("nova") or ""
    conf = request.form.get("conf") or ""
    u = get_usuario(session["idUsuario"])
    ok_atual = (sha256(atual) == (u.get("senha_hash") or "")) or (atual == (u.get("senha") or ""))
    if not ok_atual:
        flash("Senha atual incorreta.", "error")
        return redirect(url_for("perfil") + "#seguranca")
    senha_forte = (
        len(nova) >= 8
        and re.search(r"[^A-Za-z0-9]", nova)
        and re.search(r"[0-9]", nova)
        and re.search(r"[A-Z]", nova)
        and re.search(r"[a-z]", nova)
    )
    if not senha_forte:
        flash("A nova senha deve ter no mínimo 8 caracteres, incluindo especial, número, maiúscula e minúscula.", "error")
        return redirect(url_for("perfil") + "#seguranca")
    if nova != conf:
        flash("A confirmação não confere.", "error")
        return redirect(url_for("perfil") + "#seguranca")
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "UPDATE tb_usuario SET senha=%s, senha_hash=%s, deveRedefinirSenha=0"
                " WHERE idUsuario=%s", (nova, sha256(nova), session["idUsuario"]))
    finally:
        con.close()
    flash("Senha alterada com sucesso!", "success")
    return redirect(url_for("perfil") + "#seguranca")


# ---------- CLIENTES ----------
@app.get("/api/cep/<cep>")
@login_required
def api_cep(cep):
    """Consulta um CEP no ViaCEP sem expor a chamada externa ao navegador."""
    import json
    import urllib.error
    import urllib.request

    cep = re.sub(r"\D", "", cep or "")
    if len(cep) != 8:
        return jsonify({"ok": False, "erro": "CEP deve conter 8 dígitos."}), 400
    try:
        req = urllib.request.Request(
            f"https://viacep.com.br/ws/{cep}/json/",
            headers={"Accept": "application/json", "User-Agent": "ConectOficina/1.0"},
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
        if data.get("erro"):
            return jsonify({"ok": False, "erro": "CEP não encontrado."}), 404
        return jsonify({
            "ok": True,
            "logradouro": data.get("logradouro") or "",
            "complemento": data.get("complemento") or "",
            "bairro": data.get("bairro") or "",
            "cidade": data.get("localidade") or "",
            "uf": data.get("uf") or "",
        })
    except (urllib.error.URLError, TimeoutError, ValueError):
        return jsonify({"ok": False, "erro": "Não foi possível consultar o CEP agora."}), 502


@app.get("/clientes")
@login_required
def clientes():
    q = (request.args.get("q") or "").strip()
    con = db()
    try:
        with con.cursor() as cur:
            if q:
                like = f"%{q}%"
                cur.execute(
                    "SELECT * FROM tb_cliente"
                    " WHERE nome LIKE %s OR email LIKE %s OR telefone LIKE %s"
                    " OR telefone2 LIKE %s OR whatsapp LIKE %s OR cpfCnpj LIKE %s"
                    " OR idCliente IN (SELECT idCliente FROM tb_cliente_contato"
                    " WHERE nome LIKE %s OR telefone LIKE %s OR whatsapp LIKE %s OR email LIKE %s)"
                    " ORDER BY nome", (like, like, like, like, like, like,
                                       like, like, like, like))
            else:
                cur.execute("SELECT * FROM tb_cliente ORDER BY nome")
            lista = cur.fetchall()
    finally:
        con.close()
    return render_template("views/clientes/clientes.html", clientes=lista, q=q,
                           page_title="Clientes", active="clientes")


@app.get("/clientes/novo")
@login_required
def cliente_novo():
    return render_template("views/clientes/form.html",
                           page_title="Novo cliente", active="clientes", form_page=True)


@app.post("/clientes/novo")
@login_required
def cliente_criar():
    nome = (request.form.get("nome") or "").strip()
    cpf = (request.form.get("cpfCnpj") or "").strip()
    email = (request.form.get("email") or "").strip()
    nasc = (request.form.get("dataNascimento") or "").strip()
    obs = (request.form.get("observacao") or "").strip()
    telegram_text = None
    telegram_markup = None
    if not nome:
        flash("Informe ao menos o nome do cliente.", "error")
        return redirect(url_for("cliente_novo"))
    # Telefones dinâmicos: [(tipo, numero)]
    fones = [(t.strip(), (n or "").strip())
             for t, n in zip(request.form.getlist("fone_tipo"),
                             request.form.getlist("fone_numero"))]
    fones = [(t, n) for t, n in fones if n]
    try:
        fone_princ = int(request.form.get("fone_principal") or 0)
    except ValueError:
        fone_princ = 0
    if fones and not (0 <= fone_princ < len(fones)):
        fone_princ = 0
    # Endereços dinâmicos
    ends = []
    keys = ["end_logradouro", "end_numero", "end_complemento", "end_bairro",
            "end_cidade", "end_uf", "end_cep"]
    lists = [request.form.getlist(k) for k in keys]
    for vals in zip(*lists):
        vals = [(v or "").strip() for v in vals]
        if vals[0] and vals[4] and vals[5]:  # logradouro, cidade, uf
            ends.append(vals)
    try:
        end_princ = int(request.form.get("end_principal") or 0)
    except ValueError:
        end_princ = 0
    if ends and not (0 <= end_princ < len(ends)):
        end_princ = 0
    # Sincroniza colunas da tb_cliente com o principal
    tel = fones[fone_princ][1] if fones else None
    whats = next((n for t, n in fones if t.lower() == "whatsapp"), None)
    if whats is None and fones and fones[fone_princ][0].lower() in ("celular", "whatsapp"):
        whats = fones[fone_princ][1]
    tel2 = next((n for i, (_, n) in enumerate(fones) if i != fone_princ), None)
    if cpf:
        con0 = db()
        try:
            with con0.cursor() as cur:
                cur.execute("SELECT idCliente FROM tb_cliente WHERE cpfCnpj=%s LIMIT 1", (cpf,))
                if cur.fetchone():
                    flash("CPF/CNPJ já cadastrado.", "error")
                    return redirect(url_for("cliente_novo"))
        finally:
            con0.close()
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "INSERT INTO tb_cliente (nome, cpfCnpj, email, telefone, telefone2,"
                " whatsapp, dataNascimento, observacao, ativo, criadoPor)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1,%s)",
                (nome, cpf or None, email or None, tel, tel2, whats,
                 nasc or None, obs or None, session.get("idUsuario")))
            cid = cur.lastrowid
            for i, (tipo, numero) in enumerate(fones):
                cur.execute(
                    "INSERT INTO tb_cliente_contato (idCliente, nome, parentesco,"
                    " telefone, whatsapp, email, principal)"
                    " VALUES (%s,%s,'Próprio',%s,%s,%s,%s)",
                    (cid, nome, numero,
                     numero if tipo.lower() == "whatsapp" else None,
                     email or None, 1 if i == fone_princ else 0))
            for i, vals in enumerate(ends):
                cur.execute(
                    "INSERT INTO tb_endereco (idCliente, logradouro, numero,"
                    " complemento, bairro, cidade, estado, cep, principal, criadoPor)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (cid, vals[0], vals[1] or None, vals[2] or None, vals[3] or None,
                     vals[4], vals[5].upper(), vals[6] or None,
                     1 if i == end_princ else 0, session.get("idUsuario")))
            telegram_text, telegram_markup = _telegram_cliente_boas_vindas(nome, cpf)
    finally:
        con.close()
    _notify_telegram(telegram_text, reply_markup=telegram_markup)
    flash(f"Cliente {nome} cadastrado com sucesso!", "success")
    return redirect(url_for("cliente_ver", cid=cid))


@app.get("/clientes/<int:cid>")
@login_required
def cliente_ver(cid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM tb_cliente WHERE idCliente=%s LIMIT 1", (cid,))
            c = cur.fetchone()
            if not c:
                flash("Cliente não encontrado.", "error")
                return redirect(url_for("clientes"))
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, o.dataAbertura, o.valorTotal,"
                " v.placa, s.descricao AS status, s.cor,"
                " (SELECT sv.descricao FROM tb_os_servico x"
                "   JOIN tb_servico sv ON sv.idServico=x.idServico"
                "   WHERE x.idOrdemServico=o.idOrdemServico LIMIT 1) AS servico"
                " FROM tb_ordem_servico o"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " WHERE o.idCliente=%s"
                " ORDER BY o.idOrdemServico DESC LIMIT 10", (cid,))
            oss = cur.fetchall()
            cur.execute(
                "SELECT * FROM tb_cliente_contato WHERE idCliente=%s"
                " ORDER BY principal DESC, nome", (cid,))
            contatos = list(cur.fetchall())

            # O telefone, WhatsApp e e-mail principais ficam em tb_cliente.
            # Clientes antigos podem não ter uma linha correspondente em
            # tb_cliente_contato; nesse caso, exiba o contato principal na
            # mesma aba, sem criar um registro duplicado no banco.
            def optional_contact_value(value):
                if value is None or str(value).strip().lower() in ("", "none", "null"):
                    return None
                return value

            principal = next((item for item in contatos if item.get("principal")), None)
            if principal:
                principal["telefone"] = (optional_contact_value(principal.get("telefone"))
                                          or optional_contact_value(c.get("telefone")))
                principal["whatsapp"] = (optional_contact_value(principal.get("whatsapp"))
                                          or optional_contact_value(c.get("whatsapp")))
                principal["email"] = (optional_contact_value(principal.get("email"))
                                       or optional_contact_value(c.get("email")))
            elif any(optional_contact_value(c.get(field)) for field in ("telefone", "telefone2", "whatsapp", "email")):
                contatos.insert(0, {
                    "idContato": None,
                    "idCliente": c["idCliente"],
                    "nome": c.get("nome"),
                    "parentesco": "Próprio",
                    "telefone": optional_contact_value(c.get("telefone")),
                    "whatsapp": optional_contact_value(c.get("whatsapp")),
                    "email": optional_contact_value(c.get("email")),
                    "principal": 1,
                })
            cur.execute(
                "SELECT * FROM tb_endereco WHERE idCliente=%s"
                " ORDER BY principal DESC, idEndereco", (cid,))
            enderecos = cur.fetchall()
            cur.execute(
                "SELECT * FROM tb_veiculo WHERE idCliente=%s"
                " ORDER BY idVeiculo", (cid,))
            veiculos = cur.fetchall()
    finally:
        con.close()
    return render_template("views/clientes/ver.html", c=c, oss=oss,
                           contatos=contatos, enderecos=enderecos,
                           veiculos=veiculos, desde=data_extenso(c.get("createdAt")),
                           crumbs=[("Clientes", url_for("clientes")), (c["nome"], None)],
                           notoolbar=True,
                           page_title=c["nome"], active="clientes")


@app.get("/clientes/<int:cid>/editar")
@login_required
def cliente_editar(cid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM tb_cliente WHERE idCliente=%s LIMIT 1", (cid,))
            c = cur.fetchone()
    finally:
        con.close()
    if not c:
        flash("Cliente não encontrado.", "error")
        return redirect(url_for("clientes"))
    return render_template("views/clientes/form.html", c=c,
                           page_title=f"Editar: {c['nome']}", active="clientes", form_page=True)


@app.post("/clientes/<int:cid>/editar")
@login_required
def cliente_atualizar(cid):
    nome = (request.form.get("nome") or "").strip()
    if not nome:
        flash("Informe ao menos o nome.", "error")
        return redirect(url_for("cliente_editar", cid=cid))
    cpf = optional_form_value(request.form.get("cpfCnpj"))
    email = optional_form_value(request.form.get("email"))
    tel = optional_form_value(request.form.get("telefone"))
    tel2 = optional_form_value(request.form.get("telefone2"))
    whats = optional_form_value(request.form.get("whatsapp"))
    nasc = optional_form_value(request.form.get("dataNascimento"))
    obs = optional_form_value(request.form.get("observacao"))
    ativo = 1 if request.form.get("ativo") == "on" else 0
    con = db()
    try:
        with con.cursor() as cur:
            if cpf:
                cur.execute("SELECT idCliente FROM tb_cliente WHERE cpfCnpj=%s AND idCliente<>%s LIMIT 1",
                            (cpf, cid))
                if cur.fetchone():
                    flash("CPF/CNPJ já usado por outro cliente.", "error")
                    return redirect(url_for("cliente_editar", cid=cid))
            cur.execute(
                "UPDATE tb_cliente SET nome=%s, cpfCnpj=%s, email=%s, telefone=%s,"
                " telefone2=%s, whatsapp=%s, dataNascimento=%s, observacao=%s, ativo=%s,"
                " atualizadoPor=%s WHERE idCliente=%s",
                (nome, cpf, email, tel, tel2, whats, nasc, obs, ativo,
                 session.get("idUsuario"), cid))
    finally:
        con.close()
    flash("Cliente atualizado com sucesso!", "success")
    return redirect(url_for("cliente_ver", cid=cid))


@app.post("/clientes/<int:cid>/excluir")
@login_required
def cliente_excluir(cid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT nome FROM tb_cliente WHERE idCliente=%s LIMIT 1", (cid,))
            r = cur.fetchone()
            if not r:
                flash("Cliente não encontrado.", "error")
                return redirect(url_for("clientes"))
            try:
                cur.execute("DELETE FROM tb_cliente WHERE idCliente=%s", (cid,))
            except pymysql.err.IntegrityError:
                flash(f"Não foi possível excluir {r['nome']}: há OS, veículos ou"
                      " endereços vinculados.", "error")
                return redirect(url_for("cliente_ver", cid=cid))
        flash(f"Cliente {r['nome']} excluído!", "success")
        return redirect(url_for("clientes"))
    finally:
        con.close()


# ---------- CONTATOS do cliente ----------
@app.get("/clientes/<int:cid>/contatos/novo")
@login_required
def contato_novo(cid):
    return render_template("views/clientes/contato_form.html", cid=cid,
                           page_title="Adicionar contato", active="clientes")


@app.post("/clientes/<int:cid>/contatos/novo")
@login_required
def contato_criar(cid):
    nome = (request.form.get("nome") or "").strip()
    if not nome:
        flash("Informe o nome do contato.", "error")
        return redirect(url_for("contato_novo", cid=cid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) c FROM tb_cliente_contato WHERE idCliente=%s", (cid,))
            princ = 1 if cur.fetchone()["c"] == 0 else 0
            cur.execute(
                "INSERT INTO tb_cliente_contato (idCliente, nome, parentesco, telefone,"
                " whatsapp, email, principal) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (cid, nome, (request.form.get("parentesco") or "").strip() or None,
                 (request.form.get("telefone") or "").strip() or None,
                 (request.form.get("whatsapp") or "").strip() or None,
                 (request.form.get("email") or "").strip() or None, princ))
    finally:
        con.close()
    flash("Contato adicionado!", "success")
    return redirect(url_for("cliente_ver", cid=cid))


@app.post("/clientes/contatos/<int:tid>/excluir")
@login_required
def contato_excluir(tid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_cliente_contato WHERE idContato=%s LIMIT 1", (tid,))
            r = cur.fetchone()
            if r:
                cur.execute("DELETE FROM tb_cliente_contato WHERE idContato=%s", (tid,))
                flash("Contato excluído!", "success")
                return redirect(url_for("cliente_ver", cid=r["idCliente"]))
    finally:
        con.close()
    return redirect(url_for("clientes"))


@app.post("/clientes/contatos/<int:tid>/principal")
@login_required
def contato_principal(tid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_cliente_contato WHERE idContato=%s LIMIT 1", (tid,))
            r = cur.fetchone()
            if r:
                cur.execute("UPDATE tb_cliente_contato SET principal=0 WHERE idCliente=%s",
                            (r["idCliente"],))
                cur.execute("UPDATE tb_cliente_contato SET principal=1 WHERE idContato=%s", (tid,))
                return redirect(url_for("cliente_ver", cid=r["idCliente"]))
    finally:
        con.close()
    return redirect(url_for("clientes"))


# ---------- ENDEREÇOS do cliente ----------
@app.get("/clientes/<int:cid>/enderecos/novo")
@login_required
def endereco_novo(cid):
    return render_template("views/clientes/endereco_form.html", cid=cid,
                           page_title="Novo endereço", active="clientes")


@app.post("/clientes/<int:cid>/enderecos/novo")
@login_required
def endereco_criar(cid):
    log = (request.form.get("logradouro") or "").strip()
    cid_ = (request.form.get("cidade") or "").strip()
    est = (request.form.get("estado") or "").strip().upper()
    if not log or not cid_ or not est:
        flash("Informe logradouro, cidade e UF.", "error")
        return redirect(url_for("endereco_novo", cid=cid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) c FROM tb_endereco WHERE idCliente=%s", (cid,))
            princ = 1 if cur.fetchone()["c"] == 0 else 0
            cur.execute(
                "INSERT INTO tb_endereco (idCliente, logradouro, numero, complemento,"
                " bairro, cidade, estado, cep, principal, criadoPor)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (cid, log, (request.form.get("numero") or "").strip() or None,
                 (request.form.get("complemento") or "").strip() or None,
                 (request.form.get("bairro") or "").strip() or None, cid_,
                 est, (request.form.get("cep") or "").strip() or None, princ,
                 session.get("idUsuario")))
    finally:
        con.close()
    flash("Endereço adicionado!", "success")
    return redirect(url_for("cliente_ver", cid=cid))


@app.post("/clientes/enderecos/<int:eid>/excluir")
@login_required
def endereco_excluir(eid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_endereco WHERE idEndereco=%s LIMIT 1", (eid,))
            r = cur.fetchone()
            if r:
                cur.execute("DELETE FROM tb_endereco WHERE idEndereco=%s", (eid,))
                flash("Endereço excluído!", "success")
                return redirect(url_for("cliente_ver", cid=r["idCliente"]))
    finally:
        con.close()
    return redirect(url_for("clientes"))


@app.post("/clientes/enderecos/<int:eid>/principal")
@login_required
def endereco_principal(eid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_endereco WHERE idEndereco=%s LIMIT 1", (eid,))
            r = cur.fetchone()
            if r:
                cur.execute("UPDATE tb_endereco SET principal=0 WHERE idCliente=%s",
                            (r["idCliente"],))
                cur.execute("UPDATE tb_endereco SET principal=1 WHERE idEndereco=%s", (eid,))
                return redirect(url_for("cliente_ver", cid=r["idCliente"]))
    finally:
        con.close()
    return redirect(url_for("clientes"))


# ---------- VEÍCULOS do cliente ----------
@app.get("/clientes/<int:cid>/veiculos/novo")
@login_required
def veiculo_novo(cid):
    return_to = request.args.get("return_to") if request.args.get("return_to") == "/ordem-servico/nova" else ""
    return render_template("views/clientes/veiculo_form.html", cid=cid, return_to=return_to,
                           page_title="Adicionar veículo", active="clientes")


@app.post("/clientes/<int:cid>/veiculos/novo")
@login_required
def veiculo_criar(cid):
    placa = (request.form.get("placa") or "").strip().upper()
    return_to = request.form.get("return_to") if request.form.get("return_to") == "/ordem-servico/nova" else ""
    if not placa:
        flash("Informe a placa.", "error")
        return redirect(url_for("veiculo_novo", cid=cid, return_to=return_to) if return_to else url_for("veiculo_novo", cid=cid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idVeiculo FROM tb_veiculo WHERE placa=%s LIMIT 1", (placa,))
            if cur.fetchone():
                flash("Placa já cadastrada.", "error")
                return redirect(url_for("veiculo_novo", cid=cid, return_to=return_to) if return_to else url_for("veiculo_novo", cid=cid))
            ano = (request.form.get("anoFabricacao") or "").strip() or None
            cur.execute(
                "INSERT INTO tb_veiculo (idCliente, placa, marca, modelo, anoFabricacao,"
                " cor, renavam, combustivel, observacao, criadoPor)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (cid, placa, (request.form.get("marca") or "").strip() or None,
                 (request.form.get("modelo") or "").strip() or None, ano,
                 (request.form.get("cor") or "").strip() or None,
                 (request.form.get("renavam") or "").strip() or None,
                 (request.form.get("combustivel") or "").strip() or "Flex",
                  (request.form.get("observacao") or "").strip() or None,
                  session.get("idUsuario")))
            vid = cur.lastrowid
    finally:
        con.close()
    flash(f"Veículo {placa} adicionado!", "success")
    if return_to:
        return redirect(url_for("ordem_servico_nova", cliente_id=cid, veiculo_id=vid))
    return redirect(url_for("cliente_ver", cid=cid))


@app.post("/clientes/veiculos/<int:vid>/excluir")
@login_required
def veiculo_excluir(vid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_veiculo WHERE idVeiculo=%s LIMIT 1", (vid,))
            r = cur.fetchone()
            if not r:
                return redirect(url_for("clientes"))
            try:
                cur.execute("DELETE FROM tb_veiculo WHERE idVeiculo=%s", (vid,))
            except pymysql.err.IntegrityError:
                flash("Veículo possui OS vinculadas e não pode ser excluído.", "error")
                return redirect(url_for("cliente_ver", cid=r["idCliente"]))
            flash("Veículo excluído!", "success")
            return redirect(url_for("cliente_ver", cid=r["idCliente"]))
    finally:
        con.close()


@app.get("/clientes/contatos/<int:tid>/editar")
@login_required
def contato_editar(tid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM tb_cliente_contato WHERE idContato=%s LIMIT 1", (tid,))
            t = cur.fetchone()
    finally:
        con.close()
    if not t:
        return redirect(url_for("clientes"))
    return render_template("views/clientes/contato_form.html", t=t, cid=t["idCliente"],
                           page_title="Editar contato", active="clientes")


@app.post("/clientes/contatos/<int:tid>/editar")
@login_required
def contato_atualizar(tid):
    nome = (request.form.get("nome") or "").strip()
    if not nome:
        flash("Informe o nome do contato.", "error")
        return redirect(url_for("contato_editar", tid=tid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_cliente_contato WHERE idContato=%s LIMIT 1", (tid,))
            r = cur.fetchone()
            if not r:
                return redirect(url_for("clientes"))
            cur.execute(
                "UPDATE tb_cliente_contato SET nome=%s, parentesco=%s, telefone=%s,"
                " whatsapp=%s, email=%s WHERE idContato=%s",
                (nome, (request.form.get("parentesco") or "").strip() or None,
                 (request.form.get("telefone") or "").strip() or None,
                 (request.form.get("whatsapp") or "").strip() or None,
                 (request.form.get("email") or "").strip() or None, tid))
            cid = r["idCliente"]
    finally:
        con.close()
    flash("Contato atualizado!", "success")
    return redirect(url_for("cliente_ver", cid=cid))


@app.get("/clientes/enderecos/<int:eid>/editar")
@login_required
def endereco_editar(eid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM tb_endereco WHERE idEndereco=%s LIMIT 1", (eid,))
            e = cur.fetchone()
    finally:
        con.close()
    if not e:
        return redirect(url_for("clientes"))
    return render_template("views/clientes/endereco_form.html", e=e, cid=e["idCliente"],
                           page_title="Editar endereço", active="clientes")


@app.post("/clientes/enderecos/<int:eid>/editar")
@login_required
def endereco_atualizar(eid):
    log = (request.form.get("logradouro") or "").strip()
    cidade = (request.form.get("cidade") or "").strip()
    est = (request.form.get("estado") or "").strip().upper()
    if not log or not cidade or not est:
        flash("Informe logradouro, cidade e UF.", "error")
        return redirect(url_for("endereco_editar", eid=eid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_endereco WHERE idEndereco=%s LIMIT 1", (eid,))
            r = cur.fetchone()
            if not r:
                return redirect(url_for("clientes"))
            cur.execute(
                "UPDATE tb_endereco SET logradouro=%s, numero=%s, complemento=%s,"
                " bairro=%s, cidade=%s, estado=%s, cep=%s WHERE idEndereco=%s",
                (log, (request.form.get("numero") or "").strip() or None,
                 (request.form.get("complemento") or "").strip() or None,
                 (request.form.get("bairro") or "").strip() or None, cidade, est,
                 (request.form.get("cep") or "").strip() or None, eid))
            cid = r["idCliente"]
    finally:
        con.close()
    flash("Endereço atualizado!", "success")
    return redirect(url_for("cliente_ver", cid=cid))


@app.get("/clientes/veiculos/<int:vid>/editar")
@login_required
def veiculo_editar(vid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM tb_veiculo WHERE idVeiculo=%s LIMIT 1", (vid,))
            v = cur.fetchone()
    finally:
        con.close()
    if not v:
        return redirect(url_for("clientes"))
    return render_template("views/clientes/veiculo_form.html", v=v, cid=v["idCliente"],
                           page_title="Editar veículo", active="clientes")


@app.post("/clientes/veiculos/<int:vid>/editar")
@login_required
def veiculo_atualizar(vid):
    placa = (request.form.get("placa") or "").strip().upper()
    if not placa:
        flash("Informe a placa.", "error")
        return redirect(url_for("veiculo_editar", vid=vid))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idCliente FROM tb_veiculo WHERE idVeiculo=%s LIMIT 1", (vid,))
            r = cur.fetchone()
            if not r:
                return redirect(url_for("clientes"))
            cur.execute("SELECT idVeiculo FROM tb_veiculo WHERE placa=%s AND idVeiculo<>%s LIMIT 1",
                        (placa, vid))
            if cur.fetchone():
                flash("Placa já usada por outro veículo.", "error")
                return redirect(url_for("veiculo_editar", vid=vid))
            ano = (request.form.get("anoFabricacao") or "").strip() or None
            cur.execute(
                "UPDATE tb_veiculo SET placa=%s, marca=%s, modelo=%s, anoFabricacao=%s,"
                " cor=%s, renavam=%s, combustivel=%s, observacao=%s WHERE idVeiculo=%s",
                (placa, (request.form.get("marca") or "").strip() or None,
                 (request.form.get("modelo") or "").strip() or None, ano,
                 (request.form.get("cor") or "").strip() or None,
                 (request.form.get("renavam") or "").strip() or None,
                 (request.form.get("combustivel") or "").strip() or "Flex",
                 (request.form.get("observacao") or "").strip() or None, vid))
            cid = r["idCliente"]
    finally:
        con.close()
    flash("Veículo atualizado!", "success")
    return redirect(url_for("cliente_ver", cid=cid))


# ---------- RELATÓRIOS ----------
def _filtros_os_args():
    """Lê e normaliza os filtros da querystring (usado pela página e pela API)."""
    nome = (request.args.get("nome") or "").strip()
    prot = (request.args.get("protocolo") or "").strip()
    cpf = (request.args.get("cpf") or "").strip()
    di = (request.args.get("data_ini") or "").strip()
    df = (request.args.get("data_fim") or "").strip()
    modo = request.args.get("modo") or "individual"
    if modo not in ("individual", "agrupado"):
        modo = "individual"
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page") or 100)
    except (TypeError, ValueError):
        per_page = 100
    per_page = min(max(per_page, 10), 500)
    return nome, prot, cpf, di, df, modo, page, per_page


def _buscar_os(nome="", prot="", cpf="", di="", df="", limit=500, offset=0):
    """Executa a busca de OS com os mesmos filtros da tela. Retorna (oss, total)."""
    where, params = [], []
    if nome:
        where.append("c.nome LIKE %s"); params.append(f"%{nome}%")
    if prot:
        where.append("o.numeroOS LIKE %s"); params.append(f"%{prot}%")
    if cpf:
        digits = "".join(ch for ch in cpf if ch.isalnum())
        where.append("REPLACE(REPLACE(REPLACE(REPLACE(c.cpfCnpj,'.',''),'-',''),'/',''),' ','') LIKE %s")
        params.append(f"%{digits}%")
    if di:
        where.append("o.dataAbertura >= %s"); params.append(di + " 00:00:00")
    if df:
        where.append("o.dataAbertura <= %s"); params.append(df + " 23:59:59")
    base_from = (" FROM tb_ordem_servico o JOIN tb_cliente c ON c.idCliente=o.idCliente"
                 " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                 " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus")
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS c" + base_from + clause, params)
            total = (cur.fetchone() or {}).get("c", 0) or 0
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, o.dataAbertura, o.valorTotal,"
                " o.idCliente, c.nome AS cliente, c.cpfCnpj,"
                " v.placa, v.marca, v.modelo, s.descricao AS status"
                + base_from + clause +
                " ORDER BY o.dataAbertura DESC LIMIT %s OFFSET %s",
                tuple(params) + (int(limit), int(offset)),
            )
            oss = cur.fetchall()
    finally:
        con.close()
    return oss, total


def _os_to_json(o):
    da = o.get("dataAbertura")
    try:
        da_br = da.strftime("%d/%m/%Y %H:%M") if hasattr(da, "strftime") else str(da or "-")
        da_iso = da.strftime("%Y-%m-%dT%H:%M:%S") if hasattr(da, "strftime") else (da or "")
    except Exception:
        da_br, da_iso = str(da or "-"), ""
    try:
        total = float(o.get("valorTotal") or 0)
    except (TypeError, ValueError):
        total = 0.0
    return {
        "id": o.get("idOrdemServico"),
        "protocolo": o.get("numeroOS"),
        "cliente": o.get("cliente"),
        "cpf": o.get("cpfCnpj"),
        "placa": o.get("placa"),
        "marca": o.get("marca"),
        "modelo": o.get("modelo"),
        "moto": f"{(o.get('placa') or '—')} {(o.get('modelo') or '')}".strip(),
        "status": o.get("status"),
        "abertura": da_br,
        "abertura_iso": da_iso,
        "total": total,
        "total_br": _brl(total),
        "pdf": url_for("os_pdf", oid=o.get("idOrdemServico")),
    }


@app.get("/relatorios")
@login_required
def relatorios():
    # Página agora é um shell leve: os dados chegam via AJAX (/api/relatorios).
    # Mantém os valores iniciais da querystring para deep-link e SEO.
    nome, prot, cpf, di, df, modo, _page, _pp = _filtros_os_args()
    return render_template("views/relatorios/relatorios.html", oss=[], grupos=None,
                           modo=modo,
                           f={"nome": nome, "protocolo": prot, "cpf": cpf,
                              "data_ini": di, "data_fim": df},
                           page_title="Relatórios", active="relatorios")


@app.get("/api/relatorios")
@login_required
def api_relatorios():
    """Endpoint JSON para os filtros AJAX. Rápido: SELECT enxuto + COUNT + LIMIT."""
    t0 = datetime.now()
    nome, prot, cpf, di, df, modo, page, per_page = _filtros_os_args()
    offset = (page - 1) * per_page
    oss, total = _buscar_os(nome, prot, cpf, di, df, limit=per_page, offset=offset)
    items = [_os_to_json(o) for o in oss]
    total_valor = 0.0
    # Soma do valor da página (barato). O total geral do filtro vai em resumo.
    for i in items:
        total_valor += i["total"]
    payload = {
        "ok": True,
        "modo": modo,
        "filtros": {"nome": nome, "protocolo": prot, "cpf": cpf,
                    "data_ini": di, "data_fim": df},
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": max((total + per_page - 1) // per_page, 1),
        "ms": int((datetime.now() - t0).total_seconds() * 1000),
    }
    if modo == "agrupado":
        gmap = {}
        for o, j in zip(oss, items):
            g = gmap.setdefault(o["idCliente"], {
                "cliente": o["cliente"], "cpf": o["cpfCnpj"],
                "qtd": 0, "total": 0.0, "total_br": "", "oss": []})
            g["oss"].append(j)
            g["qtd"] += 1
            g["total"] += j["total"]
        grupos = list(gmap.values())
        for g in grupos:
            g["total_br"] = _brl(g["total"])
        # ordena grupos por total desc (mais relevante primeiro)
        grupos.sort(key=lambda g: g["total"], reverse=True)
        payload["grupos"] = grupos
        payload["count_grupos"] = len(grupos)
    else:
        payload["oss"] = items
        payload["count"] = len(items)
    payload["total_pagina_br"] = _brl(total_valor)
    resp = make_response(jsonify(payload))
    resp.headers["Cache-Control"] = "no-store"
    return resp


def _brl(v):
    try:
        v = float(v or 0)
    except (TypeError, ValueError):
        v = 0.0
    return "R$ {:,.2f}".format(v).replace(",", "X").replace(".", ",").replace("X", ".")


def _dt(v):
    if not v:
        return "-"
    if isinstance(v, str):
        return v[:16].replace("T", " ")
    return v.strftime("%d/%m/%Y %H:%M")


def _endereco_txt(endereco):
    """Formata um endereço de cliente ou empresa para o relatório."""
    if not endereco:
        return "-"
    logradouro = (endereco.get("logradouro") or "").strip()
    numero = (endereco.get("numero") or "").strip()
    complemento = (endereco.get("complemento") or "").strip()
    bairro = (endereco.get("bairro") or "").strip()
    cidade = (endereco.get("cidade") or "").strip()
    estado = (endereco.get("estado") or "").strip()
    cep = (endereco.get("cep") or "").strip()
    primeira = ", ".join(part for part in (logradouro, numero) if part)
    if complemento:
        primeira = " - ".join(part for part in (primeira, complemento) if part)
    segunda = ", ".join(part for part in (bairro, cidade) if part)
    if cidade and estado:
        segunda = f"{bairro + ', ' if bairro else ''}{cidade}/{estado}"
    partes = [part for part in (primeira, segunda) if part]
    if cep:
        partes.append(f"CEP {cep}")
    return " - ".join(partes) or "-"


def _valor_txt(valor):
    """Evita exibir valores nulos serializados como texto no PDF."""
    texto = "" if valor is None else str(valor).strip()
    return "-" if texto.lower() in ("", "none", "null") else texto


def _safe(v):
    """Sanitiza texto para o FPDF (Helvetica latin-1): sem quebras e sem crash."""
    import unicodedata
    s = "" if v is None else str(v)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.encode("latin-1", "replace").decode("latin-1")
    return s.replace("\r", " ").replace("\n", " ")


def _safe_ml(v):
    import unicodedata
    s = "" if v is None else str(v)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.encode("latin-1", "replace").decode("latin-1")
    return s


def _status_cor(status):
    s = (status or "").lower()
    if "concl" in s or "pront" in s or "entreg" in s:
        return (22, 163, 74)      # verde
    if "andam" in s or "exec" in s or "abert" in s:
        return (37, 99, 235)      # azul
    if "aguard" in s or "pend" in s or "orcament" in s:
        return (217, 119, 6)      # âmbar
    if "cancel" in s:
        return (220, 38, 38)      # vermelho
    return (225, 29, 46)          # vermelho Conect Oficina padrão


@app.get("/relatorios/os/<int:oid>/pdf")
@login_required
def os_pdf(oid):
    from fpdf import FPDF
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM tb_empresa WHERE ativo=1 ORDER BY idEmpresa LIMIT 1")
            emp = cur.fetchone() or {}
            cur.execute(
                "SELECT o.*, c.nome AS cliente, c.cpfCnpj, c.email AS cli_email,"
                " c.telefone AS cli_tel, c.whatsapp AS cli_whats,"
                " v.placa, v.marca, v.modelo, v.anoFabricacao, v.cor, v.renavam,"
                " s.descricao AS status, r.nome AS responsavel"
                " FROM tb_ordem_servico o"
                " JOIN tb_cliente c ON c.idCliente=o.idCliente"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " LEFT JOIN tb_responsavel_tecnico r ON r.idResponsavelTecnico=o.idResponsavelTecnico"
                " WHERE o.idOrdemServico=%s LIMIT 1", (oid,))
            o = cur.fetchone()
            if not o:
                flash("Ordem de serviço não encontrada.", "error")
                return redirect(url_for("relatorios"))
            cur.execute(
                "SELECT e.* FROM tb_endereco e WHERE e.idCliente=%s"
                " ORDER BY e.principal DESC LIMIT 1", (o["idCliente"],))
            end = cur.fetchone() or {}
            cur.execute(
                "SELECT os.quantidade, os.valorUnitario, os.valorTotal,"
                " os.dataExecucao, os.observacao, s.descricao AS servico"
                " FROM tb_os_servico os JOIN tb_servico s ON s.idServico=os.idServico"
                " WHERE os.idOrdemServico=%s", (oid,))
            servs = cur.fetchall()
            cur.execute(
                "SELECT op.quantidade, op.valorUnitario, op.valorTotal,"
                " op.condicaoPeca, op.garantiaDias, p.descricao AS peca, p.codigo"
                " FROM tb_os_peca op JOIN tb_peca p ON p.idPeca=op.idPeca"
                " WHERE op.idOrdemServico=%s", (oid,))
            pecas = cur.fetchall()
    finally:
        con.close()

    from fpdf import FPDF

    class OSPDF(FPDF):
        def __init__(self, emp_nome="", numero_os=""):
            super().__init__(format="A4")
            self.emp_nome = emp_nome
            self.numero_os = numero_os
            self.RED = (225, 29, 46)
            self.DARK = (20, 22, 26)

        def header(self):
            if self.page_no() == 1:
                return
            self.set_fill_color(*self.RED)
            self.rect(0, 0, 210, 10, "F")
            self.set_xy(10, 2)
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(255, 255, 255)
            self.cell(0, 6, _safe(f"{self.emp_nome}  |  OS {self.numero_os}"),
                      new_x="LMARGIN", new_y="NEXT")

        def footer(self):
            self.set_y(-15)
            self.set_font("Helvetica", "I", 7.5)
            self.set_text_color(120, 120, 120)
            self.cell(0, 10, _safe(
                f"Conect Oficina - Sistema de Gestao  |  Gerado em {_dt(datetime.now())} por "
                f"{session.get('nome') or session.get('login') or '-'}  |  Pagina "
                f"{self.page_no()}/{{nb}}"), align="C")

    emp_nome = emp.get("nomeFantasia") or emp.get("razaoSocial") or "Conect Oficina"
    pdf = OSPDF(emp_nome=_safe(emp_nome), numero_os=_safe(o.get("numeroOS") or oid))
    pdf.alias_nb_pages("{nb}")
    pdf.set_auto_page_break(True, 22)
    pdf.add_page()
    W = pdf.w - 20
    RED = (225, 29, 46)
    DARK = (20, 22, 26)

    pdf.set_fill_color(*RED)
    pdf.rect(0, 0, 210, 12, "F")
    pdf.set_xy(10, 2.5)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, _safe("Conect Oficina  -  GESTAO DE ORDENS DE SERVICO"),
             new_x="LMARGIN", new_y="NEXT")

    y0 = 15
    try:
        pdf.image(_os.path.join(_base, "static", "img", "logo-motoos.png"), 10, y0, w=34)
    except Exception:
        pass
    pdf.set_xy(48, y0)
    pdf.set_text_color(*DARK)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(W - 38, 7, _safe(emp_nome))
    pdf.set_xy(48, y0 + 8)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(90, 90, 90)
    pdf.multi_cell(W - 38, 4, _safe(
        f"CNPJ: {emp.get('cnpj') or '-'}  |  Tel: {emp.get('telefone') or '-'}  |  {emp.get('email') or ''}\n"
        f"{emp.get('logradouro') or ''}, {emp.get('numero') or ''} - {emp.get('bairro') or ''}, "
        f"{emp.get('cidade') or ''}/{emp.get('estado') or ''} - CEP {emp.get('cep') or ''}"))
    y_line = pdf.get_y() + 2
    pdf.set_draw_color(*RED)
    pdf.set_line_width(0.9)
    pdf.line(10, y_line, 200, y_line)
    pdf.set_y(y_line + 4)

    pdf.set_text_color(*DARK)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(W, 8, _safe(f"ORDEM DE SERVICO  -  {o.get('numeroOS')}"), align="C",
             new_x="LMARGIN", new_y="NEXT")
    st = o.get("status") or "-"
    cor = _status_cor(st)
    pdf.ln(1)
    bx = 10 + (W - 70) / 2
    pdf.set_x(bx)
    pdf.set_fill_color(*cor)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(70, 7, _safe(f"  {st}"), fill=True, new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(1)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(W, 5, _safe(
        f"Abertura: {_dt(o.get('dataAbertura'))}   |   Previsao: {_dt(o.get('dataPrevisaoConclusao'))}   |   "
        f"Responsavel: {o.get('responsavel') or '-'}"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)

    def secao(txt):
        pdf.set_fill_color(*DARK)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(W, 7.5, _safe("  " + txt), fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)

    def card2(col1, col2):
        x, y = pdf.get_x(), pdf.get_y()
        col_w = W / 2
        h = 42
        if y + h > 268:
            pdf.add_page()
            y = pdf.get_y()
        pdf.set_fill_color(245, 247, 250)
        pdf.set_draw_color(226, 232, 240)
        pdf.rect(10, y, col_w - 1, h, "DF")
        pdf.rect(10 + col_w + 1, y, col_w - 1, h, "DF")
        pdf.set_xy(12, y + 2)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*RED)
        pdf.cell(col_w - 5, 5, _safe(col1[0][0] if col1 else ""), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        for k, v in (col1[1:] if col1 else []):
            pdf.set_x(12)
            pdf.set_font("Helvetica", "B", 8.5)
            pdf.cell(26, 5, _safe(k))
            pdf.set_font("Helvetica", "", 8.5)
            pdf.cell(col_w - 31, 5, _safe(v or "-"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_xy(12 + col_w + 1, y + 2)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*RED)
        pdf.cell(col_w - 5, 5, _safe(col2[0][0] if col2 else ""), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        for k, v in (col2[1:] if col2 else []):
            pdf.set_x(12 + col_w + 1)
            pdf.set_font("Helvetica", "B", 8.5)
            pdf.cell(26, 5, _safe(k))
            pdf.set_font("Helvetica", "", 8.5)
            pdf.cell(col_w - 31, 5, _safe(v or "-"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_y(y + h + 3)

    def tabela(head_cols, widths, rows, empty_msg):
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(*DARK)
        pdf.set_text_color(255, 255, 255)
        for (t, w) in zip(head_cols, widths):
            pdf.cell(w, 7, _safe("  " + t), border=0, fill=True,
                     align="L" if t == head_cols[0] else "C")
        pdf.ln()
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 8.8)
        if not rows:
            pdf.set_fill_color(245, 247, 250)
            pdf.cell(W, 7, _safe("  " + empty_msg), border=1, fill=True,
                     new_x="LMARGIN", new_y="NEXT")
            return
        zebra = [(255, 255, 255), (245, 247, 250)]
        for i, r in enumerate(rows):
            if pdf.get_y() > 265:
                pdf.add_page()
            pdf.set_fill_color(*zebra[i % 2])
            for (val, w, al) in r:
                pdf.cell(w, 6.2, _safe(val), border="LR", fill=True, align=al)
            pdf.ln()
        pdf.set_draw_color(226, 232, 240)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())

    end_txt = "-"
    if end:
        end_txt = (f"{end.get('logradouro') or ''}, {end.get('numero') or ''} "
                   f"{end.get('complemento') or ''} - {end.get('bairro') or ''}, "
                   f"{end.get('cidade') or ''}/{end.get('estado') or ''} CEP {end.get('cep') or ''}").strip()
    secao("CLIENTE  /  MOTOCICLETA")
    card2(
        [("CLIENTE",), ("Nome:", o.get("cliente")), ("CPF/CNPJ:", o.get("cpfCnpj")),
         ("Fone:", o.get("cli_tel")), ("Whats:", o.get("cli_whats")), ("E-mail:", o.get("cli_email"))],
        [("MOTOCICLETA",), ("Placa:", o.get("placa")),
         ("Marca/Mod.:", f"{o.get('marca') or ''} {o.get('modelo') or ''}".strip()),
         ("Ano/Cor:", f"{o.get('anoFabricacao') or '-'} / {o.get('cor') or '-'}"),
         ("Renavam:", o.get("renavam")), ("KM:", o.get("kmAtual"))],
    )
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(90, 90, 90)
    pdf.multi_cell(W, 4.5, _safe("Endereco: " + end_txt))
    pdf.set_text_color(0, 0, 0)
    pdf.ln(1)

    secao("DATAS  /  RESPONSAVEL")
    pdf.set_fill_color(245, 247, 250)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(10, pdf.get_y(), W, 13, "DF")
    pdf.set_font("Helvetica", "", 8.8)
    pdf.cell(W / 4, 6.5, _safe(f"  Abertura: {_dt(o.get('dataAbertura'))}"))
    pdf.cell(W / 4, 6.5, _safe(f"  Previsao: {_dt(o.get('dataPrevisaoConclusao'))}"))
    pdf.cell(W / 4, 6.5, _safe(f"  Conclusao: {_dt(o.get('dataConclusao'))}"))
    pdf.cell(W / 4, 6.5, _safe(f"  Entrega: {_dt(o.get('dataEntrega'))}"),
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 8.8)
    pdf.cell(30, 6.5, "  Responsavel:")
    pdf.set_font("Helvetica", "", 8.8)
    pdf.cell(W - 30, 6.5, _safe(o.get("responsavel") or "-"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    secao("SERVICOS EXECUTADOS")
    tabela(["Servico", "Qtd", "Vlr. Unit.", "Vlr. Total"], [100, 22, 34, 34],
           [[("  " + str(s.get("servico") or "")[:52], 100, "L"),
             (str(s.get("quantidade") or 1), 22, "C"),
             (_brl(s.get("valorUnitario")), 34, "R"),
             (_brl(s.get("valorTotal")), 34, "R")] for s in servs],
           "Nenhum servico lancado.")
    pdf.ln(3)
    secao("PECAS UTILIZADAS")
    _rows_p = []
    for p in pecas:
        nome = str(p.get("peca") or "")
        if p.get("codigo"):
            nome = f"[{p.get('codigo')}] {nome}"
        if p.get("condicaoPeca"):
            nome += f" ({p.get('condicaoPeca')})"
        _rows_p.append([("  " + nome[:52], 100, "L"),
                        (str(p.get("quantidade") or 1), 22, "C"),
                        (_brl(p.get("valorUnitario")), 34, "R"),
                        (_brl(p.get("valorTotal")), 34, "R")])
    tabela(["Peca", "Qtd", "Vlr. Unit.", "Vlr. Total"], [100, 22, 34, 34], _rows_p,
           "Nenhuma peca lancada.")
    pdf.ln(3)

    secao("RESUMO FINANCEIRO")
    pdf.set_fill_color(245, 247, 250)
    pdf.set_draw_color(226, 232, 240)
    x_box = 10 + W - 90
    y_box = pdf.get_y()
    pdf.rect(x_box, y_box, 90, 28, "DF")
    pdf.set_xy(x_box + 4, y_box + 2)
    pdf.set_font("Helvetica", "", 9)
    for k, v in [("Pecas:", _brl(o.get("valorPecas"))),
                 ("Mao de obra:", _brl(o.get("valorMaoDeObra"))),
                 ("Desconto:", _brl(o.get("valorDesconto"))),
                 ("Acrescimo:", _brl(o.get("valorAcrescimo")))]:
        pdf.set_x(x_box + 4)
        pdf.cell(40, 5.5, _safe(k))
        pdf.cell(42, 5.5, _safe(v), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(*RED)
    pdf.rect(x_box, y_box + 28, 90, 9, "F")
    pdf.set_xy(x_box + 4, y_box + 28.5)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(38, 8, "TOTAL:")
    pdf.cell(44, 8, _safe(_brl(o.get("valorTotal"))), align="R")
    pdf.set_text_color(0, 0, 0)
    pdf.set_y(y_box + 41)

    if o.get("observacao"):
        pdf.ln(1)
        secao("OBSERVACOES")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_fill_color(255, 251, 235)
        pdf.multi_cell(W, 6, _safe_ml("  " + str(o.get("observacao"))), fill=True)
    if o.get("laudoTecnico"):
        pdf.ln(2)
        secao("LAUDO TECNICO")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_fill_color(239, 246, 255)
        pdf.multi_cell(W, 6, _safe_ml("  " + str(o.get("laudoTecnico"))), fill=True)
    pdf.ln(10)
    pdf.set_draw_color(150, 150, 150)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(W / 2, 6, _safe("_________________________________"), align="C")
    pdf.cell(W / 2, 6, _safe("_________________________________"), align="C",
             new_x="LMARGIN", new_y="NEXT")
    pdf.cell(W / 2, 6, _safe("Oficina / Responsavel"), align="C")
    pdf.cell(W / 2, 6, _safe("Cliente"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    data = bytes(pdf.output())
    resp = make_response(data)
    resp.headers["Content-Type"] = "application/pdf"
    resp.headers["Content-Disposition"] = (
        f"inline; filename=os-{o.get('numeroOS') or oid}.pdf")
    return resp


@app.get("/relatorios/resumo/pdf")
@login_required
def relatorios_resumo_pdf():
    """PDF consolidado dos filtros atuais (rapido: 1 query, ate 500 OS)."""
    from fpdf import FPDF
    nome, prot, cpf, di, df, modo, _p, _pp = _filtros_os_args()
    oss, total = _buscar_os(nome, prot, cpf, di, df, limit=500, offset=0)
    soma = sum(float(x.get("valorTotal") or 0) for x in oss)

    pdf = FPDF(format="A4", orientation="L")
    pdf.alias_nb_pages("{nb}")
    pdf.set_auto_page_break(True, 18)
    pdf.add_page()
    W = pdf.w - 20
    RED = (225, 29, 46)

    pdf.set_fill_color(*RED)
    pdf.rect(0, 0, 297, 12, "F")
    pdf.set_xy(10, 2.5)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, _safe("Conect Oficina  -  RELATORIO DE ORDENS DE SERVICO"),
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(90, 90, 90)
    filtros_txt = (f"Filtros: nome='{nome or '-'}'  protocolo='{prot or '-'}'  cpf='{cpf or '-'}'  "
                   f"periodo={di or '-'} a {df or '-'}  modo={modo}")
    pdf.multi_cell(W, 5, _safe(
        f"{filtros_txt}   |   {total} OS  |  Soma {_brl(soma)}   |   "
        f"Gerado em {_dt(datetime.now())} por "
        f"{session.get('nome') or session.get('login') or '-'}"))
    pdf.set_text_color(0, 0, 0)
    pdf.set_draw_color(*RED)
    pdf.set_line_width(0.7)
    pdf.line(10, pdf.get_y() + 1, 287, pdf.get_y() + 1)
    pdf.ln(4)

    cols = ["Protocolo", "Cliente", "CPF/CNPJ", "Moto", "Status", "Abertura", "Total"]
    widths = [32, 70, 38, 45, 38, 30, 27]
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(20, 22, 26)
    pdf.set_text_color(255, 255, 255)
    for t, w in zip(cols, widths):
        pdf.cell(w, 7, _safe(t), fill=True, align="C")
    pdf.ln()
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(0, 0, 0)
    zebra = [(255, 255, 255), (245, 247, 250)]
    if not oss:
        pdf.set_fill_color(*zebra[1])
        pdf.cell(W, 8, _safe("Nenhum resultado para os filtros."), fill=True,
                 new_x="LMARGIN", new_y="NEXT", align="C")
    for i, x in enumerate(oss):
        if pdf.get_y() > 175:
            pdf.add_page()
        pdf.set_fill_color(*zebra[i % 2])
        da = x.get("dataAbertura")
        da_s = da.strftime("%d/%m/%Y") if hasattr(da, "strftime") else str(da or "-")[:10]
        vals = [x.get("numeroOS") or "-", (x.get("cliente") or "-")[:38],
                x.get("cpfCnpj") or "-",
                f"{x.get('placa') or '-'} {x.get('modelo') or ''}".strip()[:24],
                (x.get("status") or "-")[:20], da_s, _brl(x.get("valorTotal"))]
        for v, w in zip(vals, widths):
            al = "R" if w == 27 else ("C" if w in (32, 30) else "L")
            pdf.cell(w, 6, _safe(v), fill=True, align=al, border="LR")
        pdf.ln()
    pdf.set_draw_color(20, 22, 26)
    pdf.line(10, pdf.get_y(), 287, pdf.get_y())
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(W - 40, 8, _safe(f"TOTAL GERAL ({total} OS):"), align="R")
    pdf.set_fill_color(*RED)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(40, 8, _safe(_brl(soma)), fill=True, align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_y(-15)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 10, _safe(f"Conect Oficina  |  Pagina {pdf.page_no()}/{{nb}}"), align="C")

    data = bytes(pdf.output())
    resp = make_response(data)
    resp.headers["Content-Type"] = "application/pdf"
    resp.headers["Content-Disposition"] = "inline; filename=relatorio-os.pdf"
    return resp

# ---------- CONFIGURAÇÕES ----------
CFG_KEYS = ("telegram_bot_token", "telegram_chat_id", "telegram_ativo", "gmail_email",
            "gmail_app_key", "gmail_ativo")


def get_configs():
    cfg = {k: "" for k in CFG_KEYS}
    try:
        con = db()
        try:
            with con.cursor() as cur:
                cur.execute("SELECT chave, valor FROM tb_configuracao")
                for r in cur.fetchall():
                    if r["chave"] in cfg:
                        cfg[r["chave"]] = r.get("valor") or ""
        finally:
            con.close()
    except Exception:
        pass
    # Segredos podem ser fornecidos pelo ambiente; nunca dependemos do .md
    # versionado para carregar credenciais.
    cfg["telegram_bot_token"] = cfg["telegram_bot_token"] or _os.getenv("TELEGRAM_BOT_TOKEN", "")
    cfg["telegram_chat_id"] = cfg["telegram_chat_id"] or _os.getenv("TELEGRAM_CHAT_ID", "")
    return cfg


def set_config(chave, valor, uid):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "INSERT INTO tb_configuracao (chave, valor, atualizadoEm, atualizadoPor)"
                " VALUES (%s,%s,NOW(),%s) ON DUPLICATE KEY UPDATE valor=VALUES(valor),"
                " atualizadoEm=NOW(), atualizadoPor=VALUES(atualizadoPor)",
                (chave, valor, uid))
    finally:
        con.close()


def _mask(v, show=4):
    v = v or ""
    if len(v) <= show:
        return "•" * len(v)
    return "•" * 8 + v[-show:]


def _telegram_api(token, method, payload=None):
    """Chama a API do Telegram sem registrar token ou mensagem em logs."""
    import json
    import urllib.request
    import urllib.error
    if not token:
        return False, "Token do Telegram não configurado.", None
    try:
        url = f"https://api.telegram.org/bot{token}/{method}"
        # O corpo JSON declara explicitamente UTF-8. Isso evita que acentos
        # enviados por formulário sejam convertidos em "?" pelo Telegram.
        body = (json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")
                if payload else None)
        req = urllib.request.Request(url, data=body, method="POST" if body else "GET")
        if body:
            req.add_header("Content-Type", "application/json; charset=utf-8")
        with urllib.request.urlopen(req, timeout=10) as r:
            response = json.loads(r.read().decode("utf-8"))
        if response.get("ok"):
            return True, "OK", response.get("result")
        return False, response.get("description") or "O Telegram recusou a solicitação.", response.get("result")
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
            return False, body.get("description") or "O Telegram recusou a solicitação.", None
        except Exception:
            return False, "O Telegram recusou a solicitação.", None
    except Exception:
        return False, "Não foi possível conectar ao Telegram.", None


def _test_telegram(token, chat_id=None):
    ok, info, user = _telegram_api(token, "getMe")
    if not ok:
        return False, info
    message = "@{} ({})".format(user.get("username"), user.get("first_name"))
    if chat_id:
        sent, send_info, _ = _telegram_api(
            token, "sendMessage", {"chat_id": chat_id,
                                    "text": "Olá! 👋\n\nEsta é uma mensagem de teste do Conect Oficina.\nEstá tudo certo com a comunicação pelo Telegram."})
        if not sent:
            return False, "O bot foi encontrado, mas não foi possível enviar a mensagem para este chat: " + send_info
        message += " — mensagem de teste enviada com sucesso"
    return True, message


def _send_telegram(text, chat_id=None):
    """Envia uma mensagem para o chat configurado; falhas não interrompem a operação."""
    return _send_telegram_with_markup(text, chat_id=chat_id)


def _send_telegram_with_markup(text, chat_id=None, reply_markup=None):
    """Envia texto e, opcionalmente, teclado inline para o Telegram."""
    import json
    cfg = get_configs()
    if cfg.get("telegram_ativo") != "1":
        return False, "As notificações pelo Telegram estão desativadas."
    target = str(chat_id or cfg.get("telegram_chat_id") or "").strip()
    if not target:
        return False, "Ainda não há um chat do Telegram configurado para receber as notificações."
    payload = {
        "chat_id": target,
        "text": text,
        "disable_web_page_preview": "true",
    }
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    return _telegram_api(cfg.get("telegram_bot_token"), "sendMessage", payload)[:2]


def _notify_telegram(text, chat_id=None, reply_markup=None):
    """Dispara uma notificação sem deixar uma falha externa quebrar a operação."""
    if not text:
        return False, "Mensagem vazia."
    try:
        return _send_telegram_with_markup(text, chat_id=chat_id, reply_markup=reply_markup)
    except Exception:
        return False, "Falha ao preparar o envio do Telegram."


def _telegram_os_text(ordem, status, observacao=None, evento="Atualização de status"):
    """Monta uma mensagem clara e humanizada para a atualização de uma OS."""
    numero = ordem.get("numeroOS") or "-"
    cliente = (ordem.get("cliente") or "cliente").strip()
    primeiro_nome = cliente.split()[0] if cliente else "cliente"
    moto = " ".join(filter(None, [ordem.get("modelo"), ordem.get("placa")])) or "-"
    lines = [
        "Conect Oficina",
        f"Olá, {primeiro_nome}! 👋",
        "Temos uma atualização sobre o atendimento da sua motocicleta.",
        "",
        f"Ordem de serviço: {numero}",
        f"Motocicleta: {moto}",
        f"Situação: {portal_status_f(status or '-')}",
    ]
    if observacao:
        lines.extend(["", f"Observação da oficina: {observacao}"])
    lines.extend(["", "Se precisar de ajuda, fale com a nossa equipe."])
    return "\n".join(lines)


def _telegram_budget_text(orcamento, status, os=None, evento="Atualização de orçamento"):
    """Monta uma mensagem clara e humanizada para mudanças no orçamento."""
    cliente = (orcamento.get("cliente") or "cliente").strip()
    primeiro_nome = cliente.split()[0] if cliente else "cliente"
    moto = " ".join(filter(None, [orcamento.get("modelo"), orcamento.get("placa")])) or "-"
    lines = [
        "Conect Oficina",
        f"Olá, {primeiro_nome}! 👋",
        "Temos uma atualização sobre o orçamento da sua motocicleta.",
        "",
        f"Orçamento: {orcamento.get('numeroOrcamento') or '-'}",
        f"Motocicleta: {moto}",
        f"Situação: {portal_status_f(status or '-')}",
    ]
    if os:
        lines.append(
            f"Ordem de serviço: {os.get('numeroOS') or '-'} — "
            f"{portal_status_f(os.get('status') or '-')}")
    lines.extend(["", "Acesse o Portal Minha Moto para consultar os detalhes."])
    return "\n".join(lines)


def _telegram_cliente_boas_vindas(nome, cpf_cnpj=None):
    """Monta a mensagem de boas-vindas e os atalhos do Portal Minha Moto."""
    primeiro_nome = (nome or "cliente").strip().split()[0]
    portal = url_for("portal_login", _external=True)
    servicos = url_for("portal_servicos", _external=True)
    historico = url_for("portal_relatorios", _external=True)
    veiculos = url_for("portal_veiculos", _external=True)
    texto = "\n".join([
        "Conect Oficina",
        f"Olá, {primeiro_nome}! Seja bem-vindo(a)! 👋",
        "",
        "Seu cadastro foi realizado com sucesso.",
        "No Portal Minha Moto, você pode:",
        "- acompanhar seus atendimentos e orçamentos;",
        "- consultar o histórico de manutenções;",
        "- visualizar suas motocicletas cadastradas.",
        "",
        "Para acessar, use o CPF/CNPJ cadastrado:",
        portal,
    ])
    if cpf_cnpj:
        texto += f"\n\nCPF/CNPJ cadastrado: {cpf_cnpj}"
    botoes = {
        "inline_keyboard": [
            [{"text": "Acessar Portal Minha Moto", "url": portal}],
            [
                {"text": "Minhas OS", "url": servicos},
                {"text": "Histórico", "url": historico},
            ],
            [{"text": "Minhas motos", "url": veiculos}],
        ]
    }
    return texto, botoes


def _send_gmail(email, appkey, dest, assunto, texto):
    import smtplib
    from email.message import EmailMessage
    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = email
    msg["To"] = dest
    msg.set_content(texto)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
        s.login(email, appkey)
        s.send_message(msg)


@app.get("/configuracoes")
@login_required
def configuracoes():
    cfg = get_configs()
    con = db()
    try:
        with con.cursor() as cur:
            try:
                cur.execute(
                    "SELECT p.perfil, COUNT(*) AS n FROM tb_usuario_perfil p"
                    " WHERE p.ativo=1 GROUP BY p.perfil ORDER BY p.perfil")
                perfis = cur.fetchall()
            except Exception:
                perfis = []
            cur.execute(
                "SELECT tu.*, COUNT(DISTINCT vc.idVeiculo) AS veiculos,"
                " COUNT(DISTINCT rm.idRegraManutencao) AS regras"
                " FROM tb_tipo_uso tu"
                " LEFT JOIN tb_veiculo_config vc ON vc.idTipoUso=tu.idTipoUso"
                " LEFT JOIN tb_regra_manutencao rm ON rm.idTipoUso=tu.idTipoUso"
                " GROUP BY tu.idTipoUso ORDER BY tu.ativo DESC, tu.descricao")
            tipos_uso = cur.fetchall()
            cur.execute(
                "SELECT rm.*, tu.descricao AS tipoUso, pm.descricao AS manutencao"
                " FROM tb_regra_manutencao rm"
                " JOIN tb_tipo_uso tu ON tu.idTipoUso=rm.idTipoUso"
                " JOIN tb_peca_manutencao pm ON pm.idPecaManutencao=rm.idPecaManutencao"
                " ORDER BY tu.descricao, pm.descricao")
            regras_manutencao = cur.fetchall()
            cur.execute(
                "SELECT idPecaManutencao, descricao, categoria, intervaloKmBase,"
                " intervaloDiasBase FROM tb_peca_manutencao"
                " WHERE ativo=1 ORDER BY categoria, descricao")
            pecas_manutencao = cur.fetchall()
            cur.execute(
                "SELECT v.idVeiculo, v.placa, v.marca, v.modelo, c.idCliente, c.nome AS cliente,"
                " vc.idTipoUso, tu.descricao AS tipoUso, COALESCE(vc.kmAtual, 0) AS kmAtual"
                " FROM tb_veiculo v JOIN tb_cliente c ON c.idCliente=v.idCliente"
                " LEFT JOIN tb_veiculo_config vc ON vc.idVeiculo=v.idVeiculo"
                " LEFT JOIN tb_tipo_uso tu ON tu.idTipoUso=vc.idTipoUso"
                " WHERE c.ativo=1 ORDER BY c.nome, v.placa")
            veiculos_manutencao = cur.fetchall()
    finally:
        con.close()
    return render_template("views/config/configuracoes.html", cfg=cfg,
                           tg_mask=_mask(cfg["telegram_bot_token"]),
                           gm_mask=_mask(cfg["gmail_app_key"]),
                           perfis=perfis,
                           tipos_uso=tipos_uso,
                           regras_manutencao=regras_manutencao,
                           pecas_manutencao=pecas_manutencao,
                           veiculos_manutencao=veiculos_manutencao,
                           tab=request.args.get("tab") or "comunicacao",
                           page_title="Configurações", active="config",
                           crumbs=[("Configurações", None)])


def _form_int(name, default=None, minimum=None):
    raw = (request.form.get(name) or "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"O campo {name} deve ser um número inteiro.")
    if minimum is not None and value < minimum:
        raise ValueError(f"O campo {name} deve ser maior ou igual a {minimum}.")
    return value


def _agenda_manutencao_atualizar(cur, id_veiculo, gerar_notificacao=False):
    cur.execute(
        "SELECT v.idCliente, c.nome AS cliente, v.placa, v.marca, v.modelo,"
        " COALESCE(vc.idTipoUso, 1) AS idTipoUso, COALESCE(vc.kmAtual, 0) AS kmAtual,"
        " COALESCE(tu.multiplicadorKm, 1) AS multiplicadorKm,"
        " COALESCE(tu.multiplicadorDias, 1) AS multiplicadorDias,"
        " vc.ultimaManutencao"
        " FROM tb_veiculo v JOIN tb_cliente c ON c.idCliente=v.idCliente"
        " LEFT JOIN tb_veiculo_config vc ON vc.idVeiculo=v.idVeiculo"
        " LEFT JOIN tb_tipo_uso tu ON tu.idTipoUso=vc.idTipoUso"
        " WHERE v.idVeiculo=%s LIMIT 1", (id_veiculo,))
    veiculo = cur.fetchone()
    if not veiculo:
        return 0
    cur.execute(
        "SELECT rm.*, pm.descricao AS manutencao, pm.intervaloKmBase,"
        " pm.intervaloDiasBase, tu.descricao AS tipoUso"
        " FROM tb_regra_manutencao rm"
        " JOIN tb_peca_manutencao pm ON pm.idPecaManutencao=rm.idPecaManutencao"
        " JOIN tb_tipo_uso tu ON tu.idTipoUso=rm.idTipoUso"
        " WHERE rm.idTipoUso=%s AND rm.ativo=1 AND pm.ativo=1"
        " ORDER BY rm.idRegraManutencao", (veiculo["idTipoUso"],))
    regras = cur.fetchall()
    hoje = datetime.now().date()
    total = 0
    for regra in regras:
        cur.execute(
            "SELECT * FROM tb_agenda_manutencao WHERE idVeiculo=%s"
            " AND idPecaManutencao=%s AND idTipoUso=%s LIMIT 1",
            (id_veiculo, regra["idPecaManutencao"], regra["idTipoUso"]))
        agenda = cur.fetchone()
        km_ultimo = (agenda or {}).get("kmUltimaManutencao")
        if km_ultimo is None:
            km_ultimo = veiculo["kmAtual"] or 0
        data_ultima = (agenda or {}).get("dataUltimaManutencao")
        if data_ultima is None:
            data_ultima = veiculo.get("ultimaManutencao")
        if hasattr(data_ultima, "date"):
            data_ultima = data_ultima.date()
        if data_ultima is None:
            data_ultima = hoje
        intervalo_km = regra.get("intervaloKmEspecifico")
        if intervalo_km is None and regra.get("intervaloKmBase") is not None:
            intervalo_km = int(round(float(regra["intervaloKmBase"]) *
                                     float(veiculo.get("multiplicadorKm") or 1)))
        intervalo_dias = regra.get("intervaloDiasEspecifico")
        if intervalo_dias is None and regra.get("intervaloDiasBase") is not None:
            intervalo_dias = int(round(float(regra["intervaloDiasBase"]) *
                                       float(veiculo.get("multiplicadorDias") or 1)))
        proxima_km = int(km_ultimo + intervalo_km) if intervalo_km else None
        proxima_data = data_ultima + timedelta(days=int(intervalo_dias)) if intervalo_dias else None
        if agenda:
            cur.execute(
                "UPDATE tb_agenda_manutencao SET proximaManutencaoKm=%s,"
                " proximaManutencaoData=%s, kmUltimaManutencao=%s,"
                " dataUltimaManutencao=%s, idTipoUso=%s, updatedAt=NOW()"
                " WHERE idAgendaManutencao=%s",
                (proxima_km, proxima_data, km_ultimo, data_ultima,
                 regra["idTipoUso"], agenda["idAgendaManutencao"]))
            agenda_id = agenda["idAgendaManutencao"]
            notificado = agenda.get("notificado")
        else:
            cur.execute(
                "INSERT INTO tb_agenda_manutencao (idVeiculo, idPecaManutencao,"
                " idTipoUso, proximaManutencaoKm, proximaManutencaoData,"
                " kmUltimaManutencao, dataUltimaManutencao, status)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,'PENDENTE')",
                (id_veiculo, regra["idPecaManutencao"], regra["idTipoUso"],
                 proxima_km, proxima_data, km_ultimo, data_ultima))
            agenda_id = cur.lastrowid
            notificado = 0
        total += 1
        if gerar_notificacao and not notificado:
            alerta_km = regra.get("alertaKmAnterior") or 0
            alerta_dias = regra.get("alertaDiasAnterior") or 0
            km_alerta = proxima_km is not None and (veiculo["kmAtual"] or 0) >= proxima_km - alerta_km
            data_alerta = proxima_data is not None and hoje >= proxima_data - timedelta(days=int(alerta_dias))
            if km_alerta or data_alerta:
                descricao = regra.get("manutencao") or "manutenção preventiva"
                moto = " ".join(filter(None, [veiculo.get("marca"), veiculo.get("modelo")]))
                mensagem = (f"Sua motocicleta {moto} ({veiculo.get('placa')}) está próxima da "
                            f"manutenção de {descricao}. Agende uma revisão com a oficina.")
                cur.execute(
                    "INSERT INTO tb_notificacao (idVeiculo, idCliente, tipoNotificacao,"
                    " titulo, mensagem) VALUES (%s,%s,'SISTEMA',%s,%s)",
                    (id_veiculo, veiculo["idCliente"],
                     f"Manutenção preventiva - {veiculo.get('placa')}", mensagem))
                _notify_telegram(
                    "Conect Oficina\n"
                    f"Olá, {(veiculo.get('cliente') or 'cliente').split()[0]}! 👋\n\n"
                    "Está chegando o momento de cuidar novamente da sua motocicleta.\n\n"
                    f"Motocicleta: {moto or '-'}\n"
                    f"Placa: {veiculo.get('placa') or '-'}\n"
                    f"Próximo cuidado: {descricao}.\n\n"
                    "Entre em contato com a oficina para agendar sua revisão."
                )
                cur.execute(
                    "UPDATE tb_agenda_manutencao SET notificado=1, dataNotificacao=NOW()"
                    " WHERE idAgendaManutencao=%s", (agenda_id,))
    return total


@app.post("/configuracoes/manutencao/perfil")
@login_required
def config_manutencao_perfil_salvar():
    descricao = (request.form.get("descricao") or "").strip()
    if not descricao:
        flash("Informe o nome do perfil de uso.", "error")
        return redirect(url_for("configuracoes", tab="manutencao"))
    try:
        perfil_id = _form_int("idTipoUso", minimum=1)
        multiplicador_km = float(request.form.get("multiplicadorKm") or 1)
        multiplicador_dias = float(request.form.get("multiplicadorDias") or 1)
        if not 0 < multiplicador_km <= 9.99 or not 0 < multiplicador_dias <= 9.99:
            raise ValueError("Os multiplicadores devem estar entre 0,01 e 9,99.")
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("configuracoes", tab="manutencao"))
    ativo = 1 if request.form.get("ativo") == "on" else 0
    con = db()
    try:
        with con.cursor() as cur:
            if perfil_id:
                cur.execute(
                    "UPDATE tb_tipo_uso SET descricao=%s, multiplicadorKm=%s,"
                    " multiplicadorDias=%s, observacao=%s, ativo=%s, updatedAt=NOW()"
                    " WHERE idTipoUso=%s",
                    (descricao, multiplicador_km, multiplicador_dias,
                     (request.form.get("observacao") or "").strip() or None,
                     ativo, perfil_id))
            else:
                cur.execute(
                    "INSERT INTO tb_tipo_uso (descricao, multiplicadorKm, multiplicadorDias,"
                    " observacao, ativo) VALUES (%s,%s,%s,%s,%s)",
                    (descricao, multiplicador_km, multiplicador_dias,
                     (request.form.get("observacao") or "").strip() or None, ativo))
                perfil_id = cur.lastrowid
            cur.execute("SELECT idVeiculo FROM tb_veiculo_config WHERE idTipoUso=%s", (perfil_id,))
            veiculos = [r["idVeiculo"] for r in cur.fetchall()]
            for vid in veiculos:
                _agenda_manutencao_atualizar(cur, vid)
    finally:
        con.close()
    flash("Perfil de uso salvo com sucesso!", "success")
    return redirect(url_for("configuracoes", tab="manutencao"))


@app.post("/configuracoes/manutencao/regra")
@login_required
def config_manutencao_regra_salvar():
    try:
        regra_id = _form_int("idRegraManutencao", minimum=1)
        tipo_id = _form_int("idTipoUso", minimum=1)
        peca_id = _form_int("idPecaManutencao", minimum=1)
        intervalo_km = _form_int("intervaloKm", default=None, minimum=1)
        prazo_meses_raw = (request.form.get("intervaloMeses") or "").strip()
        prazo_meses = float(prazo_meses_raw) if prazo_meses_raw else 0
        if prazo_meses < 0 or (not intervalo_km and not prazo_meses):
            raise ValueError("Informe a quilometragem ou o prazo da revisão.")
        intervalo_dias = int(round(prazo_meses * 30)) if prazo_meses else None
        alerta_km = _form_int("alertaKm", default=100, minimum=0)
        alerta_dias = _form_int("alertaDias", default=7, minimum=0)
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("configuracoes", tab="manutencao"))
    ativo = 1 if request.form.get("ativo") == "on" else 0
    con = db()
    try:
        with con.cursor() as cur:
            try:
                if regra_id:
                    cur.execute(
                        "UPDATE tb_regra_manutencao SET idTipoUso=%s, idPecaManutencao=%s,"
                        " intervaloKmEspecifico=%s, intervaloDiasEspecifico=%s,"
                        " alertaKmAnterior=%s, alertaDiasAnterior=%s, ativo=%s, updatedAt=NOW()"
                        " WHERE idRegraManutencao=%s",
                        (tipo_id, peca_id, intervalo_km, intervalo_dias,
                         alerta_km, alerta_dias, ativo, regra_id))
                else:
                    cur.execute(
                        "INSERT INTO tb_regra_manutencao (idTipoUso, idPecaManutencao,"
                        " intervaloKmEspecifico, intervaloDiasEspecifico, alertaKmAnterior,"
                        " alertaDiasAnterior, ativo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (tipo_id, peca_id, intervalo_km, intervalo_dias,
                         alerta_km, alerta_dias, ativo))
            except pymysql.err.IntegrityError:
                flash("Já existe uma regra para este perfil e item de manutenção.", "error")
                return redirect(url_for("configuracoes", tab="manutencao"))
            cur.execute("SELECT idVeiculo FROM tb_veiculo_config WHERE idTipoUso=%s", (tipo_id,))
            veiculos = [r["idVeiculo"] for r in cur.fetchall()]
            for vid in veiculos:
                _agenda_manutencao_atualizar(cur, vid)
    finally:
        con.close()
    flash("Regra de manutenção salva com sucesso!", "success")
    return redirect(url_for("configuracoes", tab="manutencao"))


@app.post("/configuracoes/manutencao/regra/<int:regra_id>/status")
@login_required
def config_manutencao_regra_status(regra_id):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("UPDATE tb_regra_manutencao SET ativo=1-ativo, updatedAt=NOW()"
                        " WHERE idRegraManutencao=%s", (regra_id,))
    finally:
        con.close()
    return redirect(url_for("configuracoes", tab="manutencao"))


@app.post("/configuracoes/manutencao/veiculo")
@login_required
def config_manutencao_veiculo_salvar():
    try:
        veiculo_id = _form_int("idVeiculo", minimum=1)
        tipo_id = _form_int("idTipoUso", minimum=1)
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("configuracoes", tab="manutencao"))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idVeiculo FROM tb_veiculo WHERE idVeiculo=%s LIMIT 1", (veiculo_id,))
            if not cur.fetchone():
                flash("Motocicleta não encontrada.", "error")
                return redirect(url_for("configuracoes", tab="manutencao"))
            cur.execute("SELECT idTipoUso FROM tb_tipo_uso WHERE idTipoUso=%s AND ativo=1 LIMIT 1", (tipo_id,))
            if not cur.fetchone():
                flash("Perfil de uso inválido ou inativo.", "error")
                return redirect(url_for("configuracoes", tab="manutencao"))
            cur.execute("SELECT idVeiculoConfig FROM tb_veiculo_config WHERE idVeiculo=%s LIMIT 1", (veiculo_id,))
            config = cur.fetchone()
            if config:
                cur.execute("UPDATE tb_veiculo_config SET idTipoUso=%s, updatedAt=NOW()"
                            " WHERE idVeiculo=%s", (tipo_id, veiculo_id))
            else:
                cur.execute("SELECT COALESCE(MAX(kmAtual), 0) AS km FROM tb_veiculo_historico_km"
                            " WHERE idVeiculo=%s", (veiculo_id,))
                km = (cur.fetchone() or {}).get("km") or 0
                cur.execute("INSERT INTO tb_veiculo_config (idVeiculo, idTipoUso, kmAtual)"
                            " VALUES (%s,%s,%s)", (veiculo_id, tipo_id, km))
            _agenda_manutencao_atualizar(cur, veiculo_id)
    finally:
        con.close()
    flash("Perfil da motocicleta atualizado e agenda recalculada!", "success")
    return redirect(url_for("configuracoes", tab="manutencao"))


@app.post("/configuracoes/manutencao/sincronizar")
@login_required
def config_manutencao_sincronizar():
    con = db()
    total = 0
    try:
        with con.cursor() as cur:
            cur.execute("SELECT idVeiculo FROM tb_veiculo")
            for row in cur.fetchall():
                total += _agenda_manutencao_atualizar(cur, row["idVeiculo"], True)
    finally:
        con.close()
    flash(f"Agenda atualizada para {total} item(ns) e avisos verificados.", "success")
    return redirect(url_for("configuracoes", tab="manutencao"))


@app.post("/configuracoes/telegram")
@login_required
def config_tg_salvar():
    token = (request.form.get("token") or "").strip()
    chat_id = (request.form.get("chat_id") or "").strip()
    ativo = 1 if request.form.get("ativo") == "on" else 0
    acao = request.form.get("acao") or "salvar"
    if token:
        set_config("telegram_bot_token", token, session.get("idUsuario"))
    if chat_id:
        set_config("telegram_chat_id", chat_id, session.get("idUsuario"))
    set_config("telegram_ativo", str(ativo), session.get("idUsuario"))
    if acao == "testar":
        cfg = get_configs()
        tok = token or cfg["telegram_bot_token"]
        target = chat_id or cfg["telegram_chat_id"]
        if not tok:
            flash("Informe o token do bot para testar.", "error")
        else:
            ok, info = _test_telegram(tok, target)
            flash(("Telegram conectado: " + info) if ok else ("Telegram: " + info),
                  "success" if ok else "error")
    else:
        flash("Configurações do Telegram salvas!", "success")
    return redirect(url_for("configuracoes"))


@app.post("/configuracoes/gmail")
@login_required
def config_gmail_salvar():
    email = (request.form.get("email") or "").strip()
    key = (request.form.get("appkey") or "").strip()
    ativo = 1 if request.form.get("ativo") == "on" else 0
    acao = request.form.get("acao") or "salvar"
    cfg = get_configs()
    if email:
        set_config("gmail_email", email, session.get("idUsuario"))
    if key:
        set_config("gmail_app_key", key, session.get("idUsuario"))
    set_config("gmail_ativo", str(ativo), session.get("idUsuario"))
    email_eff = email or cfg["gmail_email"]
    key_eff = key or cfg["gmail_app_key"]
    if acao == "testar":
        if not email_eff or not key_eff:
            flash("Informe e-mail e chave de app para testar.", "error")
        else:
            try:
                _send_gmail(email_eff, key_eff, email_eff,
                            "Conect Oficina - teste de envio",
                            "Este é um e-mail de teste do Conect Oficina. Se você recebeu,"
                            " o Gmail está configurado corretamente.")
                flash(f"E-mail de teste enviado para {email_eff}!", "success")
            except Exception as e:
                flash(f"Falha no envio: {e}", "error")
    else:
        flash("Configurações do Gmail salvas!", "success")
    return redirect(url_for("configuracoes"))


# ---------- PORTAL DO CLIENTE (login com CPF) ----------
def login_cliente_required(f):
    @wraps(f)
    def w(*a, **kw):
        if not session.get("idCliente"):
            flash("Informe seu CPF para acessar o portal.", "error")
            return redirect(url_for("portal_login"))
        return f(*a, **kw)
    return w


def _limpa_doc(s):
    return "".join(ch for ch in (s or "") if ch.isalnum())


def _registrar_acesso(idCliente, cpf, canal, sucesso, motivo=None):
    try:
        con = db()
        try:
            with con.cursor() as cur:
                cur.execute(
                    "INSERT INTO tb_cliente_acesso (idCliente, cpfInformado, canal,"
                    " sucesso, motivoFalha, ipAddress, userAgent)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (idCliente, (cpf or "")[:20], canal, 1 if sucesso else 0,
                     motivo, request.remote_addr,
                     (request.user_agent.string or "")[:200]))
        finally:
            con.close()
    except Exception:
        pass


@app.get("/portal")
@app.get("/portal/")
def portal_institucional():
    return render_template("views/site/index.html")


@app.get("/portal/login")  # legado -> /portal/minhamoto/login
def portal_login_legado():
    return redirect(url_for("portal_login"))


@app.get("/portal/minhamoto/login")
def portal_login():
    if session.get("idCliente"):
        return redirect(url_for("portal_inicio"))
    return render_template("views/portal/login.html", page_title="Portal do cliente")


@app.post("/portal/minhamoto/login")
def portal_entrar():
    cpf = (request.form.get("cpf") or "").strip()
    digits = _limpa_doc(cpf)
    if not digits:
        flash("Informe seu CPF/CNPJ.", "error")
        return redirect(url_for("portal_login"))
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT * FROM tb_cliente WHERE"
                " REPLACE(REPLACE(REPLACE(REPLACE(cpfCnpj,'.',''),'-',''),'/',''),' ','')=%s"
                " LIMIT 1", (digits,))
            c = cur.fetchone()
    finally:
        con.close()
    if not c:
        _registrar_acesso(None, digits, "web", False, "CPF não encontrado")
        flash("CPF não encontrado. Verifique o número.", "error")
        return redirect(url_for("portal_login"))
    if int(c.get("ativo") or 0) != 1:
        _registrar_acesso(c["idCliente"], digits, "web", False, "Cadastro inativo")
        flash("Cadastro inativo. Fale com a oficina.", "error")
        return redirect(url_for("portal_login"))
    session.clear()
    session.permanent = True
    session["idCliente"] = c["idCliente"]
    session["cliente_nome"] = c["nome"]
    _registrar_acesso(c["idCliente"], digits, "web", True, None)
    return redirect(url_for("portal_inicio"))


@app.get("/portal/inicio")
@login_cliente_required
def portal_inicio():
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT * FROM tb_cliente WHERE idCliente=%s LIMIT 1",
                        (session["idCliente"],))
            c = cur.fetchone()
            if not c:
                session.clear()
                return redirect(url_for("portal_login"))
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, o.dataAbertura, o.dataConclusao,"
                " o.valorTotal, o.idStatus, v.idVeiculo, v.placa, v.modelo,"
                " s.descricao AS status, s.cor AS status_cor,"
                " GROUP_CONCAT(DISTINCT sv.descricao ORDER BY sv.descricao SEPARATOR ' | ') AS servicos"
                " FROM tb_ordem_servico o"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " LEFT JOIN tb_os_servico os ON os.idOrdemServico=o.idOrdemServico"
                " LEFT JOIN tb_servico sv ON sv.idServico=os.idServico"
                " WHERE o.idCliente=%s GROUP BY o.idOrdemServico"
                " ORDER BY o.idOrdemServico DESC LIMIT 8",
                (session["idCliente"],))
            oss = cur.fetchall()
            cur.execute(
                "SELECT v.*, COALESCE(vc.kmAtual, 0) AS kmAtual,"
                " vc.ultimaManutencao FROM tb_veiculo v"
                " LEFT JOIN tb_veiculo_config vc ON vc.idVeiculo=v.idVeiculo"
                " WHERE v.idCliente=%s ORDER BY v.idVeiculo", (session["idCliente"],))
            veiculos = cur.fetchall()
            cur.execute(
                "SELECT o.idOrcamento, o.numeroOrcamento, o.valorTotal, o.status,"
                " o.validadeData, v.placa, v.modelo"
                " FROM tb_orcamento o LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " WHERE o.idCliente=%s ORDER BY o.createdAt DESC LIMIT 5",
                (session["idCliente"],))
            orcamentos = cur.fetchall()
            cur.execute(
                "SELECT a.proximaManutencaoKm, a.proximaManutencaoData, a.status,"
                " v.placa, v.modelo, pm.descricao AS manutencao"
                " FROM tb_agenda_manutencao a"
                " JOIN tb_veiculo v ON v.idVeiculo=a.idVeiculo"
                " LEFT JOIN tb_peca_manutencao pm ON pm.idPecaManutencao=a.idPecaManutencao"
                " WHERE v.idCliente=%s AND a.status NOT IN ('CONCLUIDA','CANCELADA')"
                " ORDER BY COALESCE(a.proximaManutencaoData, '2999-12-31'), a.proximaManutencaoKm"
                " LIMIT 4", (session["idCliente"],))
            manutencoes = cur.fetchall()
            cur.execute(
                "SELECT * FROM tb_notificacao WHERE idCliente=%s"
                " ORDER BY lida, dataEnvio DESC LIMIT 4", (session["idCliente"],))
            notificacoes = [
                {**n, "titulo": portal_texto_f(n.get("titulo")),
                 "mensagem": portal_texto_f(n.get("mensagem"))}
                for n in cur.fetchall()
            ]
            cur.execute(
                "SELECT COUNT(*) AS total FROM tb_notificacao"
                " WHERE idCliente=%s AND lida=0", (session["idCliente"],))
            notif_count = int((cur.fetchone() or {}).get("total") or 0)
            cur.execute(
                "SELECT MAX(COALESCE(o.dataConclusao, o.dataEntrega, o.dataAbertura)) AS ultima"
                " FROM tb_ordem_servico o WHERE o.idCliente=%s AND o.idStatus IN (8,10)",
                (session["idCliente"],))
            ultima = (cur.fetchone() or {}).get("ultima")
    finally:
        con.close()
    concluidas = sum(1 for o in oss if int(o.get("idStatus") or 0) in (8, 10))
    andamento = sum(1 for o in oss if int(o.get("idStatus") or 0) not in (8, 9, 10))
    pendentes = sum(1 for o in orcamentos if (o.get("status") or "").upper() in
                    ("PENDENTE", "ENVIADO", "AGUARDANDO_APROVACAO"))
    return render_template(
        "views/portal/inicio.html", c=c, oss=oss, veiculos=veiculos,
        orcamentos=orcamentos, manutencoes=manutencoes, notificacoes=notificacoes,
        notif_count=notif_count, concluidas=concluidas, andamento=andamento,
         pendentes=pendentes, ultima_manutencao=ultima, active="dashboard",
         page_title="Início")


def _portal_cliente_base(cur):
    cur.execute("SELECT * FROM tb_cliente WHERE idCliente=%s LIMIT 1",
                (session["idCliente"],))
    c = cur.fetchone()
    if not c:
        session.clear()
        return None, 0, 0
    cur.execute(
        "SELECT * FROM tb_endereco WHERE idCliente=%s"
        " ORDER BY principal DESC, idEndereco DESC LIMIT 1",
        (session["idCliente"],))
    c["_endereco"] = cur.fetchone() or {}
    cur.execute("SELECT COUNT(*) AS total FROM tb_notificacao"
                " WHERE idCliente=%s AND lida=0", (session["idCliente"],))
    notif_count = int((cur.fetchone() or {}).get("total") or 0)
    cur.execute("SELECT COUNT(*) AS total FROM tb_orcamento"
                " WHERE idCliente=%s AND UPPER(COALESCE(status, 'PENDENTE'))"
                " IN ('PENDENTE','ENVIADO','AGUARDANDO_APROVACAO')",
                (session["idCliente"],))
    return c, notif_count, int((cur.fetchone() or {}).get("total") or 0)


@app.get("/portal/servicos")
@login_cliente_required
def portal_servicos():
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, o.dataAbertura, o.dataConclusao,"
                " o.valorTotal, o.idStatus, v.idVeiculo, v.placa, v.modelo,"
                " s.descricao AS status, s.cor AS status_cor,"
                " GROUP_CONCAT(DISTINCT sv.descricao ORDER BY sv.descricao SEPARATOR ' | ') AS servicos"
                " FROM tb_ordem_servico o LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " LEFT JOIN tb_os_servico os ON os.idOrdemServico=o.idOrdemServico"
                " LEFT JOIN tb_servico sv ON sv.idServico=os.idServico"
                " WHERE o.idCliente=%s GROUP BY o.idOrdemServico ORDER BY o.dataAbertura DESC",
                (session["idCliente"],))
            oss = cur.fetchall()
    finally:
        con.close()
    return render_template("views/portal/servicos.html", c=c, oss=oss,
                           notif_count=notif_count, pendentes=pendentes, active="servicos",
                           page_title="Meus serviços")


def _portal_os(cur, oid):
    cur.execute(
        "SELECT o.*, v.placa, v.marca, v.modelo, v.anoFabricacao,"
        " s.descricao AS status, s.cor AS status_cor,"
        " c.nome AS cliente, c.telefone"
        " FROM tb_ordem_servico o JOIN tb_cliente c ON c.idCliente=o.idCliente"
        " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
        " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
        " WHERE o.idOrdemServico=%s AND o.idCliente=%s LIMIT 1",
        (oid, session["idCliente"]))
    return cur.fetchone()


@app.get("/portal/servicos/<int:oid>")
@login_cliente_required
def portal_servico_detalhe(oid):
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            os = _portal_os(cur, oid)
            if not os:
                flash("Serviço não encontrado.", "error")
                return redirect(url_for("portal_servicos"))
            cur.execute(
                "SELECT os.quantidade, os.valorUnitario, os.valorTotal, os.dataExecucao,"
                " s.descricao FROM tb_os_servico os JOIN tb_servico s ON s.idServico=os.idServico"
                " WHERE os.idOrdemServico=%s ORDER BY os.idOsServico", (oid,))
            servicos = cur.fetchall()
            cur.execute(
                "SELECT h.dataMovimentacao, h.observacao, s.descricao AS status, s.cor"
                " FROM tb_os_historico h JOIN tb_status_os s ON s.idStatus=h.idStatus"
                " WHERE h.idOrdemServico=%s ORDER BY h.dataMovimentacao DESC", (oid,))
            historico = cur.fetchall()
            cur.execute(
                "SELECT * FROM tb_orcamento WHERE idOrcamento=%s AND idCliente=%s LIMIT 1",
                (os.get("idOrcamento"), session["idCliente"]))
            orcamento = cur.fetchone()
    finally:
        con.close()
    return render_template("views/portal/servico_detalhe.html", c=c, os=os,
                           servicos=servicos, historico=historico, orcamento=orcamento,
                           notif_count=notif_count, pendentes=pendentes, active="servicos",
                           page_title=os["numeroOS"])


@app.post("/portal/servicos/<int:oid>/aprovar")
@login_cliente_required
def portal_servico_aprovar(oid):
    """Permite aprovar uma OS pendente mesmo quando o orçamento legado não foi vinculado."""
    telegram_text = None
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT o.idOrdemServico, o.idCliente, o.idStatus, o.idOrcamento, o.numeroOS,"
                " c.nome AS cliente, v.modelo, v.placa"
                " FROM tb_ordem_servico o JOIN tb_cliente c ON c.idCliente=o.idCliente"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " WHERE o.idOrdemServico=%s AND o.idCliente=%s LIMIT 1",
                (oid, session["idCliente"]))
            os = cur.fetchone()
            if not os:
                flash("Serviço não encontrado.", "error")
                return redirect(url_for("portal_servicos"))
            if int(os.get("idStatus") or 0) != 1:
                flash("Esta ordem não está aguardando aprovação.", "error")
                return redirect(url_for("portal_servico_detalhe", oid=oid))

            cur.execute(
                "UPDATE tb_ordem_servico SET idStatus=5, updatedAt=NOW()"
                " WHERE idOrdemServico=%s AND idCliente=%s AND idStatus=1",
                (oid, session["idCliente"]))
            cur.execute(
                "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario, observacao)"
                " VALUES (%s, 5, NULL, %s)",
                (oid, "Orçamento aprovado pelo cliente; execução iniciada pelo portal"))
            if os.get("idOrcamento"):
                cur.execute(
                    "UPDATE tb_orcamento SET status='APROVADO', aprovadoPor=%s,"
                    " dataAprovacao=NOW(), updatedAt=NOW()"
                    " WHERE idOrcamento=%s AND idCliente=%s",
                    (session.get("cliente_nome") or "Cliente", os["idOrcamento"], session["idCliente"]))
            telegram_text = _telegram_os_text(
                os, "Em execução",
                evento="Orçamento aprovado pelo cliente; execução iniciada")
    finally:
        con.close()
    _notify_telegram(telegram_text)
    flash("Orçamento aprovado. A OS foi encaminhada para execução.", "success")
    return redirect(url_for("portal_servico_detalhe", oid=oid))


@app.get("/portal/orcamentos")
@login_cliente_required
def portal_orcamentos():
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            cur.execute(
                "SELECT o.*, v.placa, v.modelo,"
                " (SELECT COUNT(*) FROM tb_orcamento_item i WHERE i.idOrcamento=o.idOrcamento) AS itens"
                " FROM tb_orcamento o LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " WHERE o.idCliente=%s ORDER BY o.createdAt DESC", (session["idCliente"],))
            orcamentos = cur.fetchall()
    finally:
        con.close()
    return render_template("views/portal/orcamentos.html", c=c, orcamentos=orcamentos,
                           notif_count=notif_count, pendentes=pendentes, active="orcamentos",
                           page_title="Orçamentos")


@app.get("/portal/orcamentos/<int:orcamento_id>")
@login_cliente_required
def portal_orcamento_detalhe(orcamento_id):
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            cur.execute(
                "SELECT o.*, v.placa, v.marca, v.modelo"
                " FROM tb_orcamento o LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " WHERE o.idOrcamento=%s AND o.idCliente=%s LIMIT 1",
                (orcamento_id, session["idCliente"]))
            orcamento = cur.fetchone()
            if not orcamento:
                flash("Orçamento não encontrado.", "error")
                return redirect(url_for("portal_orcamentos"))
            cur.execute("SELECT * FROM tb_orcamento_item WHERE idOrcamento=%s"
                        " ORDER BY tipo, idOrcamentoItem", (orcamento_id,))
            itens = cur.fetchall()
    finally:
        con.close()
    return render_template("views/portal/orcamento_detalhe.html", c=c,
                           orcamento=orcamento, itens=itens, notif_count=notif_count,
                           pendentes=pendentes, active="orcamentos",
                           page_title=orcamento["numeroOrcamento"])


@app.post("/portal/orcamentos/<int:orcamento_id>/aprovar")
@login_cliente_required
def portal_orcamento_aprovar(orcamento_id):
    telegram_text = None
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute(
                "SELECT o.*, c.nome AS cliente, v.modelo, v.placa"
                " FROM tb_orcamento o JOIN tb_cliente c ON c.idCliente=o.idCliente"
                " LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " WHERE o.idOrcamento=%s AND o.idCliente=%s LIMIT 1",
                (orcamento_id, session["idCliente"]))
            orcamento = cur.fetchone()
            if not orcamento:
                flash("Orçamento não encontrado.", "error")
                return redirect(url_for("portal_orcamentos"))
            status = (orcamento.get("status") or "").upper()
            if status in ("APROVADO", "REPROVADO", "CANCELADO"):
                flash("Este orçamento já foi encerrado.", "error")
                return redirect(url_for("portal_orcamento_detalhe", orcamento_id=orcamento_id))
            cur.execute(
                "UPDATE tb_orcamento SET status='APROVADO', aprovadoPor=%s,"
                " dataAprovacao=NOW(), updatedAt=NOW() WHERE idOrcamento=%s AND idCliente=%s",
                (session.get("cliente_nome") or "Cliente", orcamento_id, session["idCliente"]))
            cur.execute(
                "SELECT o.idOrdemServico, o.idStatus, o.numeroOS, s.descricao AS status"
                " FROM tb_ordem_servico o LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " WHERE o.idOrcamento=%s AND o.idCliente=%s LIMIT 1",
                (orcamento_id, session["idCliente"]))
            os = cur.fetchone()
            if os and int(os.get("idStatus") or 0) == 1:
                cur.execute("UPDATE tb_ordem_servico SET idStatus=5, updatedAt=NOW()"
                            " WHERE idOrdemServico=%s", (os["idOrdemServico"],))
                cur.execute(
                    "INSERT INTO tb_os_historico (idOrdemServico, idStatus, idUsuario, observacao)"
                    " VALUES (%s, 5, NULL, %s)",
                    (os["idOrdemServico"], "Orçamento aprovado pelo cliente; execução iniciada pelo portal"))
                os["status"] = "Em execução"
            telegram_text = _telegram_budget_text(
                orcamento, "Aprovado", os=os,
                evento="Orçamento aprovado pelo cliente")
    finally:
        con.close()
    _notify_telegram(telegram_text)
    flash("Orçamento aprovado. A OS foi encaminhada para execução.", "success")
    return redirect(url_for("portal_orcamento_detalhe", orcamento_id=orcamento_id))


@app.get("/portal/veiculos")
@login_cliente_required
def portal_veiculos():
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            cur.execute(
                "SELECT v.*, COALESCE(vc.kmAtual, 0) AS kmAtual, vc.ultimaManutencao,"
                " (SELECT MAX(COALESCE(o.dataConclusao, o.dataEntrega, o.dataAbertura))"
                "  FROM tb_ordem_servico o WHERE o.idVeiculo=v.idVeiculo AND o.idStatus IN (8,10)) AS ultima_os"
                " FROM tb_veiculo v LEFT JOIN tb_veiculo_config vc ON vc.idVeiculo=v.idVeiculo"
                " WHERE v.idCliente=%s ORDER BY v.idVeiculo", (session["idCliente"],))
            veiculos = cur.fetchall()
    finally:
        con.close()
    return render_template("views/portal/veiculos.html", c=c, veiculos=veiculos,
                           notif_count=notif_count, pendentes=pendentes, active="veiculos",
                           page_title="Minhas motocicletas")


@app.get("/portal/veiculos/<int:veiculo_id>")
@login_cliente_required
def portal_veiculo_detalhe(veiculo_id):
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            cur.execute("SELECT v.*, COALESCE(vc.kmAtual, 0) AS kmAtual, vc.ultimaManutencao"
                        " FROM tb_veiculo v LEFT JOIN tb_veiculo_config vc ON vc.idVeiculo=v.idVeiculo"
                        " WHERE v.idVeiculo=%s AND v.idCliente=%s LIMIT 1",
                        (veiculo_id, session["idCliente"]))
            veiculo = cur.fetchone()
            if not veiculo:
                flash("Motocicleta não encontrada.", "error")
                return redirect(url_for("portal_veiculos"))
            cur.execute("SELECT * FROM tb_veiculo_historico_km WHERE idVeiculo=%s"
                        " ORDER BY dataRegistro DESC, idHistoricoKm DESC", (veiculo_id,))
            kms = cur.fetchall()
            cur.execute(
                "SELECT o.idOrdemServico, o.numeroOS, o.dataAbertura, o.dataConclusao,"
                " o.valorTotal, s.descricao AS status, s.cor AS status_cor"
                " FROM tb_ordem_servico o LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " WHERE o.idVeiculo=%s AND o.idCliente=%s ORDER BY o.dataAbertura DESC",
                (veiculo_id, session["idCliente"]))
            oss = cur.fetchall()
            cur.execute(
                "SELECT a.*, pm.descricao AS manutencao FROM tb_agenda_manutencao a"
                " LEFT JOIN tb_peca_manutencao pm ON pm.idPecaManutencao=a.idPecaManutencao"
                " WHERE a.idVeiculo=%s ORDER BY COALESCE(a.proximaManutencaoData, '2999-12-31'), a.proximaManutencaoKm",
                (veiculo_id,))
            manutencoes = cur.fetchall()
    finally:
        con.close()
    return render_template("views/portal/veiculo_detalhe.html", c=c, veiculo=veiculo,
                           kms=kms, oss=oss, manutencoes=manutencoes,
                           notif_count=notif_count, pendentes=pendentes, active="veiculos",
                           page_title=f"{veiculo.get('marca') or ''} {veiculo.get('modelo') or ''}".strip())


@app.get("/portal/notificacoes")
@login_cliente_required
def portal_notificacoes():
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            cur.execute("SELECT n.*, v.placa FROM tb_notificacao n"
                        " LEFT JOIN tb_veiculo v ON v.idVeiculo=n.idVeiculo"
                        " WHERE n.idCliente=%s ORDER BY n.lida, n.dataEnvio DESC",
                        (session["idCliente"],))
            notificacoes = [
                {**n, "titulo": portal_texto_f(n.get("titulo")),
                 "mensagem": portal_texto_f(n.get("mensagem"))}
                for n in cur.fetchall()
            ]
    finally:
        con.close()
    return render_template("views/portal/notificacoes.html", c=c,
                           notificacoes=notificacoes, notif_count=notif_count,
                           pendentes=pendentes,
                           active="notificacoes", page_title="Notificações")


@app.post("/portal/notificacoes/<int:notificacao_id>/ler")
@login_cliente_required
def portal_notificacao_ler(notificacao_id):
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("UPDATE tb_notificacao SET lida=1, dataLeitura=NOW()"
                        " WHERE idNotificacao=%s AND idCliente=%s",
                        (notificacao_id, session["idCliente"]))
    finally:
        con.close()
    return redirect(request.referrer or url_for("portal_notificacoes"))


def _portal_blocos_manutencao(cur, idCliente, sel):
    """Monta os blocos de manutenção por veículo (roteiro do que foi trocado)."""
    cur.execute("SELECT * FROM tb_empresa WHERE ativo=1 ORDER BY idEmpresa LIMIT 1")
    emp = cur.fetchone() or {}
    cur.execute(
        "SELECT v.*, COALESCE(vc.kmAtual,0) AS kmAtualCfg, vc.ultimaManutencao"
        " FROM tb_veiculo v LEFT JOIN tb_veiculo_config vc ON vc.idVeiculo=v.idVeiculo"
        " WHERE v.idCliente=%s ORDER BY v.idVeiculo", (idCliente,))
    veiculos = cur.fetchall()
    ids = [v["idVeiculo"] for v in veiculos]
    if sel != "todos":
        try:
            sel_id = int(sel)
        except (TypeError, ValueError):
            sel_id = None
        if sel_id not in ids:
            sel = "todos"
    show = [int(sel)] if sel != "todos" else ids
    blocos = []
    for v in veiculos:
        if v["idVeiculo"] not in show:
            continue
        cur.execute(
            "SELECT o.idOrdemServico, o.numeroOS, o.dataAbertura, o.dataPrevisaoConclusao,"
            " o.dataConclusao, o.dataEntrega, o.valorTotal, o.valorPecas,"
            " o.valorMaoDeObra, o.valorDesconto, o.valorAcrescimo, o.observacao,"
            " o.laudoTecnico, o.kmAbertura, o.kmAtual, s.descricao AS status"
            " FROM tb_ordem_servico o LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
            " WHERE o.idVeiculo=%s AND o.idCliente=%s ORDER BY o.dataAbertura DESC",
            (v["idVeiculo"], idCliente))
        oss = cur.fetchall()
        for o in oss:
            cur.execute(
                "SELECT sv.descricao, os.quantidade, os.valorUnitario, os.valorTotal,"
                " os.dataExecucao, os.observacao FROM tb_os_servico os"
                " JOIN tb_servico sv ON sv.idServico=os.idServico"
                " WHERE os.idOrdemServico=%s ORDER BY os.idOsServico", (o["idOrdemServico"],))
            o["servicos"] = cur.fetchall()
            cur.execute(
                "SELECT p.descricao, p.codigo, op.quantidade, op.valorUnitario, op.valorTotal,"
                " op.condicaoPeca, op.garantiaDias, op.observacao FROM tb_os_peca op"
                " JOIN tb_peca p ON p.idPeca=op.idPeca WHERE op.idOrdemServico=%s"
                " ORDER BY op.idOsPeca",
                (o["idOrdemServico"],))
            o["pecas"] = cur.fetchall()
            cur.execute(
                "SELECT h.dataMovimentacao, h.observacao, s.descricao AS status,"
                " u.nome AS usuario FROM tb_os_historico h"
                " LEFT JOIN tb_status_os s ON s.idStatus=h.idStatus"
                " LEFT JOIN tb_usuario u ON u.idUsuario=h.idUsuario"
                " WHERE h.idOrdemServico=%s"
                " ORDER BY h.dataMovimentacao DESC, h.idOsHistorico DESC",
                (o["idOrdemServico"],))
            o["historico"] = cur.fetchall()
        km_ult = None
        for o in oss:
            if o.get("kmAtual") or o.get("kmAbertura"):
                km_ult = o.get("kmAtual") or o.get("kmAbertura")
                break
        blocos.append({"veiculo": v, "oss": oss, "km_ultima": km_ult})
    return emp, veiculos, sel, blocos


@app.get("/portal/relatorios/")
@app.get("/portal/relatorios")
@login_cliente_required
def portal_relatorios():
    sel = (request.args.get("veiculo") or "todos").strip()
    con = db()
    try:
        with con.cursor() as cur:
            c, notif_count, pendentes = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            emp, veiculos, sel, blocos = _portal_blocos_manutencao(
                cur, session["idCliente"], sel)
    finally:
        con.close()
    return render_template("views/portal/relatorios.html", c=c, emp=emp,
                           veiculos=veiculos, sel=sel, blocos=blocos,
                           notif_count=notif_count, pendentes=pendentes,
                           active="relatorios", page_title="Relatórios")


def _pdf_historico_legacy(emp, cliente, blocos, titulo):
    """Gera o PDF do histórico de manutenções (individual ou agrupado)."""
    from fpdf import FPDF

    class HPDF(FPDF):
        def header(self):
            if self.page_no() == 1:
                return
            self.set_fill_color(225, 29, 46)
            self.rect(0, 0, 210, 13, "F")
            self.set_xy(14, 3)
            self.set_font("Helvetica", "B", 8.5)
            self.set_text_color(255, 255, 255)
            self.cell(0, 6, _safe("CONECT OFICINA  |  HISTORICO DE MANUTENCAO"),
                      new_x="LMARGIN", new_y="NEXT")

        def footer(self):
            self.set_y(-15)
            self.set_font("Helvetica", "I", 7.5)
            self.set_text_color(120, 120, 120)
            self.cell(0, 10, _safe(
                f"Conect Oficina  |  Gerado em {_dt(datetime.now())}  |  Pagina "
                f"{self.page_no()}/{{nb}}"), align="C")

    pdf = HPDF(format="A4")
    pdf.alias_nb_pages("{nb}")
    pdf.set_auto_page_break(True, 22)
    pdf.add_page()
    M, W = 14, 182
    RED, DARK, MUTED = (225, 29, 46), (20, 22, 26), (92, 99, 112)

    def next_page():
        pdf.add_page()
        pdf.set_y(18)

    def ensure_space(height):
        if pdf.get_y() + height > 270:
            next_page()

    def section_title(text, fill=DARK):
        pdf.set_fill_color(*fill)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_x(M)
        pdf.cell(W, 7, _safe("  " + text), fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*DARK)

    # Cabeçalho com hierarquia visual e identificação do relatório.
    pdf.set_fill_color(*RED)
    pdf.rect(0, 0, 210, 18, "F")
    pdf.set_xy(M, 4)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(75, 6, _safe("CONECT OFICINA"))
    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(W - 75, 6, _safe(titulo.upper()), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(25)
    pdf.set_text_color(*DARK)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(W, 7, _safe(emp.get("nomeFantasia") or emp.get("razaoSocial") or "Conect Oficina"),
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(W, 5, _safe(
        f"CNPJ: {emp.get('cnpj') or '-'}  |  Telefone: {emp.get('telefone') or '-'}  |  "
        f"E-mail: {emp.get('email') or '-'}\n"
        f"Endereço da oficina: {_endereco_txt(emp)}"))
    pdf.set_draw_color(*RED)
    pdf.set_line_width(0.7)
    pdf.line(M, pdf.get_y() + 3, M + W, pdf.get_y() + 3)
    pdf.set_y(pdf.get_y() + 7)

    section_title("CLIENTE E MOTOCICLETA")
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(226, 232, 240)
    client_y = pdf.get_y()
    pdf.set_xy(M + 5, client_y + 4)
    pdf.set_text_color(*DARK)
    pdf.set_font("Helvetica", "B", 9)
    pdf.multi_cell(W - 10, 5, _safe(
        f"Cliente: {cliente.get('nome') or '-'}\n"
        f"CPF/CNPJ: {cliente.get('cpfCnpj') or '-'}  |  Telefone: {cliente.get('telefone') or '-'}  |  "
        f"WhatsApp: {_valor_txt(cliente.get('whatsapp'))}\n"
        f"E-mail: {cliente.get('email') or '-'}\n"
        f"Endereço: {_endereco_txt(cliente.get('_endereco'))}"))
    client_h = max(32, pdf.get_y() - client_y + 4)
    pdf.rect(M, client_y, W, client_h, "D")
    pdf.set_y(client_y + client_h + 5)

    for b in blocos:
        v = b["veiculo"]
        ensure_space(35)
        vehicle_y = pdf.get_y()
        pdf.set_fill_color(255, 247, 248)
        pdf.set_draw_color(245, 198, 204)
        pdf.rect(M, vehicle_y, W, 30, "DF")
        pdf.set_xy(M + 5, vehicle_y + 3)
        pdf.set_text_color(*RED)
        pdf.set_font("Helvetica", "B", 11)
        pdf.multi_cell(W - 10, 6, _safe(
            f"{v.get('marca') or ''} {v.get('modelo') or ''}".strip() or "Motocicleta"))
        pdf.set_x(M + 5)
        pdf.set_text_color(*MUTED)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(W - 10, 5, _safe(
            f"PLACA: {v.get('placa') or '-'}   |   KM ÚLTIMA MANUTENÇÃO: {b['km_ultima'] or '-'}"),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(M + 5)
        pdf.cell(W - 10, 5, _safe(
            f"ANO: {v.get('anoFabricacao') or '-'}   |   COR: {v.get('cor') or '-'}   |   "
            f"RENAVAM: {v.get('renavam') or '-'}"),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_y(vehicle_y + 34)

        if not b["oss"]:
            ensure_space(18)
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(*MUTED)
            pdf.cell(W, 7, _safe("Nenhuma manutenção registrada para esta motocicleta."),
                     new_x="LMARGIN", new_y="NEXT")

        for o in b["oss"]:
            itens = []
            for s in (o.get("servicos") or []):
                linha = (
                    f"- SERVIÇO: {s.get('descricao') or '-'} (x{s.get('quantidade') or 1})"
                    f" | Unit.: {_brl(s.get('valorUnitario'))}"
                    f" | Total: {_brl(s.get('valorTotal'))}"
                )
                if s.get("dataExecucao"):
                    linha += f" | Execução: {_dt(s.get('dataExecucao'))}"
                itens.append(linha)
                if s.get("observacao"):
                    itens.append(f"  Obs. serviço: {s.get('observacao')}")
            for p in (o.get("pecas") or []):
                nome = p.get("descricao") or "-"
                if p.get("codigo"):
                    nome = f"[{p.get('codigo')}] {nome}"
                linha = (
                    f"- PEÇA: {nome} (x{p.get('quantidade') or 1})"
                    f" | Unit.: {_brl(p.get('valorUnitario'))}"
                    f" | Total: {_brl(p.get('valorTotal'))}"
                )
                if p.get("condicaoPeca"):
                    linha += f" | Condição: {p.get('condicaoPeca')}"
                if p.get("garantiaDias"):
                    linha += f" | Garantia: {p.get('garantiaDias')} dias"
                itens.append(linha)
                if p.get("observacao"):
                    itens.append(f"  Obs. peça: {p.get('observacao')}")
            itens_txt = "\n".join(itens) if itens else "- Nenhum item registrado"
            ensure_space(60)
            os_y = pdf.get_y()
            pdf.set_draw_color(220, 224, 230)
            pdf.set_fill_color(*DARK)
            pdf.rect(M, os_y, W, 8, "F")
            pdf.set_xy(M + 5, os_y + 1.5)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(94, 5, _safe(f"ORDEM {o.get('numeroOS') or '-'}"))
            pdf.cell(78, 5, _safe(o.get('status') or "Status não informado"), align="R",
                     new_x="LMARGIN", new_y="NEXT")
            pdf.set_xy(M + 5, os_y + 11)
            pdf.set_text_color(*DARK)
            pdf.set_font("Helvetica", "B", 8)
            pdf.cell(86, 5, _safe(f"DATA: {_dt(o.get('dataAbertura'))}"))
            pdf.cell(86, 5, _safe(f"TOTAL: {_brl(o.get('valorTotal'))}"), align="R",
                     new_x="LMARGIN", new_y="NEXT")
            pdf.set_xy(M + 5, os_y + 16)
            pdf.set_font("Helvetica", "", 7.5)
            pdf.cell(86, 5, _safe(f"PREVISÃO: {_dt(o.get('dataPrevisaoConclusao'))}"))
            pdf.cell(86, 5, _safe(
                f"CONCLUSÃO: {_dt(o.get('dataConclusao'))} | ENTREGA: {_dt(o.get('dataEntrega'))}"),
                     align="R", new_x="LMARGIN", new_y="NEXT")
            pdf.set_xy(M + 5, os_y + 22)
            pdf.set_font("Helvetica", "B", 8)
            pdf.set_text_color(*RED)
            pdf.cell(W - 10, 5, _safe("ITENS E SERVIÇOS REALIZADOS"),
                     new_x="LMARGIN", new_y="NEXT")
            pdf.set_x(M + 5)
            pdf.set_text_color(*DARK)
            pdf.set_font("Helvetica", "", 8.5)
            pdf.multi_cell(W - 10, 4.5, _safe_ml(itens_txt))
            pdf.set_x(M + 5)
            pdf.set_font("Helvetica", "B", 8)
            pdf.cell(W - 10, 5, _safe(
                f"QUILOMETRAGEM: {o.get('kmAtual') or o.get('kmAbertura') or '-'}"),
                new_x="LMARGIN", new_y="NEXT")
            box_h = pdf.get_y() - os_y + 3
            pdf.rect(M, os_y, W, box_h, "D")
            pdf.set_y(os_y + box_h + 3)
            historico = o.get("historico") or []
            if historico:
                ensure_space(18)
                pdf.set_fill_color(245, 247, 250)
                pdf.set_text_color(*DARK)
                pdf.set_font("Helvetica", "B", 8)
                pdf.cell(W, 6, _safe("HISTÓRICO DA ORDEM"), fill=True,
                         new_x="LMARGIN", new_y="NEXT")
                pdf.set_font("Helvetica", "", 7.8)
                for h in historico:
                    linha = (
                        f"{_dt(h.get('dataMovimentacao'))} | "
                        f"{h.get('status') or 'Atualização'}"
                    )
                    if h.get("usuario"):
                        linha += f" | Responsável: {h.get('usuario')}"
                    if h.get("observacao"):
                        linha += f" | {h.get('observacao')}"
                    ensure_space(10)
                    pdf.set_x(M + 3)
                    pdf.multi_cell(W - 6, 4.2, _safe_ml("- " + linha))
                pdf.set_y(pdf.get_y() + 2)
            if o.get("observacao") or o.get("laudoTecnico"):
                ensure_space(18)
                pdf.set_font("Helvetica", "B", 8)
                pdf.set_text_color(*RED)
                pdf.cell(W, 6, _safe("OBSERVAÇÕES TÉCNICAS"), fill=False,
                         new_x="LMARGIN", new_y="NEXT")
                pdf.set_text_color(*DARK)
                pdf.set_font("Helvetica", "", 8)
                notas = []
                if o.get("observacao"):
                    notas.append(f"Observação: {o.get('observacao')}")
                if o.get("laudoTecnico"):
                    notas.append(f"Laudo: {o.get('laudoTecnico')}")
                pdf.multi_cell(W, 4.5, _safe_ml("\n".join(notas)))
        pdf.ln(2)
    return bytes(pdf.output())


def _pdf_historico(emp, cliente, blocos, titulo):
    """Gera um PDF de manutenção com hierarquia visual e informações completas."""
    from fpdf import FPDF

    RED = (225, 29, 46)
    DARK = (20, 22, 26)
    INK = (31, 41, 55)
    MUTED = (92, 99, 112)
    LIGHT = (248, 250, 252)
    SOFT_RED = (255, 247, 248)
    BORDER = (220, 226, 234)
    GREEN = (22, 163, 74)

    class HPDF(FPDF):
        def header(self):
            if self.page_no() == 1:
                return
            self.set_fill_color(*DARK)
            self.rect(0, 0, 210, 12, "F")
            self.set_xy(14, 2.5)
            self.set_font("Helvetica", "B", 8.5)
            self.set_text_color(255, 255, 255)
            self.cell(110, 6, _safe("CONECT OFICINA"))
            self.set_font("Helvetica", "", 7.5)
            self.cell(72, 6, _safe(titulo.upper()), align="R",
                      new_x="LMARGIN", new_y="NEXT")

        def footer(self):
            self.set_y(-14)
            self.set_draw_color(*BORDER)
            self.line(14, self.get_y(), 196, self.get_y())
            self.set_font("Helvetica", "I", 7.2)
            self.set_text_color(*MUTED)
            self.cell(0, 9, _safe(
                f"Conect Oficina  |  Documento gerado em {_dt(datetime.now())}  |  "
                f"Página {self.page_no()}/{{nb}}"), align="C")

    pdf = HPDF(format="A4")
    pdf.alias_nb_pages("{nb}")
    pdf.set_auto_page_break(True, 20)
    pdf.add_page()
    M, W = 14, 182

    def ensure_space(height):
        if pdf.get_y() + height > 270:
            pdf.add_page()
            pdf.set_y(19)

    def short(value, limit=62):
        text = _safe(value or "-")
        return text if len(text) <= limit else text[:limit - 1] + "..."

    def section(text, color=DARK):
        pdf.set_fill_color(*color)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_x(M)
        pdf.cell(W, 8, _safe("  " + text.upper()), fill=True,
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*INK)

    def draw_info_card(x, y, width, height, title, lines, accent=RED):
        pdf.set_fill_color(255, 255, 255)
        pdf.set_draw_color(*BORDER)
        pdf.rect(x, y, width, height, "DF")
        pdf.set_fill_color(*accent)
        pdf.rect(x, y, 3, height, "F")
        pdf.set_xy(x + 8, y + 5)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*accent)
        pdf.cell(width - 12, 5, _safe(title.upper()), new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(x + 8)
        pdf.set_text_color(*INK)
        pdf.set_font("Helvetica", "", 7.8)
        pdf.multi_cell(width - 14, 4.7, _safe("\n".join(lines)))

    def draw_table(rows):
        widths = [94, 20, 34, 34]
        pdf.set_fill_color(*DARK)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 7.8)
        for label, width in zip(("Descrição", "Qtd.", "Unitário", "Total"), widths):
            pdf.cell(width, 7, _safe(label), fill=True, align="L" if width == 94 else "R")
        pdf.ln()
        if not rows:
            rows = [("Nenhum serviço ou peça registrado", "-", "-", "-")]
        for index, row in enumerate(rows):
            pdf.set_fill_color(*(255, 255, 255) if index % 2 == 0 else LIGHT)
            pdf.set_text_color(*INK)
            pdf.set_font("Helvetica", "", 7.8)
            for value, width in zip(row, widths):
                pdf.cell(width, 6.5, short(value, 66 if width == 94 else 16),
                         fill=True, align="L" if width == 94 else "R")
            pdf.ln()
        pdf.set_draw_color(*BORDER)
        pdf.line(M, pdf.get_y(), M + W, pdf.get_y())

    def order_rows(order):
        rows = []
        for item in order.get("servicos") or []:
            rows.append((
                "Serviço · " + str(item.get("descricao") or "-"),
                str(item.get("quantidade") or 1),
                _brl(item.get("valorUnitario")),
                _brl(item.get("valorTotal")),
            ))
        for item in order.get("pecas") or []:
            name = item.get("descricao") or "-"
            if item.get("codigo"):
                name = f"[{item.get('codigo')}] {name}"
            rows.append((
                "Peça · " + name,
                str(item.get("quantidade") or 1),
                _brl(item.get("valorUnitario")),
                _brl(item.get("valorTotal")),
            ))
        return rows

    def draw_history(events):
        if not events:
            return
        section("Histórico da ordem", RED)
        for event in events:
            text = f"{_dt(event.get('dataMovimentacao'))}  |  {event.get('status') or 'Atualização'}"
            if event.get("usuario"):
                text += f"  |  {event.get('usuario')}"
            if event.get("observacao"):
                text += f"\n{event.get('observacao')}"
            ensure_space(13)
            y = pdf.get_y()
            pdf.set_fill_color(*RED)
            pdf.ellipse(M + 2, y + 2, 3, 3, "F")
            pdf.set_font("Helvetica", "B", 7.8)
            pdf.set_text_color(*INK)
            pdf.set_x(M + 9)
            pdf.multi_cell(W - 9, 4.2, _safe_ml(text))
            pdf.set_draw_color(*BORDER)
            pdf.line(M + 3.5, y + 5, M + 3.5, pdf.get_y() + 1)
            pdf.ln(1)

    # Faixa de identificação do documento.
    pdf.set_fill_color(*RED)
    pdf.rect(0, 0, 210, 26, "F")
    pdf.set_fill_color(*DARK)
    pdf.rect(0, 26, 210, 2, "F")
    pdf.set_xy(M, 6)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(95, 7, _safe("CONECT OFICINA"))
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(W - 95, 7, _safe(titulo.upper()), align="R")

    # Identificação da oficina.
    company_y = 36
    company_h = 34
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(*BORDER)
    pdf.rect(M, company_y, W, company_h, "DF")
    try:
        pdf.image(_os.path.join(_base, "static", "img", "logo-motoos.png"), M + 5, company_y + 7, w=27)
    except Exception:
        pass
    emp_nome = emp.get("nomeFantasia") or emp.get("razaoSocial") or "Conect Oficina"
    pdf.set_xy(M + 40, company_y + 5)
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(W - 45, 7, _safe(emp_nome))
    pdf.set_xy(M + 40, company_y + 14)
    pdf.set_font("Helvetica", "", 7.8)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(W - 47, 4.5, _safe(
        f"CNPJ: {emp.get('cnpj') or '-'}  |  Telefone: {emp.get('telefone') or '-'}  |  "
        f"E-mail: {emp.get('email') or '-'}\n"
        f"Endereço da oficina: {_endereco_txt(emp)}"))
    pdf.set_y(company_y + company_h + 7)

    # Cliente em destaque, antes dos veículos e das ordens.
    section("Cliente")
    client_y = pdf.get_y()
    draw_info_card(M, client_y, W, 31, "Dados do cliente", [
        f"{cliente.get('nome') or '-'}  |  CPF/CNPJ: {cliente.get('cpfCnpj') or '-'}",
        f"Telefone: {cliente.get('telefone') or '-'}  |  WhatsApp: {_valor_txt(cliente.get('whatsapp'))}  |  E-mail: {cliente.get('email') or '-'}",
        f"Endereço: {_endereco_txt(cliente.get('_endereco'))}",
    ], accent=RED)
    pdf.set_y(client_y + 36)

    for block in blocos:
        vehicle = block["veiculo"]
        ensure_space(35)
        vehicle_y = pdf.get_y()
        draw_info_card(M, vehicle_y, W, 28, "Veículo", [
            f"{vehicle.get('marca') or ''} {vehicle.get('modelo') or ''}".strip() or "Motocicleta",
            f"Placa: {vehicle.get('placa') or '-'}  |  Ano: {vehicle.get('anoFabricacao') or '-'}  |  Cor: {vehicle.get('cor') or '-'}",
            f"Renavam: {vehicle.get('renavam') or '-'}  |  Última quilometragem: {block.get('km_ultima') or '-'}",
        ], accent=RED)
        pdf.set_y(vehicle_y + 34)

        for order in block["oss"]:
            ensure_space(70)
            order_y = pdf.get_y()
            status = order.get("status") or "Status não informado"
            status_color = _status_cor(status)
            pdf.set_fill_color(255, 255, 255)
            pdf.set_draw_color(*BORDER)
            pdf.rect(M, order_y, W, 37, "DF")
            pdf.set_fill_color(*DARK)
            pdf.rect(M, order_y, W, 10, "F")
            pdf.set_xy(M + 6, order_y + 2.3)
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(255, 255, 255)
            pdf.cell(100, 5, _safe(f"ORDEM DE SERVIÇO  {order.get('numeroOS') or '-'}"))
            pdf.set_fill_color(*status_color)
            pdf.set_xy(M + W - 58, order_y + 1.5)
            pdf.cell(52, 7, _safe(status.upper()), fill=True, align="C")
            pdf.set_text_color(*INK)
            pdf.set_xy(M + 6, order_y + 14)
            pdf.set_font("Helvetica", "B", 7.8)
            pdf.cell(86, 5, _safe(f"Abertura: {_dt(order.get('dataAbertura'))}"))
            pdf.cell(86, 5, _safe(f"Total: {_brl(order.get('valorTotal'))}"), align="R",
                     new_x="LMARGIN", new_y="NEXT")
            pdf.set_x(M + 6)
            pdf.set_font("Helvetica", "", 7.5)
            pdf.cell(86, 5, _safe(f"Previsão: {_dt(order.get('dataPrevisaoConclusao'))}"))
            pdf.cell(86, 5, _safe(
                f"Conclusão: {_dt(order.get('dataConclusao'))}  |  Entrega: {_dt(order.get('dataEntrega'))}"),
                     align="R", new_x="LMARGIN", new_y="NEXT")
            pdf.set_x(M + 6)
            pdf.set_font("Helvetica", "B", 7.5)
            pdf.cell(W - 12, 5, _safe(
                f"Responsável: {order.get('responsavel') or '-'}  |  Quilometragem: "
                f"{order.get('kmAtual') or order.get('kmAbertura') or '-'}"),
                     new_x="LMARGIN", new_y="NEXT")
            pdf.set_y(order_y + 41)

            section("Serviços e peças", RED)
            draw_table(order_rows(order))
            pdf.ln(2)

            # Resumo financeiro visual, com o total em maior destaque.
            ensure_space(28)
            financial_y = pdf.get_y()
            pdf.set_fill_color(*LIGHT)
            pdf.set_draw_color(*BORDER)
            pdf.rect(M, financial_y, W, 24, "DF")
            pdf.set_xy(M + 6, financial_y + 4)
            pdf.set_text_color(*MUTED)
            pdf.set_font("Helvetica", "", 7.6)
            pdf.cell(34, 5, _safe(f"Peças: {_brl(order.get('valorPecas'))}"))
            pdf.cell(42, 5, _safe(f"Mão de obra: {_brl(order.get('valorMaoDeObra'))}"))
            pdf.cell(42, 5, _safe(f"Desconto: {_brl(order.get('valorDesconto'))}"))
            pdf.cell(38, 5, _safe(f"Acréscimo: {_brl(order.get('valorAcrescimo'))}"),
                     new_x="LMARGIN", new_y="NEXT")
            pdf.set_xy(M + W - 65, financial_y + 2)
            pdf.set_fill_color(*RED)
            pdf.rect(M + W - 68, financial_y, 68, 24, "F")
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("Helvetica", "B", 7.5)
            pdf.cell(62, 5, "TOTAL DA ORDEM", align="C", new_x="LMARGIN", new_y="NEXT")
            pdf.set_x(M + W - 65)
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(62, 9, _safe(_brl(order.get('valorTotal'))), align="C")
            pdf.set_y(financial_y + 29)

            if order.get("observacao") or order.get("laudoTecnico"):
                ensure_space(24)
                section("Observações técnicas", DARK)
                notes = []
                if order.get("observacao"):
                    notes.append(f"Observação: {order.get('observacao')}")
                if order.get("laudoTecnico"):
                    notes.append(f"Laudo: {order.get('laudoTecnico')}")
                pdf.set_fill_color(255, 251, 235)
                pdf.set_draw_color(253, 230, 138)
                pdf.multi_cell(W, 5, _safe_ml("\n".join(notes)), fill=True)
                pdf.ln(3)

            draw_history(order.get("historico") or [])
            pdf.ln(4)

    return bytes(pdf.output())


def _pdf_historico_servicos(emp, cliente, blocos):
    """Gera o histórico técnico, sem eventos administrativos ou pagamentos."""
    from fpdf import FPDF

    RED = (225, 29, 46)
    DARK = (20, 22, 26)
    INK = (31, 41, 55)
    MUTED = (92, 99, 112)
    LIGHT = (248, 250, 252)
    BORDER = (220, 226, 234)

    class SPDF(FPDF):
        def header(self):
            if self.page_no() == 1:
                return
            self.set_fill_color(*DARK)
            self.rect(0, 0, 210, 12, "F")
            self.set_xy(14, 2.5)
            self.set_font("Helvetica", "B", 8.5)
            self.set_text_color(255, 255, 255)
            self.cell(110, 6, "CONECT OFICINA")
            self.set_font("Helvetica", "", 7.5)
            self.cell(72, 6, "HISTORICO DE SERVICOS", align="R",
                      new_x="LMARGIN", new_y="NEXT")

        def footer(self):
            self.set_y(-14)
            self.set_draw_color(*BORDER)
            self.line(14, self.get_y(), 196, self.get_y())
            self.set_font("Helvetica", "I", 7.2)
            self.set_text_color(*MUTED)
            self.cell(0, 9, _safe(
                f"Conect Oficina  |  Histórico técnico  |  Página {self.page_no()}/{{nb}}"),
                      align="C")

    pdf = SPDF(format="A4")
    pdf.alias_nb_pages("{nb}")
    pdf.set_auto_page_break(True, 20)
    pdf.add_page()
    M, W = 14, 182

    def ensure_space(height):
        if pdf.get_y() + height > 270:
            pdf.add_page()
            pdf.set_y(19)

    def date_only(value):
        text = _dt(value)
        return text.split(" ", 1)[0] if text != "-" else "-"

    def section(text, color=DARK):
        pdf.set_fill_color(*color)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_x(M)
        pdf.cell(W, 8, _safe("  " + text.upper()), fill=True,
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*INK)

    def table(rows):
        widths = [25, 105, 22, 30]
        pdf.set_fill_color(*DARK)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 7.8)
        for label, width in zip(("Data", "Serviço ou peça", "Qtd.", "Km"), widths):
            pdf.cell(width, 7, _safe(label), fill=True, align="L" if width == 105 else "R")
        pdf.ln()
        rows = rows or [("-", "Nenhum serviço ou peça registrado", "-", "-")]
        for index, row in enumerate(rows):
            pdf.set_fill_color(*(255, 255, 255) if index % 2 == 0 else LIGHT)
            pdf.set_text_color(*INK)
            pdf.set_font("Helvetica", "", 7.8)
            for value, width in zip(row, widths):
                text = _safe(value or "-")
                if width == 105 and len(text) > 72:
                    text = text[:71] + "..."
                pdf.cell(width, 6.5, text, fill=True, align="L" if width == 105 else "R")
            pdf.ln()
        pdf.set_draw_color(*BORDER)
        pdf.line(M, pdf.get_y(), M + W, pdf.get_y())

    # Cabeçalho do relatório técnico.
    pdf.set_fill_color(*RED)
    pdf.rect(0, 0, 210, 26, "F")
    pdf.set_fill_color(*DARK)
    pdf.rect(0, 26, 210, 2, "F")
    pdf.set_xy(M, 6)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(95, 7, "CONECT OFICINA")
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(W - 95, 7, "HISTORICO DE SERVICOS", align="R")

    company_y = 36
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(*BORDER)
    pdf.rect(M, company_y, W, 34, "DF")
    try:
        pdf.image(_os.path.join(_base, "static", "img", "logo-motoos.png"), M + 5, company_y + 7, w=27)
    except Exception:
        pass
    emp_nome = emp.get("nomeFantasia") or emp.get("razaoSocial") or "Conect Oficina"
    pdf.set_xy(M + 40, company_y + 5)
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(W - 45, 7, _safe(emp_nome))
    pdf.set_xy(M + 40, company_y + 14)
    pdf.set_font("Helvetica", "", 7.8)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(W - 47, 4.5, _safe(
        f"CNPJ: {emp.get('cnpj') or '-'}  |  Telefone: {emp.get('telefone') or '-'}  |  "
        f"E-mail: {emp.get('email') or '-'}\n"
        f"Endereço da oficina: {_endereco_txt(emp)}"))
    pdf.set_y(company_y + 41)

    section("Cliente")
    client_y = pdf.get_y()
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(*BORDER)
    pdf.rect(M, client_y, W, 27, "DF")
    pdf.set_fill_color(*RED)
    pdf.rect(M, client_y, 3, 27, "F")
    pdf.set_xy(M + 8, client_y + 5)
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.multi_cell(W - 14, 4.8, _safe(
        f"{cliente.get('nome') or '-'}  |  CPF/CNPJ: {cliente.get('cpfCnpj') or '-'}  |  "
        f"Telefone: {cliente.get('telefone') or '-'}\n"
        f"Endereço: {_endereco_txt(cliente.get('_endereco'))}"))
    pdf.set_y(client_y + 33)

    for block in blocos:
        vehicle = block["veiculo"]
        ensure_space(35)
        section("Veículo", RED)
        vehicle_y = pdf.get_y()
        pdf.set_fill_color(255, 247, 248)
        pdf.set_draw_color(245, 198, 204)
        pdf.rect(M, vehicle_y, W, 23, "DF")
        pdf.set_xy(M + 8, vehicle_y + 5)
        pdf.set_text_color(*INK)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(W - 16, 5, _safe(
            f"{vehicle.get('marca') or ''} {vehicle.get('modelo') or 'Motocicleta'}".strip()),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(M + 8)
        pdf.set_font("Helvetica", "", 7.8)
        pdf.cell(W - 16, 5, _safe(
            f"Placa: {vehicle.get('placa') or '-'}  |  Ano: {vehicle.get('anoFabricacao') or '-'}  |  "
            f"Cor: {vehicle.get('cor') or '-'}  |  Km atual: {block.get('km_ultima') or '-'}"),
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_y(vehicle_y + 29)

        for order in block["oss"]:
            rows = []
            technical_date = order.get("dataConclusao") or order.get("dataAbertura")
            for item in order.get("servicos") or []:
                rows.append((
                    date_only(item.get("dataExecucao") or technical_date),
                    "Serviço · " + str(item.get("descricao") or "-"),
                    str(item.get("quantidade") or 1),
                    str(order.get("kmAtual") or order.get("kmAbertura") or "-"),
                ))
            for item in order.get("pecas") or []:
                name = item.get("descricao") or "-"
                if item.get("codigo"):
                    name = f"[{item.get('codigo')}] {name}"
                rows.append((
                    date_only(technical_date), "Peça · " + name,
                    str(item.get("quantidade") or 1),
                    str(order.get("kmAtual") or order.get("kmAbertura") or "-"),
                ))
            ensure_space(48)
            pdf.set_fill_color(*DARK)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("Helvetica", "B", 8.5)
            pdf.cell(W, 8, _safe(
                f"  OS {order.get('numeroOS') or '-'}  |  Serviço realizado em {date_only(technical_date)}"),
                     fill=True, new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(*INK)
            pdf.set_y(pdf.get_y() + 2)
            table(rows)
            if order.get("observacao") or order.get("laudoTecnico"):
                pdf.ln(2)
                notes = []
                if order.get("observacao"):
                    notes.append(f"Observação: {order.get('observacao')}")
                if order.get("laudoTecnico"):
                    notes.append(f"Laudo: {order.get('laudoTecnico')}")
                pdf.set_fill_color(255, 251, 235)
                pdf.set_draw_color(253, 230, 138)
                pdf.set_font("Helvetica", "", 7.8)
                pdf.multi_cell(W, 4.5, _safe_ml("\n".join(notes)), fill=True)
            pdf.ln(6)

    return bytes(pdf.output())


@app.get("/portal/relatorios/manutencao/<int:oid>/pdf")
@login_cliente_required
def portal_manutencao_pdf(oid):
    con = db()
    try:
        with con.cursor() as cur:
            c, _, _ = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            cur.execute("SELECT * FROM tb_empresa WHERE ativo=1 ORDER BY idEmpresa LIMIT 1")
            emp = cur.fetchone() or {}
            cur.execute(
                "SELECT o.*, v.placa, v.marca, v.modelo, s.descricao AS status"
                " FROM tb_ordem_servico o LEFT JOIN tb_veiculo v ON v.idVeiculo=o.idVeiculo"
                " LEFT JOIN tb_status_os s ON s.idStatus=o.idStatus"
                " WHERE o.idOrdemServico=%s AND o.idCliente=%s LIMIT 1",
                (oid, session["idCliente"]))
            o = cur.fetchone()
            if not o:
                flash("Manutenção não encontrada.", "error")
                return redirect(url_for("portal_relatorios"))
            cur.execute(
                "SELECT sv.descricao, os.quantidade FROM tb_os_servico os"
                " JOIN tb_servico sv ON sv.idServico=os.idServico"
                " WHERE os.idOrdemServico=%s", (oid,))
            o["servicos"] = cur.fetchall()
            cur.execute(
                "SELECT p.descricao, op.quantidade, op.condicaoPeca FROM tb_os_peca op"
                " JOIN tb_peca p ON p.idPeca=op.idPeca WHERE op.idOrdemServico=%s", (oid,))
            o["pecas"] = cur.fetchall()
            v = {"marca": o.get("marca"), "modelo": o.get("modelo"),
                 "placa": o.get("placa")}
            blocos = [{"veiculo": v, "oss": [o],
                       "km_ultima": o.get("kmAtual") or o.get("kmAbertura")}]
    finally:
        con.close()
    data = _pdf_historico(emp, c, blocos, f"Manutenção {o.get('numeroOS')}")
    resp = make_response(data)
    resp.headers["Content-Type"] = "application/pdf"
    resp.headers["Content-Disposition"] = (
        f"inline; filename=manutencao-{o.get('numeroOS') or oid}.pdf")
    return resp


@app.get("/portal/relatorios/completo/pdf")
@login_cliente_required
def portal_relatorio_completo_pdf():
    sel = (request.args.get("veiculo") or "todos").strip()
    con = db()
    try:
        with con.cursor() as cur:
            c, _, _ = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            emp, _, sel, blocos = _portal_blocos_manutencao(
                cur, session["idCliente"], sel)
    finally:
        con.close()
    data = _pdf_historico(emp, c, blocos, "Histórico completo de manutenções")
    resp = make_response(data)
    resp.headers["Content-Type"] = "application/pdf"
    resp.headers["Content-Disposition"] = "inline; filename=historico-manutencoes.pdf"
    return resp


@app.get("/portal/relatorios/servicos/pdf")
@login_cliente_required
def portal_relatorio_servicos_pdf():
    """PDF técnico: serviços, peças, datas de execução e quilometragem."""
    sel = (request.args.get("veiculo") or "todos").strip()
    con = db()
    try:
        with con.cursor() as cur:
            c, _, _ = _portal_cliente_base(cur)
            if not c:
                return redirect(url_for("portal_login"))
            emp, _, sel, blocos = _portal_blocos_manutencao(
                cur, session["idCliente"], sel)
    finally:
        con.close()
    data = _pdf_historico_servicos(emp, c, blocos)
    resp = make_response(data)
    resp.headers["Content-Type"] = "application/pdf"
    resp.headers["Content-Disposition"] = "inline; filename=historico-servicos.pdf"
    return resp




@app.get("/portal/sair")
def portal_sair():
    if session.get("idCliente"):
        _registrar_acesso(session.get("idCliente"), "", "web", True, "Logout")
    session.clear()
    flash("Você saiu do portal.", "success")
    return redirect(url_for("portal_login"))


# ---------- LOGS ----------
def _parse_ua(ua):
    """Extrai dispositivo/sistema/navegador do User-Agent (sem dependências)."""
    l = (ua or "").lower()
    if "android" in l:
        sistema = "Android"
    elif "iphone" in l or "ipad" in l:
        sistema = "iOS"
    elif "windows" in l:
        sistema = "Windows"
    elif "mac os" in l or "macintosh" in l:
        sistema = "macOS"
    elif "linux" in l:
        sistema = "Linux"
    else:
        sistema = "Desconhecido"
    if "edg" in l:
        nav = "Edge"
    elif "opr" in l or "opera" in l:
        nav = "Opera"
    elif "chrome" in l:
        nav = "Chrome"
    elif "firefox" in l:
        nav = "Firefox"
    elif "safari" in l:
        nav = "Safari"
    else:
        nav = "Outro"
    if "mobile" in l or "android" in l or "iphone" in l:
        disp = "Celular"
    elif "tablet" in l or "ipad" in l:
        disp = "Tablet"
    else:
        disp = "Computador"
    return {"dispositivo": disp, "sistema": sistema, "navegador": nav}


def _dt_log(v):
    if not v:
        return "-"
    if isinstance(v, str):
        return v[:19].replace("T", " ")
    try:
        return v.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return str(v)


@app.get("/logs/usuarios")
@login_required
def logs_usuarios():
    return render_template("views/logs/logs_usuarios.html",
                           page_title="Logs de usuários", active="logs_usuarios",
                           crumbs=[("Logs", None), ("Usuários", None)])


@app.get("/api/logs/usuarios")
@login_required
def api_logs_usuarios():
    """JSON dos acessos de usuários: quem, IP, dispositivo, sistema, quando."""
    t0 = datetime.now()
    q = (request.args.get("q") or "").strip()
    ip = (request.args.get("ip") or "").strip()
    status = (request.args.get("status") or "").strip()
    di = (request.args.get("data_ini") or "").strip()
    df = (request.args.get("data_fim") or "").strip()
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page") or 20)
    except (TypeError, ValueError):
        per_page = 20
    per_page = min(max(per_page, 5), 100)
    where, params = [], []
    if q:
        where.append("(u.nome LIKE %s OR u.login LIKE %s)")
        params += [f"%{q}%", f"%{q}%"]
    if ip:
        where.append("s.ipAddress LIKE %s")
        params.append(f"%{ip}%")
    if status == "ativa":
        where.append("s.ativa = 1")
    elif status == "encerrada":
        where.append("(s.ativa = 0 OR s.ativa IS NULL)")
    if di:
        where.append("s.dataLogin >= %s")
        params.append(di + " 00:00:00")
    if df:
        where.append("s.dataLogin <= %s")
        params.append(df + " 23:59:59")
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    base = (" FROM tb_usuario_sessao s JOIN tb_usuario u ON u.idUsuario=s.idUsuario" + clause)
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS c" + base, params)
            total = (cur.fetchone() or {}).get("c", 0) or 0
            cur.execute(
                "SELECT s.idSessao, s.ipAddress, s.userAgent, s.dataLogin,"
                " s.dataUltimoAcesso, s.dataLogout, s.ativa,"
                " u.nome AS usuario, u.login" + base +
                " ORDER BY s.dataLogin DESC LIMIT %s OFFSET %s",
                tuple(params) + (per_page, (page - 1) * per_page))
            rows = cur.fetchall()
    finally:
        con.close()
    items = []
    for r in rows:
        info = _parse_ua(r.get("userAgent"))
        items.append({
            "usuario": r.get("usuario"), "login": r.get("login"),
            "ip": r.get("ipAddress") or "-",
            "dispositivo": info["dispositivo"], "sistema": info["sistema"],
            "navegador": info["navegador"],
            "login_em": _dt_log(r.get("dataLogin")),
            "ultimo_acesso": _dt_log(r.get("dataUltimoAcesso")),
            "logout_em": _dt_log(r.get("dataLogout")),
            "status": "ATIVA" if int(r.get("ativa") or 0) == 1 else "ENCERRADA",
        })
    pages = max((total + per_page - 1) // per_page, 1)
    resp = make_response(jsonify({
        "ok": True, "page": page, "per_page": per_page,
        "total": total, "pages": pages,
        "ms": int((datetime.now() - t0).total_seconds() * 1000),
        "logs": items,
    }))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/logs/clientes")
@login_required
def logs_clientes():
    return render_template("views/logs/logs_clientes.html",
                           page_title="Logs de clientes", active="logs_clientes",
                           crumbs=[("Logs", None), ("Clientes", None)])


@app.get("/api/logs/clientes")
@login_required
def api_logs_clientes():
    """JSON dos clientes cadastrados: dados, quem cadastrou e quando."""
    t0 = datetime.now()
    q = (request.args.get("q") or "").strip()
    ativo = (request.args.get("ativo") or "").strip()
    di = (request.args.get("data_ini") or "").strip()
    df = (request.args.get("data_fim") or "").strip()
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page") or 20)
    except (TypeError, ValueError):
        per_page = 20
    per_page = min(max(per_page, 5), 100)
    where, params = [], []
    if q:
        like = f"%{q}%"
        where.append("(c.nome LIKE %s OR c.email LIKE %s OR c.telefone LIKE %s"
                     " OR c.cpfCnpj LIKE %s)")
        params += [like, like, like, like]
    if ativo == "1":
        where.append("c.ativo = 1")
    elif ativo == "0":
        where.append("(c.ativo = 0 OR c.ativo IS NULL)")
    if di:
        where.append("c.createdAt >= %s")
        params.append(di + " 00:00:00")
    if df:
        where.append("c.createdAt <= %s")
        params.append(df + " 23:59:59")
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    base = (" FROM tb_cliente c LEFT JOIN tb_usuario u ON u.idUsuario=c.criadoPor" + clause)
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS c" + base, params)
            total = (cur.fetchone() or {}).get("c", 0) or 0
            cur.execute(
                "SELECT c.idCliente, c.nome, c.cpfCnpj, c.email, c.telefone,"
                " c.ativo, c.createdAt, c.updatedAt, u.nome AS criadoPor" + base +
                " ORDER BY c.createdAt DESC LIMIT %s OFFSET %s",
                tuple(params) + (per_page, (page - 1) * per_page))
            rows = cur.fetchall()
    finally:
        con.close()
    items = [{
        "id": r.get("idCliente"),
        "nome": r.get("nome") or "-",
        "cpf": r.get("cpfCnpj") or "-",
        "email": r.get("email") or "-",
        "telefone": r.get("telefone") or "-",
        "cadastrado_em": _dt_log(r.get("createdAt")),
        "atualizado_em": _dt_log(r.get("updatedAt")),
        "cadastrado_por": r.get("criadoPor") or "-",
        "ativo": "ATIVO" if int(r.get("ativo") or 0) == 1 else "INATIVO",
    } for r in rows]
    pages = max((total + per_page - 1) // per_page, 1)
    resp = make_response(jsonify({
        "ok": True, "page": page, "per_page": per_page,
        "total": total, "pages": pages,
        "ms": int((datetime.now() - t0).total_seconds() * 1000),
        "clientes": items,
    }))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/api/logs/clientes/historico")
@login_required
def api_logs_clientes_historico():
    """JSON do histórico de alterações de clientes: quem, ação, quando, IP."""
    t0 = datetime.now()
    q = (request.args.get("q") or "").strip()
    acao = (request.args.get("acao") or "").strip().upper()
    di = (request.args.get("data_ini") or "").strip()
    df = (request.args.get("data_fim") or "").strip()
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page") or 20)
    except (TypeError, ValueError):
        per_page = 20
    per_page = min(max(per_page, 5), 100)
    where, params = ["h.tabela = 'tb_cliente'"], []
    if q:
        where.append("(h.descricao LIKE %s OR h.usuario LIKE %s OR c.nome LIKE %s)")
        params += [f"%{q}%", f"%{q}%", f"%{q}%"]
    if acao in ("INSERT", "UPDATE", "DELETE"):
        where.append("h.acao = %s")
        params.append(acao)
    if di:
        where.append("h.dataAtividade >= %s")
        params.append(di + " 00:00:00")
    if df:
        where.append("h.dataAtividade <= %s")
        params.append(df + " 23:59:59")
    clause = " WHERE " + " AND ".join(where)
    base = (" FROM vw_historico_atividades h"
            " LEFT JOIN tb_cliente c ON c.idCliente=h.registroId" + clause)
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS c" + base, params)
            total = (cur.fetchone() or {}).get("c", 0) or 0
            cur.execute(
                "SELECT h.dataAtividade, h.usuario, h.login, h.acao, h.descricao,"
                " h.ipAddress, h.registroId, c.nome AS cliente" + base +
                " ORDER BY h.dataAtividade DESC LIMIT %s OFFSET %s",
                tuple(params) + (per_page, (page - 1) * per_page))
            rows = cur.fetchall()
    finally:
        con.close()
    items = []
    for r in rows:
        nome_cli = r.get("cliente")
        if not nome_cli:
            # Registro pode ter sido excluído: extrai o nome da descrição ("...: Nome")
            desc = r.get("descricao") or ""
            nome_cli = desc.split(":", 1)[1].strip() + " (removido)" if ":" in desc else (
                "#" + str(r.get("registroId") or "-"))
        items.append({
            "data": _dt_log(r.get("dataAtividade")),
            "usuario": r.get("usuario") or "-", "login": r.get("login") or "-",
            "acao": r.get("acao") or "-",
            "cliente": nome_cli,
            "descricao": r.get("descricao") or "-",
            "ip": r.get("ipAddress") or "-",
        })
    pages = max((total + per_page - 1) // per_page, 1)
    resp = make_response(jsonify({
        "ok": True, "page": page, "per_page": per_page,
        "total": total, "pages": pages,
        "ms": int((datetime.now() - t0).total_seconds() * 1000),
        "logs": items,
    }))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/api/logs/clientes/acessos")
@login_required
def api_logs_clientes_acessos():
    """JSON dos acessos ao portal: quem, CPF, canal, dispositivo, quando."""
    t0 = datetime.now()
    q = (request.args.get("q") or "").strip()
    canal = (request.args.get("canal") or "").strip()
    ok = (request.args.get("ok") or "").strip()
    di = (request.args.get("data_ini") or "").strip()
    df = (request.args.get("data_fim") or "").strip()
    try:
        page = max(int(request.args.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page") or 20)
    except (TypeError, ValueError):
        per_page = 20
    per_page = min(max(per_page, 5), 100)
    where, params = [], []
    if q:
        like = f"%{q}%"
        where.append("(c.nome LIKE %s OR a.cpfInformado LIKE %s)")
        params += [like, like]
    if canal in ("web", "telegram"):
        where.append("a.canal = %s")
        params.append(canal)
    if ok == "1":
        where.append("a.sucesso = 1")
    elif ok == "0":
        where.append("a.sucesso = 0")
    if di:
        where.append("a.dataAcesso >= %s")
        params.append(di + " 00:00:00")
    if df:
        where.append("a.dataAcesso <= %s")
        params.append(df + " 23:59:59")
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    base = (" FROM tb_cliente_acesso a LEFT JOIN tb_cliente c ON c.idCliente=a.idCliente"
            + clause)
    con = db()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS c" + base, params)
            total = (cur.fetchone() or {}).get("c", 0) or 0
            cur.execute(
                "SELECT a.dataAcesso, a.cpfInformado, a.canal, a.sucesso,"
                " a.motivoFalha, a.ipAddress, a.userAgent,"
                " c.nome AS cliente, c.cpfCnpj" + base +
                " ORDER BY a.dataAcesso DESC LIMIT %s OFFSET %s",
                tuple(params) + (per_page, (page - 1) * per_page))
            rows = cur.fetchall()
    finally:
        con.close()
    items = []
    for r in rows:
        info = _parse_ua(r.get("userAgent"))
        items.append({
            "data": _dt_log(r.get("dataAcesso")),
            "cliente": r.get("cliente") or "-",
            "cpf": r.get("cpfCnpj") or r.get("cpfInformado") or "-",
            "canal": (r.get("canal") or "web").upper(),
            "ok": "SUCESSO" if int(r.get("sucesso") or 0) == 1 else "FALHA",
            "motivo": r.get("motivoFalha") or "-",
            "ip": r.get("ipAddress") or "-",
            "dispositivo": info["dispositivo"],
            "sistema": info["sistema"],
            "navegador": info["navegador"],
        })
    pages = max((total + per_page - 1) // per_page, 1)
    resp = make_response(jsonify({
        "ok": True, "page": page, "per_page": per_page,
        "total": total, "pages": pages,
        "ms": int((datetime.now() - t0).total_seconds() * 1000),
        "acessos": items,
    }))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/logout")
def logout():
    tok = session.get("tokenSessao")
    if tok:
        try:
            con = db()
            with con.cursor() as cur:
                cur.execute(
                    "UPDATE tb_usuario_sessao SET ativa=0, dataLogout=NOW()"
                    " WHERE tokenSessao=%s", (tok,))
            con.close()
        except Exception:
            pass
    session.clear()
    flash("Sessão encerrada com sucesso.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
