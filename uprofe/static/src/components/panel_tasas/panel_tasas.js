/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PanelTasasComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.filtrosIniciales = {"texto": "", "tipo": "", "sin": false};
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
            this.state.filas = await this.orm.searchRead("uprofe.tasa", [], ["name", "tipo_tasa_id", "fImporte", "sEstado", "alumno_id", "recibo_ids"], { order: "id desc" });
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
            return coincide && ((!this.state.tipo || fila.tipo_tasa_id[0] === Number(this.state.tipo)) && (!this.state.sin || !fila.recibo_ids.length));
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


    filtrarTipo(id) { this.state.tipo = String(id); }
    importe(lista, estado) {
        return lista.filter(t => !estado || t.sEstado === estado).reduce((s, t) => s + t.fImporte, 0);
    }
    desglose(lista) {
        const total = this.importe(lista);
        return this.state.tipos.map(tipo => {
            const filas = lista.filter(t => t.tipo_tasa_id[0] === tipo.id);
            const importe = this.importe(filas);
            return { id: tipo.id, nombre: this.tipoTasa([tipo.id, tipo.name]), importe,
                cantidad: filas.length, porcentaje: total ? Math.round(100 * importe / total) : 0 };
        }).filter(grupo => grupo.cantidad);
    }
}
PanelTasasComponente.template = "owl.PanelTasasComponente";
registry.category("actions").add("owl.action_PanelTasasComponente_js", PanelTasasComponente);
