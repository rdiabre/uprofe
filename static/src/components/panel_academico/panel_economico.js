/** @odoo-module **/
import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { TarjetaKpi } from "../tarjeta_kpi/tarjeta_kpi";
import { GraficoBarras } from "../grafico_barras/grafico_barras";

// 9.5 -> "9:30"  (igual que el widget float_time)
function formatearHora(valor) {
    const horas = Math.floor(valor);
    const minutos = Math.round((valor - horas) * 60);
    return `${horas}:${String(minutos).padStart(2, "0")}`;
}

export class PanelAcademico extends Component {
    static template = "uprofe.PanelAcademico";
    static components = { TarjetaKpi, GraficoBarras };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({ cargando: true, datos: null, busqueda: "" });
        onWillStart(() => this.cargarDatos());
    }

    async cargarDatos() {
        this.state.cargando = true;
        try {
            const hoy = new Date().toISOString().slice(0, 10);
            const sinNota = [["fCalificacion", "=", 0]];
            const [alumnos, titulaciones, planes, trabajos, pendientes, defensas, trabajosTit] = await Promise.all([
                this.orm.searchCount("uprofe.alumno", []),
                this.orm.searchCount("uprofe.titulacion", []),
                this.orm.searchCount("uprofe.plan_estudio", []),
                this.orm.searchCount("uprofe.trabajo_final", []),
                this.orm.searchCount("uprofe.defensa_tf", sinNota),
                this.orm.searchRead(
                    "uprofe.defensa_tf",
                    [["dFecha", ">=", hoy], ...sinNota],
                    ["sNum_defensa", "dFecha", "fHora", "trabajo_final_id", "alumno_id", "tribunal_tf_id", "espacio_id"],
                    { order: "dFecha asc, fHora asc", limit: 50 }
                ),
                this.orm.searchRead("uprofe.trabajo_final", [], ["titulacion_id"]),
            ]);
            // trabajos por titulación (se cuentan aquí, sin tocar el modelo)
            const porTit = {};
            for (const t of trabajosTit) {
                const [id, nombre] = t.titulacion_id || [0, "Sin titulación"];
                porTit[id] = porTit[id] || { id, etiqueta: nombre, valor: 0, color: id % 6 };
                porTit[id].valor += 1;
            }
            this.state.datos = {
                hoy,
                kpis: [
                    { clave: "alumnos", titulo: "Alumnos", valor: alumnos, icono: "fa-graduation-cap", color: "primary", modelo: "uprofe.alumno", dominio: [] },
                    { clave: "titulaciones", titulo: "Titulaciones", valor: titulaciones, icono: "fa-university", color: "info", modelo: "uprofe.titulacion", dominio: [] },
                    { clave: "planes", titulo: "Planes de estudio", valor: planes, icono: "fa-book", color: "success", modelo: "uprofe.plan_estudio", dominio: [] },
                    { clave: "trabajos", titulo: "Trabajos finales", valor: trabajos, icono: "fa-file-text-o", color: "warning", modelo: "uprofe.trabajo_final", dominio: [] },
                    { clave: "pendientes", titulo: "Defensas sin calificar", valor: pendientes, icono: "fa-hourglass-half", color: "danger", modelo: "uprofe.defensa_tf", dominio: sinNota },
                ],
                por_titulacion: Object.values(porTit),
                defensas: defensas.map((d) => ({ ...d, hora: formatearHora(d.fHora) })),
            };
        } catch {
            this.state.datos = null;
            this.notification.add("No se han podido cargar los datos del panel.", { type: "danger" });
        } finally {
            this.state.cargando = false;
        }
    }

    async actualizar() {
        await this.cargarDatos();
        if (this.state.datos) {
            this.notification.add("Panel actualizado.", { type: "success" });
        }
    }

    // próximas defensas filtradas por el buscador
    get defensas() {
        const texto = this.state.busqueda.trim().toLowerCase();
        return this.state.datos.defensas.filter((d) => {
            const campos = [d.sNum_defensa, d.alumno_id && d.alumno_id[1], d.trabajo_final_id && d.trabajo_final_id[1],
                            d.tribunal_tf_id && d.tribunal_tf_id[1], d.espacio_id && d.espacio_id[1]];
            return !texto || campos.some((c) => c && c.toLowerCase().includes(texto));
        });
    }

    esHoy(defensa) {
        return defensa.dFecha === this.state.datos.hoy;
    }

    limpiarBusqueda() {
        this.state.busqueda = "";
    }

    abrirLista(nombre, modelo, dominio) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: nombre,
            res_model: modelo,
            domain: dominio,
            views: [[false, "list"], [false, "form"]],
        });
    }

    abrirKpi(kpi) {
        this.abrirLista(kpi.titulo, kpi.modelo, kpi.dominio);
    }

    abrirTitulacion(barra) {
        this.abrirLista(`Trabajos finales: ${barra.etiqueta}`, "uprofe.trabajo_final", [["titulacion_id", "=", barra.id]]);
    }

    abrirDefensa(defensa) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "uprofe.defensa_tf",
            res_id: defensa.id,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("uprofe.panel_academico", PanelAcademico);