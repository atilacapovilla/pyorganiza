(() => {
    const list = document.getElementById("course-note-list");
    if (!list || !list.querySelector("[data-id]")) return;

    const status = document.getElementById("note-order-status");
    const selectedOrder = document.getElementById("selected-note-order");
    const items = () => Array.from(list.querySelectorAll("[data-id]"));
    let previousItems = items();
    let saving = false;
    let sortable;

    function showStatus(message, error = false) {
        status.hidden = false;
        status.textContent = message;
        status.classList.toggle("text-danger", error);
        status.classList.toggle("text-muted", !error);
    }

    async function saveOrder() {
        const currentItems = items();
        if (currentItems.every((item, index) => item === previousItems[index])) return;

        saving = true;
        if (sortable) sortable.option("disabled", true);
        list.setAttribute("aria-busy", "true");
        showStatus("Salvando ordem...");

        try {
            const response = await fetch(list.dataset.reorderUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value,
                },
                body: JSON.stringify({
                    note_ids: currentItems.map(item => Number(item.dataset.id)),
                }),
            });
            if (!response.ok || response.redirected) throw new Error("Falha ao salvar");
            const result = await response.json();
            if (!result.success) throw new Error("Resposta inválida");

            currentItems.forEach((item, index) => {
                item.querySelector(".course-note-order").textContent = `#${index + 1}`;
                if (selectedOrder && selectedOrder.dataset.noteId === item.dataset.id) {
                    selectedOrder.textContent = index + 1;
                }
            });
            previousItems = currentItems;
            showStatus("Ordem salva.");
        } catch (error) {
            previousItems.forEach(item => list.appendChild(item));
            showStatus("Não foi possível salvar a ordem. Tente novamente ou atualize a página.", true);
        } finally {
            saving = false;
            list.removeAttribute("aria-busy");
            if (sortable) sortable.option("disabled", false);
        }
    }

    // Evita sair da página antes de concluir a gravação.
    list.addEventListener("click", event => {
        if (saving || event.target.closest(".course-note-handle")) event.preventDefault();
    });

    list.addEventListener("keydown", event => {
        const handle = event.target.closest(".course-note-handle");
        if (!handle || !["ArrowUp", "ArrowDown"].includes(event.key)) return;
        event.preventDefault();
        if (saving) return;
        const item = handle.closest("[data-id]");
        const sibling = event.key === "ArrowUp" ? item.previousElementSibling : item.nextElementSibling;
        if (!sibling) return;
        if (event.key === "ArrowUp") list.insertBefore(item, sibling);
        else list.insertBefore(sibling, item);
        handle.focus();
        saveOrder();
    });

    if (typeof Sortable !== "undefined") {
        sortable = Sortable.create(list, {
            animation: 150,
            handle: ".course-note-handle",
            draggable: ".course-note-item",
            ghostClass: "course-note-ghost",
            onEnd: saveOrder,
        });
    } else {
        showStatus("Arrastar indisponível. Use as setas do teclado na alça para reordenar.", true);
    }
})();
