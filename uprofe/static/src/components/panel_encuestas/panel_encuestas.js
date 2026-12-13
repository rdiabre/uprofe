/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PanelEncuestasComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "curso": "", "sin": false};
        this.state = useState({
            ...this.filtrosIniciales, cargando: false, error: "",
            filas: [], preguntas: [],
        });
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead("uprofe.encuesta", [], ["name", "sCod_encuesta", "profesor_id", "sCurso_academico", "pregunta_ids", "dtFecha_inicio", "dtFecha_fin"], { order: "dtFecha_inicio desc, id desc" });
            this.state.preguntas = await this.orm.searchRead("uprofe.pregunta", [], ["encuesta_id", "respuesta_ids"], { order: "id" });
            this.resumir();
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
            const coincide = [fila.name, fila.sCod_encuesta, this.nombre(fila.profesor_id)].join(" ").toLowerCase().includes(texto);
            return coincide && ((!this.state.curso || fila.sCurso_academico === this.state.curso) && (!this.state.sin || !fila.respuestas));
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

    fecha(valor) { return valor ? valor.split("-").reverse().join("/") : "—"; }


    get cursos() {
        return [...new Set(this.state.filas.map(e => e.sCurso_academico))].sort().reverse();
    }
    suma(lista, campo) { return lista.reduce((total, e) => total + e[campo], 0); }
    resumir() {
        const grupos = {};
        for (const p of this.state.preguntas) {
            const id = p.encuesta_id[0];
            if (!grupos[id]) grupos[id] = { contestadas: 0, respuestas: 0 };
            grupos[id].respuestas += p.respuesta_ids.length;
            if (p.respuesta_ids.length) grupos[id].contestadas++;
        }
        for (const fila of this.state.filas) {
            Object.assign(fila, grupos[fila.id] || { contestadas: 0, respuestas: 0 });
            fila.total = fila.pregunta_ids.length;
            fila.porcentaje = fila.total ? Math.round(100 * fila.contestadas / fila.total) : 0;
        }
    }
}
PanelEncuestasComponente.template = "owl.PanelEncuestasComponente";
registry.category("actions").add("owl.action_PanelEncuestasComponente_js", PanelEncuestasComponente);
