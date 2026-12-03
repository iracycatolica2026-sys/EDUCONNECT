/*
 * EduConnect - módulos do painel: Participantes, Eventos, Inscrições e Relatórios.
 * Todas as telas usam a API (FastAPI) e montam o HTML via DOM (textContent),
 * sem innerHTML, para que dados digitados nunca sejam interpretados como código.
 */
(function () {

    // ------------------------------------------------------------------
    // Utilitários
    // ------------------------------------------------------------------

    function el(tag, props, ...filhos) {
        const e = document.createElement(tag);

        Object.entries(props || {}).forEach(([chave, valor]) => {
            if (valor === undefined || valor === null || valor === false) return;

            if (chave === "class") e.className = valor;
            else if (chave === "value") e.value = valor;
            else if (chave.startsWith("on")) e.addEventListener(chave.slice(2), valor);
            else e.setAttribute(chave, valor === true ? "" : valor);
        });

        filhos.flat().forEach(filho => {
            if (filho === undefined || filho === null || filho === false) return;
            e.append(filho.nodeType ? filho : document.createTextNode(String(filho)));
        });

        return e;
    }

    function mensagemErro(corpo, status) {
        const detalhe = corpo && corpo.detail;

        if (typeof detalhe === "string") return detalhe;

        if (Array.isArray(detalhe)) {
            return detalhe
                .map(item => {
                    const campo = item.loc ? item.loc.slice(1).join(".") : "";
                    return campo ? `${campo}: ${item.msg}` : item.msg;
                })
                .join(" | ");
        }

        return `Erro ${status} ao falar com a API.`;
    }

    async function api(caminho, opcoes) {
        const resposta = await fetch(caminho, {
            headers: { "Content-Type": "application/json" },
            ...(opcoes || {})
        });

        let corpo = null;
        try { corpo = await resposta.json(); } catch (_) { /* sem corpo */ }

        if (!resposta.ok) {
            throw new Error(mensagemErro(corpo, resposta.status));
        }

        return corpo;
    }

    const enviarJSON = (metodo, dados) => ({
        method: metodo,
        body: dados === undefined ? undefined : JSON.stringify(dados)
    });

    function toast(mensagem, tipo) {
        const area = document.getElementById("toast-area");
        const item = el("div", { class: `toast ${tipo || "info"}` }, mensagem);

        area.appendChild(item);
        setTimeout(() => item.classList.add("saindo"), 3800);
        setTimeout(() => item.remove(), 4300);
    }

    function dataHora(valor) {
        const d = new Date(valor);

        return d.toLocaleDateString("pt-BR") + " " +
            d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    }

    const ROTULOS = {
        PLANEJADO: "Planejado",
        ABERTO: "Aberto",
        ENCERRADO: "Encerrado",
        CANCELADO: "Cancelado",
        CONFIRMADA: "Confirmada",
        CANCELADA: "Cancelada"
    };

    function selo(situacao) {
        return el(
            "span",
            { class: `selo selo-${String(situacao).toLowerCase()}` },
            ROTULOS[situacao] || situacao
        );
    }

    function botao(texto, aoClicar, variante) {
        return el(
            "button",
            { type: "button", class: `btn ${variante || "btn-secundario"} btn-pequeno`, onclick: aoClicar },
            texto
        );
    }

    function campo(rotulo, entrada) {
        return el("label", { class: "campo" }, el("span", {}, rotulo), entrada);
    }

    function tabela(colunas, linhas, mensagemVazia) {
        if (linhas.length === 0) {
            return el("p", { class: "empty-message" }, mensagemVazia || "Nenhum registro encontrado.");
        }

        return el(
            "div",
            { class: "tabela-rolagem" },
            el(
                "table",
                { class: "tabela" },
                el("thead", {}, el("tr", {}, colunas.map(c => el("th", {}, c)))),
                el("tbody", {}, linhas.map(l => el("tr", {}, l.map(c => el("td", {}, c)))))
            )
        );
    }

    function painel(titulo, subtitulo, ...conteudo) {
        return el(
            "article",
            { class: "panel painel-modulo" },
            el(
                "div",
                { class: "panel-heading" },
                el("div", {}, el("h2", {}, titulo), subtitulo ? el("p", {}, subtitulo) : null)
            ),
            ...conteudo
        );
    }

    function carregando() {
        return el("p", { class: "empty-message" }, "Carregando...");
    }

    function trocar(container, novo) {
        container.replaceChildren(novo);
    }

    // Executa uma ação da API mostrando o resultado em um aviso
    async function executar(acao, mensagemSucesso) {
        try {
            const resultado = await acao();
            toast(mensagemSucesso || (resultado && resultado.mensagem) || "Operação concluída.", "ok");
            return true;
        } catch (erro) {
            toast(erro.message, "erro");
            return false;
        }
    }

    // ------------------------------------------------------------------
    // Inscrições de um participante (usado em Participantes e Inscrições)
    // ------------------------------------------------------------------

    async function renderInscricoesParticipante(container, idParticipante, aoAlterar) {

        trocar(container, carregando());

        try {
            const dados = await api(`/participantes/${idParticipante}/inscricoes`);

            const linhas = dados.inscricoes.map(i => [
                i.nome_evento,
                `${dataHora(i.data_inicio)} → ${dataHora(i.data_fim)}`,
                selo(i.situacao_evento),
                selo(i.situacao_inscricao),
                i.situacao_inscricao === "CONFIRMADA"
                    ? botao("Cancelar inscrição", async () => {
                        if (!confirm(`Cancelar a inscrição em "${i.nome_evento}"?`)) return;

                        const ok = await executar(
                            () => api(`/inscricoes/${i.id_inscricao}/cancelar`, enviarJSON("PATCH")),
                            "Inscrição cancelada. A vaga foi liberada."
                        );

                        if (ok) {
                            await renderInscricoesParticipante(container, idParticipante, aoAlterar);
                            if (aoAlterar) aoAlterar();
                        }
                    }, "btn-perigo")
                    : "—"
            ]);

            trocar(container, el(
                "div",
                {},
                el("p", { class: "detalhe-titulo" },
                    `${dados.participante.nome} (${dados.participante.email}) — ${dados.total_inscricoes} inscrição(ões)`),
                tabela(
                    ["Evento", "Período", "Evento", "Inscrição", "Ação"],
                    linhas,
                    "Este participante ainda não possui inscrições."
                )
            ));

        } catch (erro) {
            trocar(container, el("p", { class: "empty-message" }, erro.message));
        }
    }

    // ------------------------------------------------------------------
    // PARTICIPANTES
    // ------------------------------------------------------------------

    const Participantes = {

        raiz: document.getElementById("view-participantes"),
        iniciado: false,

        iniciar() {
            const nome = el("input", { type: "text", required: true, minlength: 3, maxlength: 180, placeholder: "Nome completo" });
            const email = el("input", { type: "email", required: true, maxlength: 254, placeholder: "nome@exemplo.com" });

            const formulario = el(
                "form",
                {
                    class: "formulario",
                    onsubmit: async evento => {
                        evento.preventDefault();

                        const ok = await executar(
                            () => api("/participantes/", enviarJSON("POST", {
                                nome: nome.value.trim(),
                                email: email.value.trim()
                            })),
                            "Participante cadastrado com sucesso!"
                        );

                        if (ok) {
                            formulario.reset();
                            this.carregarLista();
                        }
                    }
                },
                campo("Nome", nome),
                campo("E-mail", email),
                el("button", { type: "submit", class: "btn btn-primario" }, "Cadastrar participante")
            );

            this.lista = el("div", {}, carregando());
            this.detalhe = el("div", { class: "detalhe" });

            this.raiz.replaceChildren(
                painel("Novo participante", "O e-mail precisa ser único no sistema.", formulario),
                painel("Participantes cadastrados", "Selecione um participante para ver as inscrições.", this.lista),
                this.painelDetalhe = painel("Inscrições do participante", "", this.detalhe)
            );

            this.painelDetalhe.hidden = true;
            this.iniciado = true;
        },

        async carregarLista() {
            try {
                const participantes = await api("/participantes/");

                const linhas = participantes.map(p => [
                    String(p.id_participante),
                    p.nome,
                    p.email,
                    botao("Ver inscrições", () => {
                        this.painelDetalhe.hidden = false;
                        renderInscricoesParticipante(this.detalhe, p.id_participante);
                        this.painelDetalhe.scrollIntoView({ behavior: "smooth", block: "nearest" });
                    })
                ]);

                trocar(this.lista, tabela(
                    ["ID", "Nome", "E-mail", "Ação"],
                    linhas,
                    "Nenhum participante cadastrado."
                ));
            } catch (erro) {
                trocar(this.lista, el("p", { class: "empty-message" }, erro.message));
            }
        },

        mostrar() {
            if (!this.iniciado) this.iniciar();
            this.carregarLista();
        }
    };

    // ------------------------------------------------------------------
    // EVENTOS
    // ------------------------------------------------------------------

    const Eventos = {

        raiz: document.getElementById("view-eventos"),
        iniciado: false,

        iniciar() {
            const titulo = el("input", { type: "text", required: true, minlength: 3, maxlength: 180, placeholder: "Título do evento" });
            const inicio = el("input", { type: "datetime-local", required: true });
            const fim = el("input", { type: "datetime-local", required: true });
            const capacidade = el("input", { type: "number", required: true, min: 1, step: 1, value: "30" });
            const situacao = el(
                "select", {},
                el("option", { value: "PLANEJADO" }, "Planejado (abrir depois)"),
                el("option", { value: "ABERTO" }, "Aberto para inscrições")
            );

            const formulario = el(
                "form",
                {
                    class: "formulario",
                    onsubmit: async evento => {
                        evento.preventDefault();

                        if (fim.value < inicio.value) {
                            toast("A data final não pode ser anterior à data inicial.", "erro");
                            return;
                        }

                        const ok = await executar(
                            () => api("/eventos/", enviarJSON("POST", {
                                titulo: titulo.value.trim(),
                                data_inicio: inicio.value,
                                data_fim: fim.value,
                                capacidade_maxima: Number(capacidade.value),
                                situacao: situacao.value
                            })),
                            "Evento cadastrado com sucesso!"
                        );

                        if (ok) {
                            formulario.reset();
                            this.carregarLista();
                        }
                    }
                },
                campo("Título", titulo),
                campo("Início", inicio),
                campo("Fim", fim),
                campo("Capacidade máxima", capacidade),
                campo("Situação inicial", situacao),
                el("button", { type: "submit", class: "btn btn-primario" }, "Cadastrar evento")
            );

            this.filtro = el(
                "select",
                { onchange: () => this.carregarLista() },
                el("option", { value: "todos" }, "Todos os eventos"),
                el("option", { value: "disponiveis" }, "Somente disponíveis (abertos e com vaga)")
            );

            this.lista = el("div", {}, carregando());
            this.detalhe = el("div", { class: "detalhe" });

            this.raiz.replaceChildren(
                painel("Novo evento", "Eventos são criados como planejados ou já abertos.", formulario),
                painel(
                    "Eventos",
                    "Abra, encerre ou cancele eventos e consulte os inscritos.",
                    el("div", { class: "barra-filtro" }, campo("Exibir", this.filtro)),
                    this.lista
                ),
                this.painelDetalhe = painel("Participantes do evento", "", this.detalhe)
            );

            this.painelDetalhe.hidden = true;
            this.iniciado = true;
        },

        async carregarLista() {
            try {
                const [eventos, capacidade, disponiveis] = await Promise.all([
                    api("/eventos/"),
                    api("/relatorios/eventos/capacidade"),
                    api("/eventos/disponiveis")
                ]);

                const porId = new Map(capacidade.eventos.map(e => [e.id_evento, e]));
                const idsDisponiveis = new Set(disponiveis.eventos.map(e => e.id_evento));

                const exibidos = this.filtro.value === "disponiveis"
                    ? eventos.filter(e => idsDisponiveis.has(e.id_evento))
                    : eventos;

                const alterar = (rotulo, caminho, sucesso, variante) =>
                    botao(rotulo, async () => {
                        const ok = await executar(() => api(caminho, enviarJSON("PATCH")), sucesso);
                        if (ok) this.carregarLista();
                    }, variante);

                const linhas = exibidos.map(e => {
                    const cap = porId.get(e.id_evento) || {};
                    const acoes = el("div", { class: "acoes" });

                    if (e.situacao === "PLANEJADO") {
                        acoes.append(alterar("Abrir", `/eventos/${e.id_evento}/abrir`, "Evento aberto para inscrições!", "btn-primario"));
                    }
                    if (e.situacao === "ABERTO") {
                        acoes.append(alterar("Encerrar", `/eventos/${e.id_evento}/encerrar`, "Evento encerrado."));
                    }
                    if (e.situacao === "PLANEJADO" || e.situacao === "ABERTO") {
                        acoes.append(alterar("Cancelar", `/eventos/${e.id_evento}/cancelar`, "Evento cancelado.", "btn-perigo"));
                    }
                    acoes.append(botao("Participantes", () => {
                        this.painelDetalhe.hidden = false;
                        this.mostrarParticipantes(e);
                        this.painelDetalhe.scrollIntoView({ behavior: "smooth", block: "nearest" });
                    }));

                    return [
                        String(e.id_evento),
                        e.titulo,
                        `${dataHora(e.data_inicio)} → ${dataHora(e.data_fim)}`,
                        selo(e.situacao),
                        `${cap.total_confirmados ?? 0} / ${e.capacidade_maxima}`,
                        String(cap.vagas_restantes ?? e.capacidade_maxima),
                        acoes
                    ];
                });

                trocar(this.lista, tabela(
                    ["ID", "Título", "Período", "Situação", "Confirmados", "Vagas", "Ações"],
                    linhas,
                    this.filtro.value === "disponiveis"
                        ? "Nenhum evento disponível no momento."
                        : "Nenhum evento cadastrado."
                ));
            } catch (erro) {
                trocar(this.lista, el("p", { class: "empty-message" }, erro.message));
            }
        },

        async mostrarParticipantes(evento) {
            trocar(this.detalhe, carregando());

            try {
                const dados = await api(`/eventos/${evento.id_evento}/participantes`);

                const linhas = dados.participantes.map(p => [
                    p.nome,
                    p.email,
                    selo(p.situacao_inscricao),
                    p.situacao_inscricao === "CONFIRMADA"
                        ? botao("Cancelar inscrição", async () => {
                            if (!confirm(`Cancelar a inscrição de ${p.nome}?`)) return;

                            const ok = await executar(
                                () => api(`/inscricoes/${p.id_inscricao}/cancelar`, enviarJSON("PATCH")),
                                "Inscrição cancelada. A vaga foi liberada."
                            );

                            if (ok) {
                                this.mostrarParticipantes(evento);
                                this.carregarLista();
                            }
                        }, "btn-perigo")
                        : "—"
                ]);

                trocar(this.detalhe, el(
                    "div", {},
                    el("p", { class: "detalhe-titulo" },
                        `${dados.evento.titulo} — ${dados.total_inscricoes} inscrição(ões) registrada(s)`),
                    tabela(["Participante", "E-mail", "Inscrição", "Ação"], linhas, "Este evento ainda não possui inscrições.")
                ));
            } catch (erro) {
                trocar(this.detalhe, el("p", { class: "empty-message" }, erro.message));
            }
        },

        mostrar() {
            if (!this.iniciado) this.iniciar();
            this.carregarLista();
        }
    };

    // ------------------------------------------------------------------
    // INSCRIÇÕES
    // ------------------------------------------------------------------

    const Inscricoes = {

        raiz: document.getElementById("view-inscricoes"),
        iniciado: false,

        iniciar() {
            this.selParticipante = el("select", { required: true });
            this.selEvento = el("select", { required: true });
            this.selConsulta = el("select", {
                onchange: () => {
                    if (this.selConsulta.value) {
                        renderInscricoesParticipante(this.detalhe, Number(this.selConsulta.value), () => this.carregarOpcoes());
                    } else {
                        trocar(this.detalhe, el("p", { class: "empty-message" }, "Selecione um participante."));
                    }
                }
            });

            const formulario = el(
                "form",
                {
                    class: "formulario",
                    onsubmit: async evento => {
                        evento.preventDefault();

                        const ok = await executar(
                            () => api("/inscricoes/", enviarJSON("POST", {
                                id_participante: Number(this.selParticipante.value),
                                id_evento: Number(this.selEvento.value)
                            })),
                            "Inscrição confirmada com sucesso!"
                        );

                        // Recarrega as vagas restantes e a consulta aberta
                        await this.carregarOpcoes();

                        if (ok && this.selConsulta.value) {
                            renderInscricoesParticipante(this.detalhe, Number(this.selConsulta.value), () => this.carregarOpcoes());
                        }
                    }
                },
                campo("Participante", this.selParticipante),
                campo("Evento disponível", this.selEvento),
                el("button", { type: "submit", class: "btn btn-primario" }, "Realizar inscrição")
            );

            this.detalhe = el("div", { class: "detalhe" },
                el("p", { class: "empty-message" }, "Selecione um participante."));

            this.raiz.replaceChildren(
                painel(
                    "Nova inscrição",
                    "Somente eventos abertos e com vaga aparecem na lista. Se a vaga acabar enquanto você escolhe, a API recusa a inscrição.",
                    formulario
                ),
                painel(
                    "Consultar e cancelar inscrições",
                    "Escolha um participante para ver o histórico completo, inclusive cancelamentos.",
                    el("div", { class: "barra-filtro" }, campo("Participante", this.selConsulta)),
                    this.detalhe
                )
            );

            this.iniciado = true;
        },

        async carregarOpcoes() {
            try {
                const [participantes, disponiveis] = await Promise.all([
                    api("/participantes/"),
                    api("/eventos/disponiveis")
                ]);

                const lembrarParticipante = this.selParticipante.value;
                const lembrarEvento = this.selEvento.value;
                const lembrarConsulta = this.selConsulta.value;

                const opcoesParticipantes = participantes.map(p =>
                    el("option", { value: p.id_participante }, `${p.nome} (${p.email})`));

                this.selParticipante.replaceChildren(
                    el("option", { value: "" }, "Selecione..."),
                    ...opcoesParticipantes
                );

                this.selConsulta.replaceChildren(
                    el("option", { value: "" }, "Selecione..."),
                    ...participantes.map(p =>
                        el("option", { value: p.id_participante }, `${p.nome} (${p.email})`))
                );

                this.selEvento.replaceChildren(
                    el("option", { value: "" }, disponiveis.eventos.length ? "Selecione..." : "Nenhum evento disponível"),
                    ...disponiveis.eventos.map(e =>
                        el("option", { value: e.id_evento },
                            `${e.titulo} — ${e.vagas_restantes} vaga(s) restante(s)`))
                );

                // Mantém a escolha anterior somente se ela ainda existir na lista
                const restaurar = (select, valor) => {
                    const existe = Array.from(select.options).some(o => o.value === valor);
                    select.value = existe ? valor : "";
                };

                restaurar(this.selParticipante, lembrarParticipante);
                restaurar(this.selEvento, lembrarEvento);
                restaurar(this.selConsulta, lembrarConsulta);

            } catch (erro) {
                toast(erro.message, "erro");
            }
        },

        mostrar() {
            if (!this.iniciado) this.iniciar();
            this.carregarOpcoes();
        }
    };

    // ------------------------------------------------------------------
    // RELATÓRIOS
    // ------------------------------------------------------------------

    const Relatorios = {

        raiz: document.getElementById("view-relatorios"),
        iniciado: false,

        iniciar() {
            this.blocos = {
                capacidade: el("div", {}, carregando()),
                semInscricoes: el("div", {}, carregando()),
                multiplos: el("div", {}, carregando()),
                esgotados: el("div", {}, carregando())
            };

            this.raiz.replaceChildren(
                painel("Capacidade por evento", "Participantes confirmados e vagas restantes.", this.blocos.capacidade),
                painel("Eventos sem nenhuma inscrição", "Eventos que ainda não receberam inscrições.", this.blocos.semInscricoes),
                painel("Participantes em mais de um evento", "Participantes com inscrições confirmadas em vários eventos.", this.blocos.multiplos),
                painel("Eventos com capacidade esgotada", "Eventos que atingiram o número máximo de confirmados.", this.blocos.esgotados)
            );

            this.iniciado = true;
        },

        async carregar(bloco, caminho, montar) {
            try {
                trocar(bloco, montar(await api(caminho)));
            } catch (erro) {
                trocar(bloco, el("p", { class: "empty-message" }, erro.message));
            }
        },

        mostrar() {
            if (!this.iniciado) this.iniciar();

            this.carregar(this.blocos.capacidade, "/relatorios/eventos/capacidade", d =>
                tabela(
                    ["Evento", "Situação", "Capacidade", "Confirmados", "Vagas restantes"],
                    d.eventos.map(e => [
                        e.titulo,
                        selo(e.situacao),
                        String(e.capacidade_maxima),
                        String(e.total_confirmados),
                        String(e.vagas_restantes)
                    ]),
                    "Nenhum evento cadastrado."
                ));

            this.carregar(this.blocos.semInscricoes, "/relatorios/eventos/sem-inscricoes", d =>
                tabela(
                    ["Evento", "Período", "Situação", "Capacidade"],
                    d.eventos.map(e => [
                        e.titulo,
                        `${dataHora(e.data_inicio)} → ${dataHora(e.data_fim)}`,
                        selo(e.situacao),
                        String(e.capacidade_maxima)
                    ]),
                    "Todos os eventos possuem ao menos uma inscrição."
                ));

            this.carregar(this.blocos.multiplos, "/relatorios/participantes/multiplos-eventos", d =>
                tabela(
                    ["Participante", "E-mail", "Eventos"],
                    d.participantes.map(p => [p.nome, p.email, String(p.total_eventos)]),
                    "Nenhum participante está inscrito em mais de um evento."
                ));

            this.carregar(this.blocos.esgotados, "/relatorios/eventos/capacidade-esgotada", d =>
                tabela(
                    ["Evento", "Período", "Capacidade", "Confirmados"],
                    d.eventos.map(e => [
                        e.titulo,
                        `${dataHora(e.data_inicio)} → ${dataHora(e.data_fim)}`,
                        String(e.capacidade_maxima),
                        String(e.total_confirmados)
                    ]),
                    "Nenhum evento atingiu a capacidade máxima."
                ));
        }
    };

    // ------------------------------------------------------------------
    // Ligação com o menu (o app.js avisa qual página foi aberta)
    // ------------------------------------------------------------------

    const modulos = {
        "Participantes": Participantes,
        "Eventos": Eventos,
        "Inscrições": Inscricoes,
        "Relatórios": Relatorios
    };

    document.addEventListener("educonnect:pagina", evento => {
        const modulo = modulos[evento.detail];
        if (modulo) modulo.mostrar();
    });

})();
