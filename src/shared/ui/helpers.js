/* =========================================================================
   Helpers de interface
   Texto seguro, iniciais/foto, badges, breadcrumb e categorias.
   ========================================================================= */
(function () {
  const { icon } = UI;

  /* ---------- helpers ---------- */
  function iniciais(nome) {
    const p = nome.trim().split(/\s+/);
    return ((p[0]?.[0] || "") + (p[p.length - 1]?.[0] || "")).toUpperCase();
  }

  // Foto de perfil: retrato de banco de imagens (randomuser.me), sempre o mesmo para o mesmo nome.
  // Só o índice da imagem vai na URL (nenhum dado da pessoa). Se não carregar, a <img> some e as
  // iniciais do avatar continuam visíveis por baixo.
  function fotoUrl(nome) {
    const txt = String(nome || "").trim();
    let h = 0;
    for (const c of txt) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    const primeiro = (txt.split(/\s+/)[0] || "").toLowerCase();
    return `https://randomuser.me/api/portraits/${/a$/.test(primeiro) ? "women" : "men"}/${h % 90}.jpg`;
  }
  function foto(nome) {
    if (!String(nome || "").trim()) return "";
    return `<img class="avatar-img" src="${fotoUrl(nome)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">`;
  }

  // Foto padrão (assets/img/fotos) de aviso ou evento sem foto enviada. Categorias com um tema
  // claro têm a sua; as demais variam pelo id, para cards vizinhos não repetirem a mesma foto.
  const FOTOS_PADRAO = ["qualidade", "equipe", "vacinacao", "biosseguranca"];
  const FOTO_DA_CATEGORIA = { campanha: "vacinacao", vacinacao: "vacinacao", treinamento: "biosseguranca", obrigatorio: "biosseguranca", sipat: "biosseguranca", urgente: "biosseguranca", institucional: "qualidade" };
  function fotoPadrao(categoria, id) {
    const chave = String(categoria || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
    const nome = FOTO_DA_CATEGORIA[chave] || FOTOS_PADRAO[Math.abs(Number(id) || 0) % FOTOS_PADRAO.length];
    return `/assets/img/fotos/${nome}.jpg`;
  }

  // Escapa texto digitado pelo usuário antes de ir para o innerHTML.
  function esc(v) {
    return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // Saudação dinâmica de acordo com a hora do dia
  function saudacao(d = new Date()) {
    const hora = d.getHours();
    if (hora >= 5 && hora < 12) return "Bom dia";
    if (hora >= 12 && hora < 18) return "Boa tarde";
    return "Boa noite";
  }

  // cor e rótulo da categoria de um aviso
  const tone = (cat) => (DB.categorias[cat] ? DB.categorias[cat].tone : "blue");
  const catLabel = (cat) => (DB.categorias[cat] ? DB.categorias[cat].label : cat);

  // chips de filtro por categoria (Início e Mural de Avisos)
  const CAT_FILTRO = { "Todos": "all", "Comunicado": "comunicado", "Notícia": "noticia", "Promoção": "promocao", "Evento": "evento", "Urgente": "urgente" };

  function badge(tone, label, extraCls = "") {
    return `<span class="badge badge-${tone} ${extraCls}">${label}</span>`;
  }

  /* ---------- Breadcrumb ---------- */
  function breadcrumb(parts) {
    return `<nav class="flex items-center gap-2 text-sm mb-6 flex-wrap">
      ${parts.map((p, i) => {
        const last = i === parts.length - 1;
        const el = p.route ? `<a href="${p.route}" class="text-slate-500 dark:text-slate-400 hover:text-wine">${p.label}</a>`
          : `<span class="${last ? "text-wine font-semibold" : "text-slate-500 dark:text-slate-400"}">${p.label}</span>`;
        return el + (last ? "" : `<span class="text-slate-300 dark:text-slate-600">${icon("chevron-right", "w-3.5 h-3.5")}</span>`);
      }).join("")}
    </nav>`;
  }

  // Estado de leitura de um aviso: texto + ícone (nunca só cor), para a Inicial e o mural.
  function estadoLeitura(lido) {
    return lido
      ? `<span class="read-state read-state-on">${UI.icon("check", "w-3.5 h-3.5")} Lido</span>`
      : `<span class="read-state read-state-new"><span class="read-dot" aria-hidden="true"></span>Não lido</span>`;
  }

  // Regras da senha, iguais às do servidor (validate_password em app/core/security.py). Cada tela
  // mostra a lista e pinta de verde o que já foi cumprido enquanto a pessoa digita.
  const REGRAS_SENHA = [
    ["len", "Pelo menos 8 caracteres"],
    ["mai", "Uma letra maiúscula (A-Z)"],
    ["min", "Uma letra minúscula (a-z)"],
    ["num", "Um número (0-9)"],
    ["esp", "Um caractere especial (ex.: ! @ # $ %)"],
  ];
  function regrasSenha(s) {
    s = String(s || "");
    return {
      len: s.length >= 8,
      max: new TextEncoder().encode(s).length <= 72,
      mai: /[A-Z]/.test(s),
      min: /[a-z]/.test(s),
      num: /\d/.test(s),
      esp: /[^A-Za-z0-9]/.test(s),
    };
  }
  // Primeira regra de força não cumprida (texto para o toast), ou "" se a senha está ok.
  function faltaNaSenha(s) {
    const r = regrasSenha(s);
    if (!r.max) return "A nova senha deve ter no máximo 72 bytes.";
    const falta = REGRAS_SENHA.find(([k]) => !r[k]);
    return falta ? `A nova senha precisa de: ${falta[1][0].toLowerCase()}${falta[1].slice(1)}.` : "";
  }

  Object.assign(UI, { iniciais, foto, fotoPadrao, esc, saudacao, tone, catLabel, CAT_FILTRO, badge, breadcrumb, estadoLeitura, REGRAS_SENHA, regrasSenha, faltaNaSenha });
})();
