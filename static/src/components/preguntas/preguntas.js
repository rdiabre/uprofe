/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PreguntasComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "encuesta": "", "sin": false};
        this.state = useState({
            ...this.filtrosIniciales, cargando: false, error: "",
            filas: [], encuestas: [],
        });
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead("uprofe.pregunta", [], ["iNum_pregunta", "name", "encuesta_id", "tipo_respuesta_id", "sOpciones", "respuesta_ids"], { order: "encuesta_id, iNum_pregunta, id" });
            this.state.encuestas = await this.orm.searchRead("uprofe.encuesta", [], ["name", "sCod_encuesta"], { order: "name" });
        } catch (error) {
            this.state.error = "No se pudo actualizar la consulta. Revisa tus permisos y vuelve a intentarlo.";
        } finally {
            this.state.cargando = false;
        }
    }

    limpiar() {
        Object.assign(this.state, this.filtrosIniciales);
    }

    get resultados() {
        const texto = this.state.texto.trim().toLowerCase();
        return this.state.filas.filter(fila => {
            const coincide = [fila.name, fila.sOpciones, this.nombre(fila.tipo_respuesta_id)].join(" ").toLowerCase().includes(texto);
            return coincide && ((!this.state.encuesta || fila.encuesta_id[0] === Number(this.state.encuesta)) && (!this.state.sin || !fila.respuesta_ids.length));
        });
    }

    abrir(modelo, id) {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: "uprofe." + modelo,
            res_id: id, views: [[false, "form"]], target: "current",
        });
    }

    relacionados(modelo, campo, id) {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: "uprofe." + modelo,
            views: [[false, "list"], [false, "form"]], target: "current",
            domain: [[campo, "=", id]], context: { ["default_" + campo]: id },
        });
    }

    nombre(valor) { return valor ? valor[1] : "—"; }


}
PreguntasComponente.template = "owl.PreguntasComponente";
registry.category("actions").add("owl.action_PreguntasComponente_js", PreguntasComponente);
