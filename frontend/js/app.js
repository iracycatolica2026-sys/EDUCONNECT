
document.addEventListener("DOMContentLoaded", () => {

    const API = "";

    // Elementos dos indicadores
    const totalParticipantes = document.getElementById("total-participantes");
    const totalEventos = document.getElementById("total-eventos");
    const totalConfirmadas = document.getElementById("total-confirmadas");
    const totalVagas = document.getElementById("total-vagas");

    // Elementos do resumo
    const eventosAbertos = document.getElementById("eventos-abertos");
    const eventosPlanejados = document.getElementById("eventos-planejados");
    const eventosEncerrados = document.getElementById("eventos-encerrados");
    const eventosCancelados = document.getElementById("eventos-cancelados");

    // Lista de eventos
    const listaEventos = document.getElementById("lista-proximos-eventos");

    // Formatação numérica
    function formatarNumero(valor) {
        return Number(valor || 0).toLocaleString("pt-BR");
    }

    // Formatação de data
    function formatarData(data) {
        return new Date(data).toLocaleDateString("pt-BR", {
            day: "2-digit",
            month: "short"
        }).replace(".", "").toUpperCase();
    }

    // Formatação de horário
    function formatarHorario(data) {
        return new Date(data).toLocaleTimeString("pt-BR", {
            hour: "2-digit",
            minute: "2-digit"
        });
    }

    // Consulta segura à API
    async function consultarAPI(endpoint) {
        const resposta = await fetch(`${API}${endpoint}`);

        if (!resposta.ok) {
            throw new Error(`Falha ao consultar ${endpoint}: ${resposta.status}`);
        }

        return resposta.json();
    }

    // Atualiza os indicadores
    function atualizarIndicadores(participantes, eventos, capacidade) {

        const confirmadas = capacidade.eventos.reduce(
            (total, evento) => total + Number(evento.total_confirmados || 0),
            0
        );

        // Considera disponíveis somente as vagas de eventos abertos
        const vagas = capacidade.eventos.reduce(
            (total, evento) => {
                if (evento.situacao === "ABERTO") {
                    return total + Number(evento.vagas_restantes || 0);
                }
                return total;
            },
            0
        );

        totalParticipantes.textContent = formatarNumero(participantes.length);
        totalEventos.textContent = formatarNumero(eventos.length);
        totalConfirmadas.textContent = formatarNumero(confirmadas);
        totalVagas.textContent = formatarNumero(vagas);
    }

    // Atualiza o resumo de situações
    function atualizarResumo(eventos) {

        const contar = (situacao) =>
            eventos.filter(evento => evento.situacao === situacao).length;

        eventosAbertos.textContent = formatarNumero(contar("ABERTO"));
        eventosPlanejados.textContent = formatarNumero(contar("PLANEJADO"));
        eventosEncerrados.textContent = formatarNumero(contar("ENCERRADO"));
        eventosCancelados.textContent = formatarNumero(contar("CANCELADO"));
    }

    // Cria os elementos da lista de eventos
    function criarElemento(tag, classe, texto) {
        const elemento = document.createElement(tag);

        if (classe) elemento.className = classe;
        if (texto !== undefined) elemento.textContent = texto;

        return elemento;
    }

    // Mostra os próximos eventos
    function atualizarListaEventos(eventos) {

        listaEventos.replaceChildren();

        const agora = new Date();

        const proximos = eventos
            .filter(evento => {
                const dataFim = new Date(evento.data_fim);

                return (
                    dataFim >= agora &&
                    ["ABERTO", "PLANEJADO"].includes(evento.situacao)
                );
            })
            .sort((a, b) =>
                new Date(a.data_inicio) - new Date(b.data_inicio)
            )
            .slice(0, 5);

        if (proximos.length === 0) {
            listaEventos.appendChild(
                criarElemento(
                    "p",
                    "empty-message",
                    "Não há próximos eventos cadastrados."
                )
            );
            return;
        }

        proximos.forEach(evento => {

            const item = criarElemento("div", "event-item");

            const data = new Date(evento.data_inicio);

            const caixaData = criarElemento("div", "date-box");

            caixaData.appendChild(
                criarElemento(
                    "strong",
                    "",
                    data.toLocaleDateString("pt-BR", { day: "2-digit" })
                )
            );

            caixaData.appendChild(
                criarElemento(
                    "span",
                    "",
                    data.toLocaleDateString("pt-BR", {
                        month: "short"
                    }).replace(".", "").toUpperCase()
                )
            );

            const informacoes = criarElemento("div", "event-info");

            informacoes.appendChild(
                criarElemento("strong", "", evento.titulo)
            );

            informacoes.appendChild(
                criarElemento(
                    "span",
                    "",
                    `${formatarHorario(evento.data_inicio)} – ${formatarHorario(evento.data_fim)}`
                )
            );

            const situacoes = {
                ABERTO: "Aberto",
                PLANEJADO: "Planejado"
            };

            const classeStatus = evento.situacao === "ABERTO"
                ? "event-status open"
                : "event-status planned";

            const status = criarElemento(
                "span",
                classeStatus,
                situacoes[evento.situacao] || evento.situacao
            );

            item.appendChild(caixaData);
            item.appendChild(informacoes);
            item.appendChild(status);

            listaEventos.appendChild(item);
        });
    }

    // Carrega os dados reais do banco através da API
    async function carregarPainel() {

        try {

            const [participantes, eventos, capacidade] = await Promise.all([
                consultarAPI("/participantes/"),
                consultarAPI("/eventos/"),
                consultarAPI("/relatorios/eventos/capacidade")
            ]);

            atualizarIndicadores(participantes, eventos, capacidade);
            atualizarResumo(eventos);
            atualizarListaEventos(eventos);

            console.log("Painel atualizado com dados reais do EduConnect.");

        } catch (erro) {

            console.error("Erro ao carregar painel:", erro);

            totalParticipantes.textContent = "—";
            totalEventos.textContent = "—";
            totalConfirmadas.textContent = "—";
            totalVagas.textContent = "—";

            listaEventos.replaceChildren();

            listaEventos.appendChild(
                criarElemento(
                    "p",
                    "empty-message",
                    "Não foi possível carregar os dados. Verifique a conexão com a API."
                )
            );
        }
    }

    // Páginas do painel: nome no menu -> elemento da tela
    const telas = {
        "Visão geral": "view-visao-geral",
        "Participantes": "view-participantes",
        "Eventos": "view-eventos",
        "Inscrições": "view-inscricoes",
        "Relatórios": "view-relatorios"
    };

    // Exibe a tela escolhida e avisa os módulos para carregarem os dados
    function mostrarPagina(page) {

        Object.entries(telas).forEach(([nome, id]) => {
            const tela = document.getElementById(id);
            if (tela) tela.hidden = (nome !== page);
        });

        const breadcrumb = document.getElementById("breadcrumb");
        if (breadcrumb) {
            breadcrumb.textContent =
                page === "Visão geral" ? "EduConnect / Painel" : `EduConnect / ${page}`;
        }

        if (page === "Visão geral") {
            carregarPainel();
        } else {
            document.dispatchEvent(
                new CustomEvent("educonnect:pagina", { detail: page })
            );
        }
    }

    // Navegação do menu
    const links = document.querySelectorAll("[data-page]");
    const pageTitle = document.querySelector(".topbar h1");

    links.forEach(link => {

        link.addEventListener("click", event => {

            event.preventDefault();

            const page = link.dataset.page;

            links.forEach(item => item.classList.remove("active"));

            const menuLink = document.querySelector(
                `.nav-link[data-page="${page}"]`
            );

            if (menuLink) {
                menuLink.classList.add("active");
            }

            if (pageTitle) {
                pageTitle.textContent = page;
            }

            mostrarPagina(page);
        });
    });

    // Inicia o painel
    carregarPainel();

});
