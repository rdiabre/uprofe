/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class OfertasPracticasComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "estado": "", "remunerada": false};
        this.state = useState({
            ...this.filtrosIniciales, cargando: false, error: "",
            filas: [],
        });
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead("uprofe.oferta_practica", [], ["name", "empresa_id", "iNum_oferta", "iPlazas_disp", "iHoras", "fRemuneracion", "dFecha_inicio", "dFecha_fin", "sEstado"], { order: "dFecha_inicio desc, id desc" });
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
            const coincide = [fila.name, fila.iNum_oferta, this.nombre(fila.empresa_id)].join(" ").toLowerCase().includes(texto);
            return coincide && ((!this.state.estado || fila.sEstado === this.state.estado) && (!this.state.remunerada || fila.fRemuneracion > 0));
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


}
OfertasPracticasComponente.template = "owl.OfertasPracticasComponente";
registry.category("actions").add("owl.action_OfertasPracticasComponente_js", OfertasPracticasComponente);
