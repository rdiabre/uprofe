
/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MODELO_INCIDENCIA = "maintenance.request";
const MODELO_OBJETO = "maintenance.equipment";

export class PanelIncidencias extends Component {
    static template = "uprofe.PanelIncidencias";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            cargando: true,
            incidencias: [],
            busqueda: "",
            etapaId: "todas",
        });

        onWillStart(async () => {
            await this.cargarIncidencias();
        });
    }

    // Recuperar incidencias de objetos UPROFE
    async cargarIncidencias() {
        this.state.cargando = true;

        try {
            // Obtener los objetos inventariables de UPROFE
            const objetos = await this.orm.searchRead(
                MODELO_OBJETO,
                [
                    ["sTipo_objeto", "in", ["mobiliario", "equipo"]],
                ],
                ["name", "sTipo_objeto", "state"],
                { limit: 500 }
            );

            if (!objetos.length) {
                this.state.incidencias = [];
                return;
            }

            const idsObjetos = objetos.map((objeto) => objeto.id);

            // Obtener las incidencias correctivas asociadas
            const registros = await this.orm.searchRead(
                MODELO_INCIDENCIA,
                [
                    ["maintenance_type", "=", "corrective"],
                    ["equipment_id", "in", idsObjetos],
                ],
                [
                    "codigo_incidencia",
                    "name",
                    "stage_id",
                    "equipment_id",
                    "request_date",
                    "fCoste_relacionado",
                ],
                {
                    order: "request_date desc, id desc",
                    limit: 500,
                }
            );

            this.state.incidencias = registros.map((registro) => ({
                id: registro.id,
                nombre: registro.codigo_incidencia || "Sin código",
                asunto: registro.name || "Sin asunto",
                etapaId: registro.stage_id ? registro.stage_id[0] : false,
                etapa: registro.stage_id ? registro.stage_id[1] : "Sin etapa",
                objeto: registro.equipment_id
                    ? registro.equipment_id[1]
                    : "Sin objeto",
                fecha: registro.request_date,
                coste: registro.fCoste_relacionado || 0,
            }));

        } catch (error) {
            this.mostrarError(error);
        } finally {
            this.state.cargando = false;
        }
    }

    // Totales
    get totalIncidencias() {
        return this.state.incidencias.length;
    }

    get costeTotal() {
        return this.state.incidencias.reduce(
            (total, incidencia) => total + incidencia.coste,
            0
        );
    }

    get costeMedio() {
        if (!this.totalIncidencias) {
            return 0;
        }

        return this.costeTotal / this.totalIncidencias;
    }

    // Resumen agrupado por etapa
    get resumenEtapas() {
        const grupos = new Map();

        for (const incidencia of this.state.incidencias) {
            const id = incidencia.etapaId || "sin_etapa";

            if (!grupos.has(id)) {
                grupos.set(id, {
                    id,
                    nombre: incidencia.etapa,
                    cantidad: 0,
                    coste: 0,
                });
            }

            const grupo = grupos.get(id);
            grupo.cantidad++;
            grupo.coste += incidencia.coste;
        }

        return [...grupos.values()].sort(
            (a, b) => b.cantidad - a.cantidad
        );
    }

    // Aplicar búsqueda y filtro
    get incidenciasFiltradas() {
        const texto = this.state.busqueda.trim().toLowerCase();

        return this.state.incidencias.filter((incidencia) => {
            const coincideEtapa =
                this.state.etapaId === "todas" ||
                String(incidencia.etapaId) === this.state.etapaId;

            const contenido = [
                incidencia.nombre,
                incidencia.asunto,
                incidencia.etapa,
                incidencia.objeto,
            ].join(" ").toLowerCase();

            const coincideBusqueda =
                !texto || contenido.includes(texto);

            return coincideEtapa && coincideBusqueda;
        });
    }

    onBusqueda(ev) {
        this.state.busqueda = ev.target.value;
    }

    onEtapaChange(ev) {
        this.state.etapaId = ev.target.value;
    }

    // Formatear importes
    formatearMoneda(valor) {
        return new Intl.NumberFormat("es-ES", {
            style: "currency",
            currency: "EUR",
        }).format(valor);
    }

    formatearFecha(fecha) {
        if (!fecha) {
            return "-";
        }

        const [anyo, mes, dia] = fecha.split("-");
        return `${dia}/${mes}/${anyo}`;
    }

    // Abrir el formulario de una incidencia
    abrirIncidencia(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Incidencia",
            res_model: MODELO_INCIDENCIA,
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    // Actualizar los datos
    async actualizar() {
        await this.cargarIncidencias();
    }

    limpiarFiltros() {
        this.state.busqueda = "";
        this.state.etapaId = "todas";
    }

    mostrarError(error) {
        const mensaje =
            (error && error.data && error.data.message) ||
            (error && error.message) ||
            String(error);

        this.notification.add(mensaje, {
            title: "Error",
            type: "danger",
        });
    }
}

registry.category("actions").add(
    "uprofe.action_panel_incidencias",
    PanelIncidencias
);
