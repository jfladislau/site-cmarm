/* ============================================================
   ACERVO DOS MECÂNICOS DE ARMAMENTO
   Comportamentos: menu, filtros do acervo, contato e ano atual
   ============================================================ */
(() => {
  "use strict";

  /* ---------- Menu mobile ---------- */
  const header = document.querySelector(".site-header");
  const navToggle = document.querySelector(".nav-toggle");

  if (header && navToggle) {
    const fecharMenu = () => {
      header.classList.remove("nav-open");
      navToggle.setAttribute("aria-expanded", "false");
      navToggle.setAttribute("aria-label", "Abrir menu");
    };

    navToggle.addEventListener("click", () => {
      const aberto = header.classList.toggle("nav-open");
      navToggle.setAttribute("aria-expanded", String(aberto));
      navToggle.setAttribute("aria-label", aberto ? "Fechar menu" : "Abrir menu");
    });

    header.querySelectorAll(".site-nav a").forEach((link) => {
      link.addEventListener("click", fecharMenu);
    });

    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape" && header.classList.contains("nav-open")) {
        fecharMenu();
        navToggle.focus();
      }
    });
  }

  /* ---------- Ano atual no rodapé ---------- */
  document.querySelectorAll("[data-ano]").forEach((el) => {
    el.textContent = new Date().getFullYear();
  });

  /* ---------- Filtros do acervo ---------- */
  const grade = document.querySelector("[data-acervo]");

  if (grade) {
    const cards = Array.from(grade.querySelectorAll(".doc-card"));
    const campoBusca = document.querySelector("[data-busca]");
    const chips = Array.from(document.querySelectorAll("[data-filtro]"));
    const resultado = document.getElementById("resultado");
    const vazio = document.getElementById("vazio");
    const limpar = document.querySelector("[data-limpar]");
    const params = new URLSearchParams(window.location.search);

    let categoria = params.get("categoria") || "todos";
    let termo = params.get("q") || "";

    const normalizar = (texto) =>
      texto
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .replace(/\s+/g, " ")
        .trim();

    const categoriaValida = chips.some((chip) => chip.dataset.filtro === categoria);
    if (!categoriaValida) {
      categoria = "todos";
    }

    if (campoBusca && termo) {
      campoBusca.value = termo;
    }

    // Contagens automáticas a partir dos cards
    const totais = {};
    cards.forEach((card) => {
      const cat = card.dataset.categoria;
      totais[cat] = (totais[cat] || 0) + 1;
    });

    chips.forEach((chip) => {
      const contador = chip.querySelector("span");
      if (!contador) return;
      const filtro = chip.dataset.filtro;
      contador.textContent = filtro === "todos" ? cards.length : totais[filtro] || 0;
    });

    const atualizarChips = () => {
      chips.forEach((chip) => {
        const ativo = chip.dataset.filtro === categoria;
        chip.classList.toggle("is-active", ativo);
        chip.setAttribute("aria-pressed", String(ativo));
      });
    };

    const atualizarUrl = () => {
      const query = new URLSearchParams();
      if (termo.trim()) query.set("q", termo.trim());
      if (categoria !== "todos") query.set("categoria", categoria);

      const busca = query.toString();
      try {
        history.replaceState(null, "", busca ? `?${busca}` : window.location.pathname);
      } catch (erro) {
        /* Alguns navegadores bloqueiam replaceState em file:// */
      }
    };

    const aplicarFiltros = (sincronizarUrl = true) => {
      const alvo = normalizar(termo);
      let visiveis = 0;

      cards.forEach((card) => {
        const combinaCategoria =
          categoria === "todos" || card.dataset.categoria === categoria;
        const combinaTexto =
          !alvo || normalizar(card.textContent).includes(alvo);
        const mostrar = combinaCategoria && combinaTexto;

        card.hidden = !mostrar;
        if (mostrar) visiveis += 1;
      });

      if (resultado) {
        resultado.textContent =
          visiveis === 1
            ? "1 documento encontrado"
            : `${visiveis} documentos encontrados`;
      }

      if (vazio) {
        vazio.hidden = visiveis !== 0;
      }

      if (sincronizarUrl) {
        atualizarUrl();
      }
    };

    chips.forEach((chip) => {
      chip.addEventListener("click", () => {
        categoria = chip.dataset.filtro;
        atualizarChips();
        aplicarFiltros();
      });
    });

    if (campoBusca) {
      campoBusca.addEventListener("input", () => {
        termo = campoBusca.value;
        aplicarFiltros();
      });
    }

    if (limpar) {
      limpar.addEventListener("click", () => {
        termo = "";
        categoria = "todos";
        if (campoBusca) {
          campoBusca.value = "";
          campoBusca.focus();
        }
        atualizarChips();
        aplicarFiltros();
      });
    }

    atualizarChips();
    aplicarFiltros(false);
  }

  /* ---------- Formulário de contato (mailto) ---------- */
  const formulario = document.querySelector("[data-form-contato]");

  if (formulario) {
    formulario.addEventListener("submit", (evento) => {
      evento.preventDefault();

      const dados = new FormData(formulario);
      const nome = String(dados.get("nome") || "").trim();
      const email = String(dados.get("email") || "").trim();
      const assunto = String(dados.get("assunto") || "Contato").trim();
      const mensagem = String(dados.get("mensagem") || "").trim();

      const corpo = [
        `Nome: ${nome}`,
        `E-mail: ${email}`,
        "",
        mensagem,
      ].join("\n");

      const destino = formulario.getAttribute("data-email") || "acervo@exemplo.com";
      window.location.href =
        `mailto:${destino}` +
        `?subject=${encodeURIComponent(`[Acervo] ${assunto}`)}` +
        `&body=${encodeURIComponent(corpo)}`;

      const aviso = document.querySelector("[data-aviso-form]");
      if (aviso) {
        aviso.hidden = false;
      }
    });
  }

  /* ---------- Revelação suave ao rolar ---------- */
  const semMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const alvos = document.querySelectorAll("[data-reveal]");

  if (!semMovimento && "IntersectionObserver" in window && alvos.length) {
    const observador = new IntersectionObserver(
      (entradas) => {
        entradas.forEach((entrada) => {
          if (entrada.isIntersecting) {
            entrada.target.classList.add("is-visible");
            observador.unobserve(entrada.target);
          }
        });
      },
      { threshold: 0.1, rootMargin: "0px 0px -40px 0px" }
    );

    alvos.forEach((alvo) => observador.observe(alvo));
    document.documentElement.classList.add("reveal-ready");
  }
})();
