/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class SeguimientosPracticasComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "acuerdo": "", "sin": false};
        this.state = useState({
            ...this.filtrosIniciales, cargando: false, error: "",
            filas: [], acuerdos: [],
        });
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead("uprofe.seguimiento_practica", [], ["name", "acuerdo_id", "tutor_externo_id", "dFecha_emision", "fCalificacion_parcial", "sComentarios"], { order: "dFecha_emision desc, id desc" });
            this.state.acuerdos = await this.orm.searchRead("uprofe.acuerdo", [], ["name"], { order: "name" });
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
            const coincide = [fila.name, this.nombre(fila.acuerdo_id), this.nombre(fila.tutor_externo_id), fila.sComentarios].join(" ").toLowerCase().includes(texto);
            return coincide && ((!this.state.acuerdo || fila.acuerdo_id[0] === Number(this.state.acuerdo)) && (!this.state.sin || !(fila.sComentarios || "").trim()));
        });
    }

    abrir(modelo, id) {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: "uprofe." + modelo,
            res_id: id, views: [[false, "form"]], target: "current",
        });
    }

    nombre(valor) { return valor ? valor[1] : "—"; }

    fecha(valor) { return valor ? valor.split("-").reverse().join("/") : "—"; }


}
SeguimientosPracticasComponente.template = "owl.SeguimientosPracticasComponente";
registry.category("actions").add("owl.action_SeguimientosPracticasComponente_js", SeguimientosPracticasComponente);
