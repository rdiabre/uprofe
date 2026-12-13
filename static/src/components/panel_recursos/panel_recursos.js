
/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MODELO = "maintenance.equipment";

const ESTADOS = [
    { valor: "nuevo", nombre: "Nuevo" },
    { valor: "seminuevo", nombre: "Seminuevo" },
    { valor: "desgastado", nombre: "Desgastado" },
    { valor: "averiado", nombre: "Averiado" },
    { valor: "desaparecido", nombre: "Desaparecido" },
];

export class PanelRecursos extends Component {
    static template = "uprofe.PanelRecursos";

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

    // Cargar objetos inventariables
    async cargarObjetos() {
        this.state.cargando = true;

        try {
            this.state.objetos = await this.orm.searchRead(
                MODELO,
                [
                    ["sTipo_objeto", "in", ["mobiliario", "equipo"]],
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
                "No se pudieron cargar los recursos inventariables.",
                { type: "danger" }
            );
        } finally {
            this.state.cargando = false;
        }
    }

    // Indicadores generales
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

    get totalAveriados() {
        return this.state.objetos.filter(
            (objeto) => objeto.state === "averiado"
        ).length;
    }

    get totalDesaparecidos() {
        return this.state.objetos.filter(
            (objeto) => objeto.state === "desaparecido"
        ).length;
    }

    get totalCriticos() {
        return this.totalAveriados + this.totalDesaparecidos;
    }

    // Distribución por estado
    get resumenEstados() {
        return ESTADOS.map((estado) => {
            const cantidad = this.state.objetos.filter(
                (objeto) => objeto.state === estado.valor
            ).length;

            const porcentaje = this.totalObjetos
                ? Math.round((cantidad / this.totalObjetos) * 100)
                : 0;

            return {
                ...estado,
                cantidad,
                porcentaje,
            };
        });
    }

    // Filtrado de objetos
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
                objeto.category_id ? objeto.category_id[1] : "",
            ].join(" ").toLowerCase();

            const coincideBusqueda =
                !texto || contenido.includes(texto);

            return coincideTipo && coincideEstado && coincideBusqueda;
        });
    }

    obtenerTipo(tipo) {
        return tipo === "mobiliario" ? "Mobiliario" : "Equipo";
    }

    obtenerEstado(estado) {
        const encontrado = ESTADOS.find(
            (elemento) => elemento.valor === estado
        );

        return encontrado ? encontrado.nombre : estado || "-";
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

    async actualizar() {
        await this.cargarObjetos();
    }
}

registry.category("actions").add(
    "uprofe.action_panel_recursos",
    PanelRecursos
);
