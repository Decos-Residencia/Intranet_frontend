/* =========================================================================
   Eventos: formato das telas, inscrição e agenda (.ics)
   Tudo vem da API (GET /eventos*). Datas chegam em UTC e são exibidas no fuso do navegador.
   ========================================================================= */
(function () {
  const MES3 = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"];
  const hora = new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" });
  const dataCurta = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" });
  const dataLonga = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "long", year: "numeric" });
  const dataHora = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
  const mesAno = new Intl.DateTimeFormat("pt-BR", { month: "long", year: "numeric" });
  const fotosDemo = {
    "Oficina de Biossegurança e NR-32": "assets/img/evento-demo-biosseguranca.png",
    "Campanha de Vacinação dos Colaboradores": "assets/img/evento-demo-vacinacao.png",
    "Encontro de Qualidade e Segurança do Paciente": "assets/img/evento-demo-qualidade.png",
  };
  const mesmoDia = (a, b) => a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();

  // Evento da API -> formato usado pelas telas.
  function eventoView(e) {
    const ini = new Date(e.inicio), fim = new Date(e.fim);
    const horario = mesmoDia(ini, fim) ? `${hora.format(ini)} às ${hora.format(fim)}` : `${dataHora.format(ini)} a ${dataHora.format(fim)}`;
    return {
      id: e.id, titulo: e.titulo, desc: e.descricao, longa: e.descricao_longa ? e.descricao_longa.split(/\n+/).filter(Boolean) : [],
      tag: e.categoria, ini, fim, dia: String(ini.getDate()).padStart(2, "0"), mes: MES3[ini.getMonth()],
      data: dataCurta.format(ini), dataLonga: dataLonga.format(ini), horario, local: e.local, organizador: e.organizador,
      vagas: e.vagas, inscritos: e.inscritos, livres: e.vagas_disponiveis, status: e.status, encerrado: e.encerrado,
      aberto: e.inscricoes_abertas, inscrito: e.inscrito, cancelado: e.status === "CANCELADO",
      tipo: e.tipo || "EVENTO", treinamento: e.tipo === "TREINAMENTO", visto: !!e.visto, temImagem: !!e.tem_imagem, temBanner: !!e.tem_banner,
      fotoDemo: e.categoria === "Demonstração" ? fotosDemo[e.titulo] || null : null,
      // Sem foto enviada, o evento usa uma foto padrão (assets/img/fotos), pela categoria.
      fotoPadrao: (e.categoria === "Demonstração" && fotosDemo[e.titulo]) || UI.fotoPadrao(e.tipo === "TREINAMENTO" ? "treinamento" : e.categoria, e.id),
      // Inscrição: pela intranet (padrão), num link de fora (abre em nova aba) ou nenhuma.
      inscricao: e.inscricao || "INTRANET", linkExterno: e.inscricao === "EXTERNA" ? e.inscricao_url : null,
      vagasTxt: e.inscricao === "EXTERNA" ? "Inscrição no site externo" : e.inscricao === "NENHUMA" ? "Sem inscrição"
        : textoVagas(e.vagas, e.vagas_disponiveis, e.inscritos),
    };
  }

  // Limite de vagas em uma linha, igual em todas as telas: "12 de 30 vagas livres", "Esgotado (30 vagas)".
  function textoVagas(vagas, livres, inscritos) {
    if (!vagas) return `Sem limite de vagas${inscritos ? ` · ${inscritos} ${inscritos === 1 ? "inscrito" : "inscritos"}` : ""}`;
    if (!livres) return `Esgotado (${vagas} ${vagas === 1 ? "vaga" : "vagas"})`;
    return `${livres} de ${vagas} ${vagas === 1 ? "vaga livre" : "vagas livres"}`;
  }

  function eventosProximos() { return App.state.api.eventosProximos.map(eventoView); }
  function minhasInscricoes() { return App.state.api.minhasInscricoes.map(eventoView); }

  // Inscrição real (vagas decididas no servidor). Devolve o evento atualizado ou null em caso de erro.
  async function inscrever(id) {
    try {
      const e = await Services.eventos.inscrever(id);
      App.toast(`Inscrição confirmada: ${e.titulo}`);
      await App.refreshEventos();
      App.loadNotificacoes().catch(() => {}); // o backend já gravou o aviso: o sino mostra na hora
      return e;
    } catch (err) { App.toast(err.message || "Não foi possível concluir a inscrição."); return null; }
  }
  async function cancelarInscricao(id) {
    try {
      const e = await Services.eventos.cancelarInscricao(id);
      App.toast("Inscrição cancelada");
      await App.refreshEventos();
      App.loadNotificacoes().catch(() => {});
      return e;
    } catch (err) { App.toast(err.message || "Não foi possível cancelar a inscrição."); return null; }
  }

  // Arquivo .ics com as datas REAIS do evento (UTC).
  const utc = (d) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  const esc = (t) => String(t || "").replace(/\\/g, "\\\\").replace(/\n/g, "\\n").replace(/,/g, "\\,").replace(/;/g, "\;");
  function baixarIcs(v) {
    if (!v) return;
    const ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Hospital Decos//Intranet//PT", "BEGIN:VEVENT",
      `UID:evento-${v.id}@decos.com`, `DTSTAMP:${utc(new Date())}`, `DTSTART:${utc(v.ini)}`, `DTEND:${utc(v.fim)}`,
      `SUMMARY:${esc(v.titulo)}`, `LOCATION:${esc(v.local)}`, `DESCRIPTION:${esc(v.desc)}`, "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    App.downloadFile(`evento-${v.id}.ics`, ics, "text/calendar");
    App.toast("Evento adicionado — abra o arquivo para salvar na agenda");
  }
  async function adicionarAgenda(id) {
    try { baixarIcs(eventoView(await Services.eventos.get(id))); }
    catch (err) { App.toast(err.message || "Evento não encontrado."); }
  }

  // Link da foto de capa (assinado, 60 s). Guardado por 45 s para não pedir de novo a cada tela.
  const fotos = new Map();
  async function fotoEvento(id, tipo = "capa") {
    const chave = `${id}:${tipo}`, c = fotos.get(chave);
    if (c && c.ate > Date.now()) return c.url;
    const r = await Services.eventos.imagem(id, tipo);
    if (!/^https?:\/\//.test(r.url)) throw new Error("Endereço de imagem inválido.");
    fotos.set(chave, { url: r.url, ate: Date.now() + 45000 });
    return r.url;
  }
  // Foto com proporção muito diferente do espaço (ex.: retrato num banner largo) seria cortada:
  // nesse caso ela aparece inteira e o resto do espaço é a própria foto desfocada ao fundo.
  function ajustarFoto(img, url) {
    if (img.dataset.preencher === "1") return; // Inicial: a foto sempre preenche a faixa (esticada)
    const caixa = img.parentElement?.getBoundingClientRect();
    if (!caixa?.width || !caixa.height || !img.naturalWidth) return;
    const diferenca = (img.naturalWidth / img.naturalHeight) / (caixa.width / caixa.height);
    if (diferenca > 0.8 && diferenca < 1.25) return;
    img.classList.add("foto-inteira");
    if (!img.previousElementSibling?.classList.contains("foto-fundo")) {
      const fundo = document.createElement("img");
      fundo.className = "foto-fundo"; fundo.alt = ""; fundo.src = url;
      fundo.setAttribute("aria-hidden", "true");
      img.before(fundo);
    }
  }
  // Preenche <img data-foto-evento="id"> dentro de `raiz`; sem foto (ou erro) fica o fundo da marca.
  // Foto opcional do aviso: mesmo cache curto (o link assinado vale 60 s).
  async function fotoAviso(id) {
    const chave = `aviso:${id}`, c = fotos.get(chave);
    if (c && c.ate > Date.now()) return c.url;
    const r = await Services.avisos.imagem(id);
    if (!/^https?:\/\//.test(r.url)) throw new Error("Endereço de imagem inválido.");
    fotos.set(chave, { url: r.url, ate: Date.now() + 45000 });
    return r.url;
  }
  // <img> do evento: a foto enviada (o link assinado é pedido depois) ou, sem ela, a foto padrão.
  // loading="lazy": fotos fora da tela (outros slides, cartões mais abaixo) só baixam quando chegam perto (D-007).
  // `banner`: no carrossel o banner largo tem preferência sobre a capa.
  // `prioridade`: a foto do 1º slide é o maior elemento do Início; carrega na hora e com prioridade alta.
  function imgEvento(e, { alt = "", banner = false, preencher = false, prioridade = false } = {}) {
    const tipo = banner && e.temBanner ? "banner" : "capa";
    const carga = prioridade ? 'fetchpriority="high"' : 'loading="lazy"';
    if (!e.fotoDemo && (e.temImagem || (banner && e.temBanner))) {
      return `<img data-foto-evento="${e.id}" data-foto-tipo="${tipo}" data-foto-padrao="${e.fotoPadrao}" ${preencher ? 'data-preencher="1"' : ""} alt="${UI.esc(alt)}" class="ev-slide-img" ${carga} decoding="async">`;
    }
    return `<img src="${e.fotoPadrao}" alt="${UI.esc(alt)}" class="ev-slide-img is-loaded" ${carga} decoding="async">`;
  }
  function imgAviso(a, alt = "") {
    if (a.temImagem) return `<img data-foto-aviso="${a.id}" data-foto-padrao="${a.fotoPadrao}" alt="${UI.esc(alt)}" loading="lazy" decoding="async">`;
    return `<img src="${a.fotoPadrao}" alt="${UI.esc(alt)}" class="is-loaded" loading="lazy" decoding="async">`;
  }
  // A foto enviada não veio (removida, sem storage): fica a padrão no lugar.
  function usarPadrao(img) {
    if (!img.dataset.fotoPadrao) return false;
    img.src = img.dataset.fotoPadrao;
    img.classList.add("is-loaded");
    return true;
  }
  function carregarFotosEventos(raiz = document) {
    raiz.querySelectorAll("img[data-foto-aviso]").forEach((img) => {
      fotoAviso(Number(img.dataset.fotoAviso))
        .then((url) => { img.addEventListener("load", () => img.classList.add("is-loaded"), { once: true }); img.src = url; })
        .catch(() => usarPadrao(img) || (img.closest("[data-foto-caixa]")?.remove() ?? img.remove()));
    });
    raiz.querySelectorAll("img[data-foto-evento]").forEach((img) => {
      fotoEvento(Number(img.dataset.fotoEvento), img.dataset.fotoTipo || "capa")
        .then((url) => { img.addEventListener("load", () => { ajustarFoto(img, url); img.classList.add("is-loaded"); }, { once: true }); img.src = url; })
        .catch(() => usarPadrao(img) || img.remove());
    });
  }
  function esquecerFoto(id) { ["capa", "banner"].forEach((t) => fotos.delete(`${Number(id)}:${t}`)); }
  function esquecerFotoAviso(id) { fotos.delete(`aviso:${Number(id)}`); }

  Object.assign(App, { fotoEvento, fotoAviso, imgEvento, imgAviso, carregarFotos: carregarFotosEventos, carregarFotosEventos, esquecerFoto, esquecerFotoAviso, eventoView, eventosProximos, minhasInscricoes, inscreverEvento: inscrever, cancelarInscricaoEvento: cancelarInscricao, baixarIcs, adicionarAgenda });
  Object.assign(UI, { fmtMesAno: (d) => { const t = mesAno.format(d); return t.charAt(0).toUpperCase() + t.slice(1); }, fmtDataHora: (iso) => dataHora.format(new Date(iso)) });
})();
