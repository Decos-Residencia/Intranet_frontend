/* Chamados: ADMIN e profissionais com a permissão "Atender chamados" no setor. */
(function () {
  const { icon, badge, esc } = UI;

  const STATUS = [["", "Todos"], ["ABERTO", "Abertos"], ["EM_ANALISE", "Em análise"], ["CONCLUIDO", "Concluídos"]];
  const ROT_STATUS = { ABERTO: ["blue", "Aberto"], EM_ANALISE: ["amber", "Em análise"], CONCLUIDO: ["green", "Concluído"] };
  const ROT_PRIO = { BAIXA: ["gray", "Baixa"], MEDIA: ["amber", "Média"], ALTA: ["red", "Alta"] };
  const ROT_TIPO = { TI: "TI", EVENTO_ADVERSO: "Evento adverso", GERAL: "Geral" };
  const POR_PAGINA = 20;

  const quando = (iso) => UI.fmtDataHora(iso);
  // "há 5 min", "há 3 h", "há 2 dias": ajuda a ver de relance o que está esperando há mais tempo.
  function haQuanto(iso) {
    const min = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
    if (min < 1) return "agora";
    if (min < 60) return `há ${min} min`;
    const h = Math.round(min / 60);
    if (h < 24) return `há ${h} h`;
    const d = Math.round(h / 24);
    return `há ${d} dia${d > 1 ? "s" : ""}`;
  }
  const avatar = (nome, cls) => `<span class="avatar-soft ${cls}">${UI.foto(nome)}${esc(UI.iniciais(nome))}</span>`;

  function linha(c) {
    const [ts, ns] = ROT_STATUS[c.status], [tp, np] = ROT_PRIO[c.prioridade];
    const quem = c.anonimo ? `<span class="text-slate-400 italic">Anônimo</span>`
      : !c.solicitante_nome ? "—"
      : `<div class="flex items-center gap-2.5">${avatar(c.solicitante_nome, "w-8 h-8 text-[11px] shrink-0")}<div class="min-w-0">
          <div class="font-semibold text-slate-700 dark:text-slate-200 truncate">${esc(c.solicitante_nome)}</div>
          <div class="text-xs text-slate-400 truncate">${esc(c.solicitante_setor || "Sem setor")}${c.solicitante_ramal ? ` · ramal ${esc(c.solicitante_ramal)}` : ""}</div></div></div>`;
    return `<tr class="border-b border-slate-100 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/40" data-id="${c.id}">
      <td class="py-3.5 pl-4"><div class="font-bold text-slate-800 dark:text-slate-100">${esc(c.protocolo)} <span class="font-normal text-slate-400">· ${esc(ROT_TIPO[c.tipo])}</span></div>
        <div class="text-xs text-slate-400 truncate max-w-sm">${esc(c.titulo || c.categoria)} · ${esc(c.setor_responsavel_nome || "Sem setor")}${c.responsavel_nome ? ` · com ${esc(c.responsavel_nome)}` : ""}</div></td>
      <td class="text-sm text-slate-600 dark:text-slate-300">${quem}</td>
      <td>${badge(tp, np)}</td><td>${badge(ts, ns)}</td>
      <td class="text-xs"><div class="text-slate-600 dark:text-slate-300">${esc(quando(c.criado_em))}</div><div class="text-slate-400">${haQuanto(c.criado_em)}</div></td>
      <td class="text-right pr-4"><button class="btn-outline text-xs px-3 py-1.5" data-action="chamado-abrir" data-id="${c.id}">Abrir</button></td></tr>`;
  }

  function adminChamados() {
    const estado = { q: "", tipo: "", prioridade: "", status: "", page: 1 };

    async function resumo() {
      const box = document.getElementById("ch-stats");
      try {
        const r = await Services.chamados.resumo();
        if (!document.getElementById("ch-stats")) return;
        box.innerHTML = [
          AdminUI.statCard("ABERTOS", r.abertos, "aguardando atendimento", "help-circle"),
          AdminUI.statCard("EM ANÁLISE", r.em_analise, "sendo tratados", "edit"),
          AdminUI.statCard("ALTA PRIORIDADE", r.alta_prioridade_pendentes, "pendentes", "alert-triangle", r.alta_prioridade_pendentes > 0),
          AdminUI.statCard("CONCLUÍDOS", r.concluidos, `${r.total} no total`, "check-check"),
        ].join("");
      } catch (_) { if (box) box.innerHTML = ""; }
    }

    async function carregar() {
      const corpo = document.getElementById("ch-rows"), info = document.getElementById("ch-info"), pager = document.getElementById("ch-pager");
      if (!corpo) return;
      try {
        const r = await Services.chamados.list({ page: estado.page, page_size: POR_PAGINA, q: estado.q, tipo: estado.tipo, prioridade: estado.prioridade, status: estado.status });
        if (!document.getElementById("ch-rows")) return;
        const paginas = Math.max(1, Math.ceil(r.total / POR_PAGINA));
        const filtrado = estado.q || estado.tipo || estado.prioridade || estado.status;
        corpo.innerHTML = r.items.length ? r.items.map(linha).join("")
          : `<tr><td colspan="6" class="py-10 text-center text-slate-400">${filtrado ? "Nenhum chamado encontrado para este filtro." : "Nenhum chamado aberto ainda."}</td></tr>`;
        const a = r.total ? (r.page - 1) * POR_PAGINA + 1 : 0, b = Math.min(r.page * POR_PAGINA, r.total);
        info.textContent = `Exibindo ${a}–${b} de ${r.total}`;
        pager.innerHTML = paginas > 1 ? `<button class="pg" data-pg="prev" ${r.page <= 1 ? "disabled" : ""}>Anterior</button><span class="pg pg-crimson">${r.page} / ${paginas}</span><button class="pg" data-pg="next" ${r.page >= paginas ? "disabled" : ""}>Próximo</button>` : "";
        pager.querySelectorAll("[data-pg]").forEach((btn) => btn.addEventListener("click", () => { estado.page += btn.dataset.pg === "next" ? 1 : -1; carregar(); }));
      } catch (err) {
        if (document.getElementById("ch-rows")) corpo.innerHTML = `<tr><td colspan="6" class="py-10 text-center text-slate-400">Não foi possível carregar os chamados. ${esc(err.message || "")}</td></tr>`;
      }
    }
    PagesAdmin.recarregarChamados = () => { resumo(); carregar(); };

    const sel = (id, rotulo, opcoes) => `<select id="${id}" class="select-field" aria-label="${rotulo.split(":")[0]}"><option value="">${rotulo}</option>${opcoes.map(([v, l]) => `<option value="${v}">${l}</option>`).join("")}</select>`;
    return {
      title: "Chamados",
      html: `
      <div class="mb-6"><div class="text-sm text-slate-400">Hospital Decós Intranet • Atendimento autorizado</div>
        <h2 class="text-2xl font-extrabold text-slate-800 dark:text-slate-100">Chamados & Relatos</h2></div>
      <div id="ch-stats" class="grid grid-cols-2 xl:grid-cols-4 gap-4 mb-6"></div>
      <div class="flex items-center justify-between gap-3 flex-wrap mb-4">
        <div class="flex gap-2 flex-wrap" data-filter-group="ch-adm">${STATUS.map(([k, l], i) => `<button class="chip ${i === 0 ? "chip-active" : ""}" data-filter="${k}">${l}</button>`).join("")}</div>
        <div class="flex gap-2 items-center flex-wrap">
          <div class="search-box w-56"><span>${icon("search", "w-4 h-4 text-slate-400")}</span>
            <input id="ch-busca" aria-label="Buscar chamados por protocolo ou local" placeholder="Buscar protocolo, local..." maxlength="100" class="bg-transparent outline-none flex-1 text-sm text-slate-600 dark:text-slate-200"></div>
          ${sel("ch-tipo", "Tipo: todos", Object.entries(ROT_TIPO))}
          ${sel("ch-prio", "Prioridade: todas", Object.entries(ROT_PRIO).map(([k, v]) => [k, v[1]]))}
        </div>
      </div>
      <div class="card overflow-x-auto"><table class="w-full text-sm text-left">
        <thead><tr class="text-xs font-bold text-slate-500 dark:text-slate-400 border-b border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30">
          <th class="py-3 pl-4">CHAMADO</th><th>SOLICITANTE</th><th>PRIORIDADE</th><th>STATUS</th><th>ABERTO EM</th><th class="text-right pr-4">AÇÕES</th></tr></thead>
        <tbody id="ch-rows"><tr><td colspan="6" class="py-10 text-center text-slate-400">Carregando…</td></tr></tbody></table></div>
      <div class="flex items-center justify-between text-sm text-slate-400 mt-4 flex-wrap gap-3"><span id="ch-info"></span><div class="flex gap-1.5 items-center" id="ch-pager"></div></div>`,
      init() {
        document.querySelectorAll('[data-filter-group="ch-adm"] [data-filter]').forEach((btn) => btn.addEventListener("click", () => {
          document.querySelectorAll('[data-filter-group="ch-adm"] [data-filter]').forEach((b) => b.classList.remove("chip-active"));
          btn.classList.add("chip-active"); estado.status = btn.dataset.filter; estado.page = 1; carregar();
        }));
        document.getElementById("ch-tipo").addEventListener("change", (e) => { estado.tipo = e.target.value; estado.page = 1; carregar(); });
        document.getElementById("ch-prio").addEventListener("change", (e) => { estado.prioridade = e.target.value; estado.page = 1; carregar(); });
        let t = 0;
        document.getElementById("ch-busca").addEventListener("input", (e) => { clearTimeout(t); t = setTimeout(() => { estado.q = e.target.value.trim(); estado.page = 1; carregar(); }, 300); });
        resumo(); carregar();
      },
    };
  }

  // Painel com o chamado completo e o formulário de atendimento.
  async function abrirChamado(id) {
    let c;
    try { c = await Services.chamados.get(id); } catch (err) { App.toast(err.message || "Não foi possível abrir o chamado."); return; }
    const opts = (obj, atual) => Object.entries(obj).map(([k, v]) => `<option value="${k}" ${k === atual ? "selected" : ""}>${Array.isArray(v) ? v[1] : v}</option>`).join("");
    const [ts, ns] = ROT_STATUS[c.status], [tp, np] = ROT_PRIO[c.prioridade];
    const contato = (rotulo, valor, href) => valor ? `<div class="ch-contato"><dt>${rotulo}</dt><dd>${href ? `<a href="${href}" class="text-wine dark:text-pink-300 underline">${esc(valor)}</a>` : esc(valor)}</dd></div>` : "";
    const solicitante = c.anonimo
      ? `<div class="ch-quem ch-quem-anonimo">${icon("lock", "w-5 h-5")}<div><div class="font-bold">Relato anônimo</div><div class="text-xs">O sistema não registrou quem enviou. A resposta fica só como registro interno.</div></div></div>`
      : `<div class="ch-quem">${avatar(c.solicitante_nome || "?", "w-11 h-11 text-sm shrink-0")}<div class="min-w-0 flex-1">
          <div class="font-bold text-slate-800 dark:text-slate-100">${esc(c.solicitante_nome || "—")}</div>
          <div class="text-xs text-slate-500 dark:text-slate-400">${esc([c.solicitante_cargo, c.solicitante_setor].filter(Boolean).join(" · ") || "Sem setor")}</div>
          <dl class="mt-2 space-y-1">${contato("E-mail", c.solicitante_email, c.solicitante_email ? `mailto:${encodeURIComponent(c.solicitante_email)}?subject=${encodeURIComponent(`Chamado ${c.protocolo}`)}` : "")}${contato("Ramal", c.solicitante_ramal)}</dl></div></div>`;
    const marco = (rotulo, iso, extra = "") => iso ? `<li><span class="ch-marco-ponto" aria-hidden="true"></span><div><div class="font-semibold text-slate-700 dark:text-slate-200">${rotulo}${extra}</div><div class="text-xs text-slate-500 dark:text-slate-400">${esc(quando(iso))} · ${haQuanto(iso)}</div></div></li>` : "";
    const eTI = c.tipo === "TI" && c.setor_fixo;
    let atribuicao = "";
    if (eTI && c.pode_atender) {
      // Chamado de TI: setor fixo (sem dropdown, sem transferência); só o responsável pode mudar.
      let responsavel;
      if (c.pode_atribuir) {
        let atendentes = [];
        try { atendentes = await Services.chamados.atendentes(c.id); } catch (_) { atendentes = []; }
        if (c.responsavel_id && !atendentes.some((r) => r.usuario_id === c.responsavel_id)) {
          atendentes.push({ usuario_id: c.responsavel_id, usuario_nome: c.responsavel_nome || "Responsável atual" });
        }
        const respOpts = atendentes.map((r) => `<option value="${r.usuario_id}" ${Number(r.usuario_id) === Number(c.responsavel_id) ? "selected" : ""}>${esc(r.usuario_nome)}</option>`).join("");
        responsavel = `<select id="ch-f-resp" name="responsavel_id" data-atual="${c.responsavel_id || ""}" class="field-input"><option value="">Não atribuído</option>${respOpts}</select>`;
      } else {
        responsavel = `<div class="text-sm font-semibold text-slate-700 dark:text-slate-200">${esc(c.responsavel_nome || "Não atribuído")}</div>`;
      }
      atribuicao = `<div class="ch-ti-cab"><div class="field-label">ATENDIMENTO DE TI</div>
        <div class="field-hint !mt-0 mb-3">Os chamados de TI são atendidos exclusivamente por profissionais autorizados do setor de Tecnologia da Informação.</div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3"><div><div class="field-label">SETOR RESPONSÁVEL</div><div class="text-sm font-semibold text-slate-700 dark:text-slate-200">${icon("lock", "w-3.5 h-3.5 inline-block mr-1")}TI <span class="font-normal text-slate-400">(fixo)</span></div></div>
        <div><label class="field-label" for="ch-f-resp">PROFISSIONAL RESPONSÁVEL</label>${responsavel}</div></div>
        ${c.pode_assumir ? `<button type="button" class="btn-outline w-full py-2.5 mt-3" data-action="chamado-assumir" data-id="${c.id}">Assumir chamado</button>` : ""}</div>`;
    } else if (c.pode_atribuir) {
      const setorOpts = App.setoresAll().map((s) => `<option value="${s.id}" ${Number(s.id) === Number(c.setor_responsavel_id) ? "selected" : ""}>${esc(s.nome)}</option>`).join("");
      let atendentes = [];
      try { atendentes = await Services.chamados.atendentes(c.id); } catch (_) { atendentes = []; }
      if (c.responsavel_id && !atendentes.some((r) => r.usuario_id === c.responsavel_id)) {
        atendentes.push({ usuario_id: c.responsavel_id, usuario_nome: c.responsavel_nome || "Responsável atual" });
      }
      const respOpts = atendentes.map((r) => `<option value="${r.usuario_id}" ${Number(r.usuario_id) === Number(c.responsavel_id) ? "selected" : ""}>${esc(r.usuario_nome)}</option>`).join("");
      atribuicao = `<div class="grid grid-cols-1 sm:grid-cols-2 gap-3"><div><label class="field-label">SETOR RESPONSÁVEL</label><select name="setor_responsavel_id" class="field-input"><option value="">Sem setor</option>${setorOpts}</select></div><div><label class="field-label">PROFISSIONAL RESPONSÁVEL</label><select name="responsavel_id" class="field-input"><option value="">Não atribuído</option>${respOpts}</select></div></div><div class="field-hint">A lista vem de quem pode atender este chamado. Ao transferir o setor, salve antes de escolher um profissional do setor novo.</div>`;
    }
    const atendimento = c.pode_atender ? `<form data-form="chamado-admin" data-id="${c.id}" class="space-y-4">${atribuicao}<div class="grid grid-cols-2 gap-3"><div><label class="field-label" for="ch-f-status">STATUS</label><select id="ch-f-status" name="status" class="field-input">${opts(ROT_STATUS, c.status)}</select></div><div><label class="field-label" for="ch-f-prio">PRIORIDADE</label><select id="ch-f-prio" name="prioridade" class="field-input">${opts(ROT_PRIO, c.prioridade)}</select></div></div><div><label class="field-label">RESPOSTA ${c.anonimo ? "(interna: o relato é anônimo)" : "AO SOLICITANTE"}</label><textarea name="resposta_admin" class="field-input" rows="4" maxlength="5000" placeholder="Opcional">${esc(c.resposta_admin || "")}</textarea></div><button type="submit" class="btn-wine w-full py-3">Salvar atendimento</button></form>` : `<div class="card p-3 text-sm text-slate-500">Acompanhamento somente. O atendimento é restrito à equipe autorizada.</div>`;
    App.openPanel(`${c.protocolo} · ${ROT_TIPO[c.tipo]}`, `<div class="space-y-4">
      <div class="flex gap-2 flex-wrap">${badge(ts, ns)} ${badge(tp, `Prioridade ${np.toLowerCase()}`)}</div>
      <section aria-label="Quem abriu"><div class="field-label">QUEM ABRIU</div>${solicitante}</section>
      <div class="text-sm space-y-1 text-slate-600 dark:text-slate-300">
        <div><b>Título:</b> ${esc(c.titulo || c.categoria)}</div>
        ${eTI && c.pode_atender ? "" : `<div><b>Setor responsável:</b> ${esc(c.setor_responsavel_nome || "Não definido")}</div>`}
        ${c.responsavel_nome && !(eTI && c.pode_atender) ? `<div><b>Atendido por:</b> ${esc(c.responsavel_nome)}</div>` : ""}
        <div><b>Categoria:</b> ${esc(c.categoria)}</div><div><b>Local:</b> ${esc(c.local)}</div></div>
      <section aria-label="Linha do tempo"><div class="field-label">LINHA DO TEMPO</div><ol class="ch-marcos">
        ${marco("Aberto", c.criado_em)}
        ${c.atualizado_em && c.atualizado_em !== c.criado_em ? marco("Última atualização", c.atualizado_em, c.responsavel_nome ? ` por ${esc(c.responsavel_nome)}` : "") : ""}
        ${marco("Concluído", c.concluido_em)}</ol></section>
      <div><label class="field-label">DESCRIÇÃO</label><div class="card p-3 text-sm whitespace-pre-line text-slate-700 dark:text-slate-200">${esc(c.descricao)}</div></div>
      ${atendimento}</div>`);
  }

  async function submitChamadoAdmin(f, v) {
    const corpo = { status: v.status, prioridade: v.prioridade };
    if ((v.resposta_admin || "").trim()) corpo.resposta_admin = v.resposta_admin.trim();
    if (f.elements.setor_responsavel_id) corpo.setor_responsavel_id = v.setor_responsavel_id ? Number(v.setor_responsavel_id) : null;
    if (f.elements.responsavel_id) {
      const novo = v.responsavel_id ? Number(v.responsavel_id) : null;
      const atual = f.elements.responsavel_id.dataset.atual;  // só no formulário de TI
      // Chamado de TI: só envia o responsável se mudou (histórico antigo salva sem revalidar).
      if (atual === undefined || novo !== (atual ? Number(atual) : null)) corpo.responsavel_id = novo;
    }
    await Services.chamados.update(f.dataset.id, corpo);
    App.toast("Chamado atualizado");
    if (PagesAdmin.recarregarChamados) PagesAdmin.recarregarChamados();
    return true;
  }

  // "Assumir chamado": quem atende vira o responsável (POST /chamados/{id}/assumir). Se outra pessoa
  // assumiu antes, o servidor recusa e a mensagem dele aparece; o painel reabre com o estado real.
  async function assumirChamado(id) {
    try {
      await Services.chamados.assumir(id);
      App.toast("Chamado assumido. Você é o responsável pelo atendimento.");
    } catch (err) {
      App.toast(err.message || "Não foi possível assumir o chamado.");
    }
    await abrirChamado(id);
    if (PagesAdmin.recarregarChamados) PagesAdmin.recarregarChamados();
  }

  function chamadoDireto(id) {
    return { title: "Chamado", html: `<div class="card p-8 text-center text-slate-400">Abrindo chamado com autenticação e verificação de acesso…</div>`, init() { abrirChamado(id); } };
  }

  Object.assign(PagesAdmin, { adminChamados, abrirChamado, assumirChamado, submitChamadoAdmin, chamadoDireto });
})();
