/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, useRef } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class CatalogoBiblioteca extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.searchInput = useRef("busqueda");
        this.model = "uprofe.libro";
        this.state = useState({filas: [], cargando: false, error: "", texto: ""});
        onWillStart(async () => {
            await this.cargar();
        });
    }

    async buscar() {
        this.state.texto = this.searchInput.el.value.trim();
        await this.cargar();
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            const domain = ["|", ["name", "ilike", this.state.texto], ["sAutor", "ilike", this.state.texto]];
            this.state.filas = await this.orm.searchRead(this.model, domain, ["name", "sAutor", "sIsbn", "ejemplares_disponibles", "ejemplares_totales", "estado"], {limit: 100, order: "name asc"});
        } catch (error) {
            this.state.filas = [];
            this.state.error = "No se pudieron cargar los datos. Revisa tus permisos o inténtalo de nuevo.";
        } finally {
            this.state.cargando = false;
        }
    }

    async abrir(id) {
        await this.action.doAction({type: "ir.actions.act_window", name: "Libros",
            res_model: this.model, res_id: id, views: [[false, "form"]], target: "current"});
    }
}
CatalogoBiblioteca.template = "owl.CatalogoBiblioteca";
registry.category("actions").add("owl.action_CatalogoBiblioteca_js", CatalogoBiblioteca);
