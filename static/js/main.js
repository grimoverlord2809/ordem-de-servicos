// Conect Oficina — interações
document.addEventListener("DOMContentLoaded", () => {
  // Catálogo de marcas e modelos de motocicletas.
  const motoForm = document.querySelector("[data-motos-catalog]");
  if (motoForm) {
    const brandInput = document.getElementById("marca");
    const modelInput = document.getElementById("modelo");
    const yearInput = document.getElementById("anoFabricacao");
    const fuelInput = document.getElementById("combustivel");
    const brandsList = document.getElementById("marcas-motos");
    const modelsList = document.getElementById("modelos-motos");
    const status = document.getElementById("moto-catalog-status");
    let brands = [];

    const normalize = (value) => (value || "").trim().toLocaleLowerCase("pt-BR");
    const brandData = () => brands.find((item) => normalize(item.marca) === normalize(brandInput.value));
    const modelData = () => {
      const brand = brandData();
      return brand?.modelos?.find((item) => normalize(item.modelo) === normalize(modelInput.value));
    };

    const showModels = () => {
      const brand = brandData();
      modelsList.replaceChildren();
      (brand?.modelos || []).forEach((item) => {
        modelsList.appendChild(new Option(item.modelo));
      });
    };

    const fuelValue = (fuel) => {
      const value = normalize(fuel);
      if (value.includes("flex")) return "Flex";
      if (value.includes("etanol")) return "Etanol";
      if (value.includes("diesel")) return "Diesel";
      if (value.includes("eletr")) return "Eletrico";
      return "Gasolina";
    };

    const showModelDetails = () => {
      const item = modelData();
      const brand = brandData();
      if (!item) {
        yearInput.min = "2000";
        yearInput.max = "2026";
        status.textContent = brand ? "Escolha um modelo da marca ou informe outro manualmente." : "Selecione uma marca para consultar os modelos.";
        return;
      }

      yearInput.min = String(item.ano_inicio_producao || 2000);
      yearInput.max = String(item.ano_fim_producao || 2026);
      if (item.combustivel && fuelInput) fuelInput.value = fuelValue(item.combustivel);

      const motor = item.motor || {};
      const cilindrada = motor.cilindrada ? `${motor.cilindrada} cm³` : "cilindrada não informada";
      const combustivel = item.combustivel || "combustível não informado";
      status.textContent = `${cilindrada} • ${combustivel} • ${item.ano_inicio_producao || 2000}-${item.ano_fim_producao || 2026}`;
    };

    fetch(motoForm.dataset.motosCatalog)
      .then((response) => {
        if (!response.ok) throw new Error("Falha ao carregar o catálogo");
        return response.json();
      })
      .then((data) => {
        brands = data.marcas || [];
        brandsList.replaceChildren();
        brands.forEach((item) => brandsList.appendChild(new Option(item.marca)));
        showModels();
        showModelDetails();
      })
      .catch(() => {
        status.textContent = "Não foi possível carregar o catálogo. Você pode informar marca e modelo manualmente.";
        status.classList.add("is-error");
      });

    brandInput.addEventListener("input", () => {
      showModels();
      showModelDetails();
    });
    modelInput.addEventListener("input", showModelDetails);
  }

  // mostrar / ocultar senha (login)
  const eye = document.getElementById("togglePass");
  const pwd = document.getElementById("senha");
  const eyeUse = document.getElementById("eyeUse");
  if (eye && pwd) {
    eye.addEventListener("click", () => {
      const show = pwd.type === "password";
      pwd.type = show ? "text" : "password";
      if (eyeUse) {
        const base = eyeUse.getAttribute("href").split("#")[0];
        eyeUse.setAttribute("href", base + (show ? "#i-eye" : "#i-eye-off"));
      }
    });
  }
  // filtro rápido da tabela de usuários
  const q = document.getElementById("buscaLocal");
  if (q) {
    q.addEventListener("input", () => {
      const t = q.value.toLowerCase();
      document.querySelectorAll("#tblUsuarios tbody tr").forEach((tr) => {
        tr.style.display = tr.innerText.toLowerCase().includes(t) ? "" : "none";
      });
    });
  }

  const userMenu = document.querySelector(".user-menu");
  const userMenuToggle = userMenu?.querySelector(".user-menu-toggle");
  if (userMenu && userMenuToggle) {
    const closeUserMenu = () => {
      userMenu.classList.remove("is-open");
      userMenuToggle.setAttribute("aria-expanded", "false");
    };

    userMenuToggle.addEventListener("click", () => {
      const isOpen = userMenu.classList.toggle("is-open");
      userMenuToggle.setAttribute("aria-expanded", String(isOpen));
    });

    document.addEventListener("click", (event) => {
      if (!userMenu.contains(event.target)) closeUserMenu();
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeUserMenu();
        userMenuToggle.focus();
      }
    });
  }

  const adminSidebar = document.getElementById("sidebar");
  const adminSidebarToggle = document.getElementById("sidebarToggle");
  if (adminSidebar && adminSidebarToggle) {
    const mobileSidebar = () => window.matchMedia("(max-width: 1024px)").matches;
    const setAdminSidebar = (fixedOpen) => {
      const collapsed = !fixedOpen && !mobileSidebar();
      document.body.classList.toggle("sidebar-collapsed", collapsed);
      document.body.classList.toggle("sidebar-fixed-open", fixedOpen && !mobileSidebar());
      adminSidebar.classList.toggle("is-collapsed", collapsed);
      adminSidebar.classList.toggle("is-fixed-open", fixedOpen && !mobileSidebar());
      adminSidebarToggle.setAttribute("aria-pressed", String(fixedOpen));
      adminSidebarToggle.setAttribute("aria-label", fixedOpen ? "Recolher menu" : "Fixar menu aberto");
      adminSidebarToggle.setAttribute("title", fixedOpen ? "Recolher menu" : "Fixar menu aberto");
    };

    let fixedOpen = localStorage.getItem("adminSidebarFixed") === "1";
    setAdminSidebar(fixedOpen);
    adminSidebarToggle.addEventListener("click", () => {
      fixedOpen = !fixedOpen;
      localStorage.setItem("adminSidebarFixed", fixedOpen ? "1" : "0");
      adminSidebar.classList.remove("is-hover-open");
      setAdminSidebar(fixedOpen);
    });
    adminSidebar.addEventListener("mouseenter", () => {
      if (!fixedOpen && !mobileSidebar()) adminSidebar.classList.add("is-hover-open");
    });
    adminSidebar.addEventListener("mouseleave", () => {
      adminSidebar.classList.remove("is-hover-open");
    });
    window.addEventListener("resize", () => setAdminSidebar(fixedOpen));
  }

  const portalSidebar = document.getElementById("portal-sidebar");
  const portalMenuToggle = document.querySelector(".portal-menu-toggle");
  const portalMenuClose = document.querySelector(".portal-menu-close");
  const portalMenuScrim = document.querySelector("[data-portal-scrim]");
  if (portalSidebar && portalMenuToggle && portalMenuClose && portalMenuScrim) {
    const setPortalMenu = (isOpen) => {
      portalSidebar.classList.toggle("is-open", isOpen);
      portalMenuScrim.classList.toggle("is-visible", isOpen);
      portalMenuToggle.setAttribute("aria-expanded", String(isOpen));
      portalMenuClose.setAttribute("aria-expanded", String(isOpen));
      document.body.classList.toggle("portal-menu-open", isOpen);
    };

    portalMenuToggle.addEventListener("click", () => setPortalMenu(true));
    portalMenuClose.addEventListener("click", () => setPortalMenu(false));
    portalMenuScrim.addEventListener("click", () => setPortalMenu(false));
    portalSidebar.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setPortalMenu(false));
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") setPortalMenu(false);
    });
  }

  const osPage = document.querySelector("[data-os-api]");
  if (osPage) {
    const apiUrl = osPage.dataset.osApi;
    const sprite = osPage.dataset.osSprite;
    const filterForm = document.getElementById("os-filters");
    const tableBody = document.getElementById("os-table-body");
    const cardsBody = document.getElementById("os-cards-body");
    const pagination = document.getElementById("os-pagination");
    const resultCount = document.getElementById("os-result-count");
    const pageSummary = document.getElementById("os-page-summary");
    const clearFilters = document.getElementById("os-clear-filters");
    let debounceTimer;
    let controller;
    let currentPage = 1;

    const escapeHtml = (value) => String(value ?? "")
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
    const icon = (name) => `<svg class="ic ic-sm"><use href="${sprite}#i-${name}"/></svg>`;
    const statusLabel = (value) => String(value || "Sem status")
      .replaceAll("Aprovacao", "Aprovação").replaceAll("Execucao", "Execução")
      .replaceAll("Peca", "Peça").replaceAll("Concluida", "Concluída");
    const paymentState = (item) => {
      const total = Number(item.valorTotalNumero || 0);
      const paid = Number(item.pago || 0);
      if (total > 0 && paid >= total) return ["Pago", "is-paid"];
      if (paid > 0) return ["Parcial", "is-partial"];
      return ["Pendente", ""];
    };
    const vehicleLabel = (item) => `${item.marca || ""} ${item.modelo || ""}`.trim() || "Moto não informada";
    const emptyRow = '<tr><td colspan="10" class="os-empty">Nenhuma ordem encontrada com os filtros selecionados.</td></tr>';

    function renderTable(items) {
      if (!items.length) {
        tableBody.innerHTML = emptyRow;
        cardsBody.innerHTML = '<div class="os-empty">Nenhuma ordem encontrada com os filtros selecionados.</div>';
        return;
      }
      tableBody.innerHTML = items.map((item) => {
        const [payment, paymentClass] = paymentState(item);
        const status = escapeHtml(statusLabel(item.status));
        const color = escapeHtml(item.status_cor || "#6b7280");
        return `<tr>
          <td><strong>${escapeHtml(item.numeroOS)}</strong><small class="os-row-meta">#${item.idOrdemServico}</small></td>
          <td class="nowrap">${escapeHtml(item.dataAbertura)}</td>
          <td><strong>${escapeHtml(item.cliente)}</strong><small class="os-row-meta">${escapeHtml(item.telefone || "Sem telefone")}</small></td>
          <td><strong>${escapeHtml(vehicleLabel(item))}</strong><small class="os-row-meta">${escapeHtml(item.placa || "Sem placa")}</small></td>
          <td class="os-service-cell">${escapeHtml(item.servicos || "Sem serviço registrado")}</td>
          <td>${escapeHtml(item.tecnico || "Não definido")}</td>
          <td><span class="os-status" style="--status-color: ${color}">${status}</span></td>
          <td class="nowrap"><strong>${escapeHtml(item.valorTotal)}</strong></td>
          <td><span class="os-payment ${paymentClass}">${payment}</span></td>
          <td><div class="tbl-actions"><a class="icon-btn" title="Ver detalhes da OS" href="${escapeHtml(item.detail_url)}">${icon("eye")}</a><a class="icon-btn" title="Abrir PDF da OS" href="${escapeHtml(item.pdf_url)}" target="_blank">${icon("doc")}</a><a class="icon-btn" title="Ver cliente" href="${escapeHtml(item.client_url)}">${icon("user")}</a></div></td>
        </tr>`;
      }).join("");

      cardsBody.innerHTML = items.map((item) => {
        const [payment] = paymentState(item);
        const status = escapeHtml(statusLabel(item.status));
        const color = escapeHtml(item.status_cor || "#6b7280");
        return `<article class="os-mobile-card">
          <div class="os-mobile-card-top"><strong>${escapeHtml(item.numeroOS)}</strong><span class="os-status" style="--status-color: ${color}">${status}</span></div>
          <h3>${escapeHtml(item.cliente)}</h3><p>${escapeHtml(vehicleLabel(item))} · ${escapeHtml(item.placa || "Sem placa")}</p>
          <p class="os-mobile-service"><strong>Serviço:</strong> ${escapeHtml(item.servicos || "Sem serviço registrado")}</p>
          <div class="os-mobile-card-grid"><span><small>Data</small>${escapeHtml(item.dataAbertura)}</span><span><small>Total</small>${escapeHtml(item.valorTotal)}</span><span><small>Técnico</small>${escapeHtml(item.tecnico || "Não definido")}</span><span><small>Pagamento</small>${payment}</span></div>
          <div class="os-mobile-card-actions"><a class="btn-ghost" href="${escapeHtml(item.client_url)}">Cliente</a><a class="btn" href="${escapeHtml(item.detail_url)}">Ver OS</a></div>
        </article>`;
      }).join("");
    }

    function renderStatusCounts(counts, total) {
      const totalCount = document.getElementById("os-stat-total-count");
      if (totalCount) totalCount.textContent = total;
      counts.forEach((item) => {
        const count = document.querySelector(`[data-os-status-count="${item.idStatus}"]`);
        if (count) count.textContent = item.total;
      });
    }

    function renderPagination(data) {
      const previous = data.page > 1
        ? `<button class="btn-ghost" type="button" data-os-page="${data.page - 1}">← Anterior</button>`
        : '<span class="os-page-disabled">← Anterior</span>';
      const next = data.page < data.pages
        ? `<button class="btn-ghost" type="button" data-os-page="${data.page + 1}">Próxima →</button>`
        : '<span class="os-page-disabled">Próxima →</span>';
      const pages = [];
      const addPage = (page) => pages.push(
        `<button class="os-page-number${page === data.page ? ' is-current' : ''}" type="button" data-os-page="${page}" aria-label="Ir para a página ${page}"${page === data.page ? ' aria-current="page"' : ''}>${page}</button>`
      );
      if (data.pages <= 7) {
        for (let page = 1; page <= data.pages; page += 1) addPage(page);
      } else {
        addPage(1);
        const start = Math.max(2, Math.min(data.page - 1, data.pages - 4));
        const end = Math.min(data.pages - 1, Math.max(data.page + 1, 5));
        if (start > 2) pages.push('<span class="os-page-ellipsis">…</span>');
        for (let page = start; page <= end; page += 1) addPage(page);
        if (end < data.pages - 1) pages.push('<span class="os-page-ellipsis">…</span>');
        addPage(data.pages);
      }
      pagination.innerHTML = `${previous}<div class="os-page-numbers">${pages.join('')}</div>${next}`;
      pagination.querySelectorAll("[data-os-page]").forEach((button) => {
        button.addEventListener("click", () => loadOrders(Number(button.dataset.osPage)));
      });
    }

    async function loadOrders(page = 1) {
      currentPage = page;
      const params = new URLSearchParams(new FormData(filterForm));
      params.set("page", String(page));
      params.set("per_page", "10");
      if (controller) controller.abort();
      controller = new AbortController();
      osPage.classList.add("is-loading");
      try {
        const response = await fetch(`${apiUrl}?${params}`, { headers: { Accept: "application/json" }, signal: controller.signal });
        if (!response.ok) throw new Error("Falha ao carregar ordens");
        const data = await response.json();
        renderTable(data.items || []);
        renderStatusCounts(data.status_counts || [], data.total || 0);
        resultCount.textContent = `${data.total || 0} resultado${data.total === 1 ? "" : "s"}`;
        pageSummary.textContent = `Página ${data.page} de ${data.pages} · ${data.per_page} registros por página`;
        renderPagination(data);
        document.querySelectorAll(".os-status-filter").forEach((button) => {
          button.classList.toggle("is-selected", String(button.dataset.osStatus) === (filterForm.elements.status.value || ""));
        });
        const cleanUrl = `${window.location.pathname}${window.location.hash}`;
        window.history.replaceState({}, "", cleanUrl);
      } catch (error) {
        if (error.name !== "AbortError") {
          tableBody.innerHTML = '<tr><td colspan="10" class="os-empty">Não foi possível carregar as ordens.</td></tr>';
          cardsBody.innerHTML = '<div class="os-empty">Não foi possível carregar as ordens.</div>';
        }
      } finally {
        osPage.classList.remove("is-loading");
      }
    }

    filterForm.addEventListener("submit", (event) => event.preventDefault());
    filterForm.querySelectorAll("[data-os-filter]").forEach((field) => {
      field.addEventListener("change", () => loadOrders(1));
      field.addEventListener("input", () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => loadOrders(1), 300);
      });
    });
    document.querySelectorAll(".os-status-filter").forEach((button) => {
      button.addEventListener("click", () => {
        filterForm.elements.status.value = button.dataset.osStatus || "";
        loadOrders(1);
      });
    });
    clearFilters.addEventListener("click", () => {
      filterForm.reset();
      loadOrders(1);
    });
    loadOrders(currentPage);
  }

  document.querySelectorAll("[data-record-tabs]").forEach((tabs) => {
    const detail = tabs.closest("[data-record-detail]");
    if (!detail) return;
    const prefix = detail.dataset.tabPrefix || "tab";
    const fallback = detail.dataset.defaultTab || "resumo";
    const links = [...tabs.querySelectorAll("[data-record-tab]")];
    const panels = [...detail.querySelectorAll("[data-detail-tab]")];
    const available = new Set(links.map((link) => link.dataset.recordTab));

    const activate = (key, updateUrl = false) => {
      const active = available.has(key) ? key : fallback;
      links.forEach((link) => {
        const selected = link.dataset.recordTab === active;
        link.classList.toggle("is-active", selected);
        link.setAttribute("aria-selected", String(selected));
      });
      panels.forEach((panel) => {
        panel.hidden = panel.dataset.detailTab !== active;
      });
      if (updateUrl) {
        window.history.replaceState({}, "", `${window.location.pathname}${window.location.search}#${prefix}-${active}`);
      }
    };

    const hashKey = () => {
      const value = window.location.hash.replace(/^#/, "");
      return value.startsWith(`${prefix}-`) ? value.slice(prefix.length + 1) : fallback;
    };

    links.forEach((link) => {
      link.addEventListener("click", (event) => {
        event.preventDefault();
        activate(link.dataset.recordTab, true);
      });
    });
    window.addEventListener("hashchange", () => activate(hashKey()));
    activate(hashKey());
  });

  document.querySelectorAll("[data-subtabs]").forEach((tabs) => {
    const detail = tabs.closest("[data-record-detail]");
    if (!detail) return;
    const links = [...tabs.querySelectorAll("[data-subtab]")];
    const panels = [...detail.querySelectorAll("[data-operation-panel]")];
    const fallback = links[0]?.dataset.subtab || "";
    let activeKey = fallback;
    const syncPanels = () => {
      panels.forEach((panel) => {
        panel.hidden = tabs.hidden || panel.dataset.operationPanel !== activeKey;
      });
    };
    const activate = (key) => {
      const active = links.some((link) => link.dataset.subtab === key) ? key : fallback;
      activeKey = active;
      links.forEach((link) => {
        const selected = link.dataset.subtab === active;
        link.classList.toggle("is-active", selected);
        link.setAttribute("aria-selected", String(selected));
      });
      syncPanels();
    };
    links.forEach((link) => link.addEventListener("click", () => activate(link.dataset.subtab)));
    new MutationObserver(syncPanels).observe(tabs, { attributes: true, attributeFilter: ["hidden"] });
    activate(fallback);
  });

  const financePaymentModal = document.getElementById("finance-payment-modal");
  const financePaymentForm = document.getElementById("finance-payment-form");
  if (financePaymentModal && financePaymentForm) {
    const money = (value) => new Intl.NumberFormat("pt-BR", {
      style: "currency", currency: "BRL"
    }).format(Number(value || 0));
    const setText = (id, value) => {
      const element = document.getElementById(id);
      if (element) element.textContent = value;
    };
    document.querySelectorAll("[data-finance-open-payment]").forEach((button) => {
      button.addEventListener("click", () => {
        const total = Number(button.dataset.total || 0);
        const paid = Number(button.dataset.paid || 0);
        const balance = Number(button.dataset.balance || 0);
        financePaymentForm.action = `/ordem-servico/${button.dataset.oid}/pagamento`;
        document.getElementById("finance-payment-value").value = balance.toFixed(2);
        document.getElementById("finance-payment-value").max = balance.toFixed(2);
        document.getElementById("finance-payment-note").value = "";
        document.getElementById("finance-payment-installments").value = "1";
        setText("finance-payment-os", `${button.dataset.os} · pagamento vinculado à ordem de serviço`);
        setText("finance-payment-summary", button.dataset.summary || "Serviços e peças da OS");
        setText("finance-payment-total", money(total));
        setText("finance-payment-paid", money(paid));
        setText("finance-payment-balance", money(balance));
        if (typeof financePaymentModal.showModal === "function") financePaymentModal.showModal();
        else financePaymentModal.setAttribute("open", "open");
      });
    });
    financePaymentModal.querySelectorAll("[data-finance-close]").forEach((button) => {
      button.addEventListener("click", () => financePaymentModal.close?.());
    });
    financePaymentModal.addEventListener("click", (event) => {
      if (event.target === financePaymentModal) financePaymentModal.close?.();
    });
  }

});
