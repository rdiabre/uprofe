
/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MODELO = "maintenance.equipment";

export class BuscadorObjetos extends Component {
    static template = "uprofe.BuscadorObjetos";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            cargando: true,
            objetos: [],
            busqueda: "",
            tipo: "todos",
            estado: "todos",
        });

        onWillStart(async () => {
            await this.cargarObjetos();
        });
    }

    // Recuperar los objetos inventariables
    async cargarObjetos() {
        this.state.cargando = true;

        try {
            this.state.objetos = await this.orm.searchRead(
                MODELO,
                [
                    ["sTipo_objeto", "in", ["mobiliario", "equipo"]]
                ],
                [
                    "name",
                    "sTipo_objeto",
                    "state",
                    "serial_no",
                    "category_id",
                ],
                {
                    order: "name asc",
                    limit: 500,
                }
            );
        } catch (error) {
            this.notification.add(
                "No se pudieron cargar los objetos inventariables.",
                { type: "danger" }
            );
        } finally {
            this.state.cargando = false;
        }
    }

    // Resultados filtrados
    get objetosFiltrados() {
        const texto = this.state.busqueda.trim().toLowerCase();

        return this.state.objetos.filter((objeto) => {
            const coincideTipo =
                this.state.tipo === "todos" ||
                objeto.sTipo_objeto === this.state.tipo;

            const coincideEstado =
                this.state.estado === "todos" ||
                objeto.state === this.state.estado;

            const contenido = [
                objeto.name,
                objeto.serial_no,
                objeto.category_id
                    ? objeto.category_id[1]
                    : "",
            ].join(" ").toLowerCase();

            const coincideBusqueda =
                !texto || contenido.includes(texto);

            return coincideTipo && coincideEstado && coincideBusqueda;
        });
    }

    // Contadores
    get totalObjetos() {
        return this.state.objetos.length;
    }

    get totalMobiliario() {
        return this.state.objetos.filter(
            (objeto) => objeto.sTipo_objeto === "mobiliario"
        ).length;
    }

    get totalEquipos() {
        return this.state.objetos.filter(
            (objeto) => objeto.sTipo_objeto === "equipo"
        ).length;
    }

    // Etiquetas de tipo y estado
    obtenerTipo(tipo) {
        const tipos = {
            mobiliario: "Mobiliario",
            equipo: "Equipo",
        };

        return tipos[tipo] || tipo || "-";
    }

    obtenerEstado(estado) {
        const estados = {
            nuevo: "Nuevo",
            seminuevo: "Seminuevo",
            desgastado: "Desgastado",
            averiado: "Averiado",
            desaparecido: "Desaparecido",
        };

        return estados[estado] || estado || "-";
    }

    claseEstado(estado) {
        const clases = {
            nuevo: "bg-success",
            seminuevo: "bg-primary",
            desgastado: "bg-warning text-dark",
            averiado: "bg-danger",
            desaparecido: "bg-dark",
        };

        return clases[estado] || "bg-secondary";
    }

    // Actualizar búsqueda y filtros
    onBusqueda(ev) {
        this.state.busqueda = ev.target.value;
    }

    onTipoChange(ev) {
        this.state.tipo = ev.target.value;
    }

    onEstadoChange(ev) {
        this.state.estado = ev.target.value;
    }

    limpiarFiltros() {
        this.state.busqueda = "";
        this.state.tipo = "todos";
        this.state.estado = "todos";
    }

    // Abrir ficha del objeto
    abrirFicha(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Objeto inventariable",
            res_model: MODELO,
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add(
    "uprofe.action_buscador_objetos",
    BuscadorObjetos
);
