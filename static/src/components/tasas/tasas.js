/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class TasasComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "estado": "", "tipo": ""};
        this.state = useState({
            ...this.filtrosIniciales, cargando: false, error: "",
            filas: [], tipos: [],
        });
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead("uprofe.tasa", [], ["name", "alumno_id", "sEstado", "fImporte", "tipo_tasa_id", "iCantidad_plazos", "recibo_ids"], { order: "id desc" });
            const recibos = await this.orm.searchRead("uprofe.recibo", [], ["tasa_id", "fImporte"]);
            // Sumamos en céntimos para evitar diferencias al restar importes decimales.
            const pagos = {};
            for (const recibo of recibos) {
                const id = recibo.tasa_id[0];
                pagos[id] = (pagos[id] || 0) + Math.round(recibo.fImporte * 100);
            }
            for (const tasa of this.state.filas) {
                const pagado = pagos[tasa.id] || 0;
                const saldo = Math.round(tasa.fImporte * 100) - pagado;
                tasa.pagado = pagado / 100;
                tasa.pendiente = Math.max(saldo, 0) / 100;
                tasa.exceso = Math.max(-saldo, 0) / 100;
            }
            this.state.tipos = await this.orm.searchRead("uprofe.tipo_tasa", [], ["name"], { order: "id" });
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
            const coincide = [fila.name, this.nombre(fila.alumno_id)].join(" ").toLowerCase().includes(texto);
            return coincide && ((!this.state.estado || fila.sEstado === this.state.estado) && (!this.state.tipo || fila.tipo_tasa_id[0] === Number(this.state.tipo)));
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

    euros(valor) {
        return new Intl.NumberFormat("es-ES", {style: "currency", currency: "EUR"}).format(valor || 0);
    }

    tipoTasa(valor) {
        const tipo = this.state.tipos.find(t => t.id === valor[0]);
        const etiquetas = {matriculacion: "Matriculación", expedicion: "Expedición de títulos o certificados",
            servicios: "Servicios complementarios", pruebas: "Pruebas o exámenes"};
        return tipo ? etiquetas[tipo.name] || tipo.name : valor[1];
    }


}
TasasComponente.template = "owl.TasasComponente";
registry.category("actions").add("owl.action_TasasComponente_js", TasasComponente);
