/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, useRef } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class EncuestasComponente extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.searchInput = useRef("busqueda");
        this.model = "uprofe.encuesta";
        this.state = useState({filas: [], cargando: false, error: "", texto: ""});
        onWillStart(async () => {
            try {
                
                await this.cargar();
            } catch (error) {
                this.state.error = "No se pudieron cargar los datos. Comprueba los permisos y vuelve a entrar.";
            }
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
            const domain = [["name", "ilike", this.state.texto]];
            
            this.state.filas = await this.orm.searchRead(this.model, domain, ["name", "sCod_encuesta", "sCurso_academico", "profesor_id", "dtFecha_inicio", "dtFecha_fin"], {limit: 100, order: "id desc"});
        } catch (error) {
            this.state.filas = [];
            this.state.error = "No se pudieron cargar los datos. Revisa tus permisos o inténtalo de nuevo.";
        } finally {
            this.state.cargando = false;
        }
    }

    async abrir(id) {
        await this.action.doAction({type: "ir.actions.act_window", name: "Encuestas",
            res_model: this.model, res_id: id, views: [[false, "form"]], target: "current"});
    }

    async verRelacion(id) {
        await this.action.doAction({type: "ir.actions.act_window", name: "Preguntas",
            res_model: "uprofe.pregunta", views: [[false, "list"], [false, "form"]],
            domain: [["encuesta_id", "=", id]], target: "current"});
    }
}
EncuestasComponente.template = "owl.EncuestasComponente";
registry.category("actions").add("owl.action_EncuestasComponente_js", EncuestasComponente);
