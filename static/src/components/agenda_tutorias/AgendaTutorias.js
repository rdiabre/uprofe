/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

const { DateTime } = luxon;

export class AgendaTutorias extends Component {
    setup() {
        this.orm = useService("orm");
        this.model = "uprofe.tutoria";
        this.hoy = DateTime.now().toISODate();
        this.state = useState({filas: [], cargando: false, error: ""});
        onWillStart(async () => {
            await this.cargar();
        });
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.filas = await this.orm.searchRead(this.model, [["bAsiste", "=", false]], ["dFecha", "fHoraIni", "sUsuProfesor", "sUsuAlumno", "bTelematico", "sEnlace", "estado"], {order: "dFecha asc"});
        } catch (error) {
            this.state.filas = [];
            this.state.error = "No se pudieron cargar los datos. Revisa tus permisos o inténtalo de nuevo.";
        } finally {
            this.state.cargando = false;
        }
    }

    hora(valor) {
        const horas = Math.floor(valor);
        const minutos = Math.round((valor - horas) * 60);
        return String(horas).padStart(2, "0") + ":" + String(minutos).padStart(2, "0");
    }

    async marcarAsistencia(id) {
        try {
            await this.orm.write(this.model, [id], {bAsiste: true});
            await this.cargar();
        } catch (error) {
            this.state.error = "No se pudo marcar la asistencia.";
        }
    }
}
AgendaTutorias.template = "owl.AgendaTutorias";
registry.category("actions").add("owl.action_AgendaTutorias_js", AgendaTutorias);
