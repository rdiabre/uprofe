/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class RecibosComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "metodo": "", "tarde": false};
        this.state = useState({
            ...this.filtrosIniciales, cargando: false, error: "",
            filas: [], metodos: [],
        });
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead("uprofe.recibo", [], ["name", "tasa_id", "metodo_pago_id", "fImporte", "dFecha", "dFecha_limite", "iNumero_plazo"], { order: "dFecha desc, id desc" });
            this.state.metodos = await this.orm.searchRead("uprofe.metodo_pago", [], ["name"], { order: "name" });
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
            const coincide = [fila.name, this.nombre(fila.tasa_id)].join(" ").toLowerCase().includes(texto);
            return coincide && ((!this.state.metodo || fila.metodo_pago_id[0] === Number(this.state.metodo)) && (!this.state.tarde || (fila.dFecha_limite && fila.dFecha > fila.dFecha_limite)));
        });
    }

    abrir(modelo, id) {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: "uprofe." + modelo,
            res_id: id, views: [[false, "form"]], target: "current",
        });
    }

    nombre(valor) { return valor ? valor[1] : "—"; }

    euros(valor) {
        return new Intl.NumberFormat("es-ES", {style: "currency", currency: "EUR"}).format(valor || 0);
    }

    fecha(valor) { return valor ? valor.split("-").reverse().join("/") : "—"; }

    total(lista) { return this.euros(lista.reduce((s, r) => s + r.fImporte, 0)); }
}
RecibosComponente.template = "owl.RecibosComponente";
registry.category("actions").add("owl.action_RecibosComponente_js", RecibosComponente);
