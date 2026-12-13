/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

const TIPOS_AULA = {docente: "Aula docente", informatica: "Aula de informática", seminario: "Seminario", laboratorio: "Laboratorio"};

export class EspaciosCampus extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.tipos = TIPOS_AULA;
        this.state = useState({aulas: [], laboratorios: [], filtro: "todos", cargando: false, error: ""});
        onWillStart(async () => {
            await this.cargar();
        });
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            this.state.aulas = await this.orm.searchRead("uprofe.aula", [], ["sCod_espacio", "edificio_id", "iPlanta", "iCapacidad", "tipo_aula"], {order: "sCod_espacio asc"});
            this.state.laboratorios = await this.orm.searchRead("uprofe.laboratorio", [], ["sCod_espacio", "edificio_id", "iPlanta", "iCapacidad", "especialidad"], {order: "sCod_espacio asc"});
        } catch (error) {
            this.state.aulas = [];
            this.state.laboratorios = [];
            this.state.error = "No se pudieron cargar los datos. Revisa tus permisos o inténtalo de nuevo.";
        } finally {
            this.state.cargando = false;
        }
    }

    filtrar(filtro) {
        this.state.filtro = filtro;
    }

    async abrir(modelo, id) {
        await this.action.doAction({type: "ir.actions.act_window", name: "Espacio",
            res_model: modelo, res_id: id, views: [[false, "form"]], target: "current"});
    }
}
EspaciosCampus.template = "owl.EspaciosCampus";
registry.category("actions").add("owl.action_EspaciosCampus_js", EspaciosCampus);
