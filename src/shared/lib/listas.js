/* =========================================================================
   Listas com filtro (chips) e paginação
   ========================================================================= */
(function () {
  /* ---------- utilidades de filtro (chips) ---------- */
  function wireFilters(group, onChange) {
    const wrap = document.querySelector(`[data-filter-group="${group}"]`);
    if (!wrap) return;
    wrap.querySelectorAll("[data-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        wrap.querySelectorAll("[data-filter]").forEach((b) => b.classList.remove("chip-active"));
        btn.classList.add("chip-active");
        onChange(btn.dataset.filter);
      });
    });
  }

  /* ---------- lista com filtro + paginação reais ----------
     cfg: { containerId, itemSel, size, pagerId, infoId, label, crimson,
            filterGroup, filterFn(el, filterValue)->bool, initialFilter, onEmpty } */
  function wireList(cfg) {
    const cont = document.getElementById(cfg.containerId);
    if (!cont) return;
    const items = [...cont.querySelectorAll(cfg.itemSel)];
    let page = 1, filter = cfg.initialFilter || "all";

    const matching = () => items.filter((el) => !cfg.filterFn || cfg.filterFn(el, filter));

    function render() {
      const vis = matching();
      const total = vis.length;
      const pages = Math.max(1, Math.ceil(total / cfg.size));
      if (page > pages) page = pages;
      items.forEach((el) => { el.style.display = "none"; });
      vis.forEach((el, i) => { if (i >= (page - 1) * cfg.size && i < page * cfg.size) el.style.display = ""; });

      // estado vazio
      let empty = document.getElementById((cfg.containerId) + "-empty");
      if (total === 0) {
        if (!empty) { empty = document.createElement("div"); empty.id = cfg.containerId + "-empty"; empty.className = "empty-state"; cont.after(empty); }
        empty.innerHTML = `<div class="text-4xl mb-2">🗂️</div><div class="font-bold text-slate-600 dark:text-slate-300">Nada por aqui</div><div class="text-sm text-slate-400">${cfg.onEmpty || "Nenhum item para este filtro."}</div>`;
        empty.style.display = "";
      } else if (empty) { empty.style.display = "none"; }

      const info = cfg.infoId && document.getElementById(cfg.infoId);
      if (info) { const a = total ? (page - 1) * cfg.size + 1 : 0, b = Math.min(page * cfg.size, total); info.textContent = `Exibindo ${a}–${b} de ${total} ${cfg.label}`; }

      const pager = cfg.pagerId && document.getElementById(cfg.pagerId);
      if (pager) {
        // Formato compacto (igual às listas paginadas pelo servidor): a largura não cresce com o número de
        // páginas, então cabe no celular mesmo com centenas de itens (D-005).
        const primeira = page <= 1, ultima = page >= pages;
        pager.classList.add("flex-wrap");
        pager.innerHTML = pages > 1 ? `
          <button class="pg" data-pg="first" ${primeira ? "disabled" : ""} aria-label="Primeira página">«</button>
          <button class="pg" data-pg="prev" ${primeira ? "disabled" : ""}>Anterior</button>
          <span class="pg ${cfg.crimson ? "pg-crimson" : "pg-active"}" aria-current="page" aria-label="Página ${page} de ${pages}">${page} / ${pages}</span>
          <button class="pg" data-pg="next" ${ultima ? "disabled" : ""}>Próximo</button>
          <button class="pg" data-pg="last" ${ultima ? "disabled" : ""} aria-label="Última página">»</button>` : "";
        pager.querySelectorAll("[data-pg]").forEach((b) => b.addEventListener("click", () => {
          const v = b.dataset.pg;
          page = v === "first" ? 1 : v === "last" ? pages : v === "prev" ? Math.max(1, page - 1) : Math.min(pages, page + 1);
          render();
        }));
      }
    }

    if (cfg.filterGroup) {
      const wrap = document.querySelector(`[data-filter-group="${cfg.filterGroup}"]`);
      wrap && wrap.querySelectorAll("[data-filter]").forEach((btn) => btn.addEventListener("click", () => {
        wrap.querySelectorAll("[data-filter]").forEach((x) => x.classList.remove("chip-active"));
        btn.classList.add("chip-active"); filter = btn.dataset.filter; page = 1; render();
      }));
    }
    (cfg.controls || []).forEach((sel) => {
      const c = document.querySelector(sel);
      if (!c) return;
      c.addEventListener("input", () => { page = 1; render(); });
      c.addEventListener("change", () => { page = 1; render(); });
    });
    render();
    return { refilter: (f) => { filter = f; page = 1; render(); } };
  }

  // Validação dos formulários no próprio código, com as mesmas mensagens em qualquer navegador: o Safari não
  // aplica minlength em <textarea> e o servidor responderia com o nome interno do campo (D-011).
  // Devolve null ou { campo, mensagem } do primeiro campo inválido (contrato em specs/006-correcoes-front/contracts).
  function validarFormulario(form) {
    const rotulo = (el) => {
      const txt = (el.id && form.querySelector(`label[for="${CSS.escape(el.id)}"]`)?.textContent || el.getAttribute("aria-label") || el.name || "").trim();
      return txt ? txt[0].toUpperCase() + txt.slice(1).toLowerCase() : "Campo";
    };
    const campos = [...form.querySelectorAll("input, select, textarea")].filter((el) => !el.disabled && el.type !== "hidden" && el.type !== "checkbox" && el.type !== "radio" && el.type !== "file");
    for (const el of campos) {
      const valor = (el.value || "").trim(), nome = rotulo(el);
      let mensagem = "";
      if (el.required && !valor) mensagem = `Preencha o campo ${nome}.`;
      else if (valor && el.minLength > 0 && valor.length < el.minLength) mensagem = `${nome} precisa de pelo menos ${el.minLength} caracteres.`;
      else if (el.maxLength > 0 && el.value.length > el.maxLength) mensagem = `${nome} pode ter no máximo ${el.maxLength} caracteres.`;
      else if (valor && el.pattern && !new RegExp(`^(?:${el.pattern})$`).test(valor)) mensagem = `${nome}: ${el.title || "formato inválido."}`;
      else if (valor && el.type === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(valor)) mensagem = `Informe um e-mail válido em ${nome}.`;
      el.toggleAttribute("aria-invalid", !!mensagem);
      if (mensagem) return { campo: el, mensagem };
    }
    return null;
  }

  Object.assign(Lib, { wireFilters, wireList, validarFormulario });
})();
