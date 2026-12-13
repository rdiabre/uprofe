/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class RespuestasAlumnosComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "encuesta": "", "pregunta": ""};
        this.state = useState({
            ...this.filtrosIniciales, cargando: false, error: "",
            filas: [], encuestas: [], preguntas: [],
        });
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead("uprofe.respuesta_alumno", [], ["name", "alumno_id", "pregunta_id"], { order: "id desc" });
            this.state.encuestas = await this.orm.searchRead("uprofe.encuesta", [], ["name", "sCod_encuesta"], { order: "name" });
            this.state.preguntas = await this.orm.searchRead("uprofe.pregunta", [], ["name", "encuesta_id", "iNum_pregunta"], { order: "encuesta_id, iNum_pregunta, id" });
            this.indice = {};
            for (const p of this.state.preguntas) this.indice[p.id] = p.encuesta_id;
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
            const coincide = [this.nombre(fila.alumno_id), fila.name].join(" ").toLowerCase().includes(texto);
            return coincide && ((!this.state.encuesta || this.indice[fila.pregunta_id[0]]?.[0] === Number(this.state.encuesta)) && (!this.state.pregunta || fila.pregunta_id[0] === Number(this.state.pregunta)));
        });
    }

    abrir(modelo, id) {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: "uprofe." + modelo,
            res_id: id, views: [[false, "form"]], target: "current",
        });
    }

    nombre(valor) { return valor ? valor[1] : "—"; }


    cambiarEncuesta(ev) {
        this.state.encuesta = ev.target.value;
        this.state.pregunta = "";
    }
    get disponibles() {
        return this.state.preguntas.filter(p => !this.state.encuesta ||
            p.encuesta_id[0] === Number(this.state.encuesta));
    }
    encuestaDe(fila) { return this.nombre(this.indice[fila.pregunta_id[0]]); }

}
RespuestasAlumnosComponente.template = "owl.RespuestasAlumnosComponente";
registry.category("actions").add("owl.action_RespuestasAlumnosComponente_js", RespuestasAlumnosComponente);
