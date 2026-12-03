
document.addEventListener("DOMContentLoaded", () => {
    const links = document.querySelectorAll("[data-page]");
    const pageTitle = document.querySelector(".topbar h1");

    links.forEach((link) => {
        link.addEventListener("click", (event) => {
            event.preventDefault();

            const page = link.dataset.page;

            if (!page) return;

            links.forEach((item) => {
                item.classList.remove("active");
            });

            const menuLink = document.querySelector(
                `.nav-link[data-page="${page}"]`
            );

            if (menuLink) {
                menuLink.classList.add("active");
            }

            if (pageTitle) {
                pageTitle.textContent = page;
            }

            if (page !== "Visão geral") {
                alert(
                    `O módulo "${page}" será implementado nas próximas etapas.`
                );
            }
        });
    });

    console.log("EduConnect: interface carregada com sucesso.");
});
