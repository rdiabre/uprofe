/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

const { DateTime } = luxon;

export class GestorPrestamos extends Component {
    setup() {
        this.orm = useService("orm");
        this.model = "uprofe.prestamo";
        this.state = useState({filas: [], activos: 0, devueltos: 0, retrasados: 0, cargando: false, error: ""});
        onWillStart(async () => {
            await this.cargar();
        });
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.activos = await this.orm.searchCount(this.model, [["estado", "=", "activo"]]);
            this.state.devueltos = await this.orm.searchCount(this.model, [["estado", "=", "devuelto"]]);
            this.state.retrasados = await this.orm.searchCount(this.model, [["estado", "=", "retrasado"]]);
            this.state.filas = await this.orm.searchRead(this.model, [["dFechaDevolucion", "=", false]], ["sNumPrestamo", "alumno_id", "libro_id", "dFechaLimite", "estado"], {order: "dFechaLimite asc"});
        } catch (error) {
            this.state.filas = [];
            this.state.error = "No se pudieron cargar los datos. Revisa tus permisos o inténtalo de nuevo.";
        } finally {
            this.state.cargando = false;
        }
    }

    async devolver(id) {
        try {
            await this.orm.write(this.model, [id], {dFechaDevolucion: DateTime.now().toISODate()});
            await this.cargar();
        } catch (error) {
            this.state.error = "No se pudo registrar la devolución.";
        }
    }
}
GestorPrestamos.template = "owl.GestorPrestamos";
registry.category("actions").add("owl.action_GestorPrestamos_js", GestorPrestamos);
