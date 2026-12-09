/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class PanelPracticasComponente extends Component {
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            cargando: true, error: "", acuerdos: [], ofertas: [], empresas: 0,
            texto: "", tutor: "", estado: "", soloSinSeguimiento: true,
        });
        onWillStart(() => this.cargar());
    }

    // Leemos los datos con los permisos del usuario, sin modificar los modelos.
    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            const [acuerdos, ofertas, empresas] = await Promise.all([
                this.orm.searchRead("uprofe.acuerdo", [], [
                    "name", "alumno_id", "tutor_interno_id", "estado_acuerdo_id",
                    "dFecha_inicio", "dFecha_fin", "seguimiento_ids",
                ], { order: "dFecha_inicio desc, id desc" }),
                this.orm.searchRead("uprofe.oferta_practica", [["sEstado", "=", "abierta"]],
                    ["iPlazas_disp"]),
                this.orm.searchCount("uprofe.empresa", []),
            ]);
            this.state.acuerdos = acuerdos;
            this.state.ofertas = ofertas;
            this.state.empresas = empresas;
        } catch (error) {
            this.state.error = "No se ha podido cargar el panel. Comprueba los permisos de empresas, ofertas y acuerdos e inténtalo de nuevo.";
        } finally {
            this.state.cargando = false;
        }
    }

    // Las cifras resumen todos los registros consultados, no solo las filas filtradas.
    get plazas() {
        return this.state.ofertas.reduce((total, oferta) => total + (oferta.iPlazas_disp || 0), 0);
    }

    get sinSeguimiento() {
        return this.state.acuerdos.filter((acuerdo) => !acuerdo.seguimiento_ids.length).length;
    }

    get porcentajeConSeguimiento() {
        const total = this.state.acuerdos.length;
        return total ? Math.round((total - this.sinSeguimiento) * 100 / total) : 0;
    }

    // Los Many2one recibidos por searchRead tienen la forma [id, nombre].
    get tutores() {
        const tutores = new Map();
        for (const acuerdo of this.state.acuerdos) {
            const tutor = acuerdo.tutor_interno_id;
            if (tutor) tutores.set(tutor[0], { id: tutor[0], nombre: tutor[1] });
        }
        return [...tutores.values()].sort((a, b) => a.nombre.localeCompare(b.nombre));
    }

    get estados() {
        const grupos = new Map();
        for (const acuerdo of this.state.acuerdos) {
            const relacion = acuerdo.estado_acuerdo_id;
            const id = relacion ? relacion[0] : 0;
            if (!grupos.has(id)) grupos.set(id, {
                id, nombre: relacion ? relacion[1] : "Sin estado", cantidad: 0,
            });
            grupos.get(id).cantidad++;
        }
        const total = this.state.acuerdos.length || 1;
        return [...grupos.values()].map((grupo) => ({
            ...grupo, porcentaje: Math.round(grupo.cantidad * 100 / total),
        })).sort((a, b) => b.cantidad - a.cantidad);
    }

    get acuerdosFiltrados() {
        const texto = this.state.texto.trim().toLocaleLowerCase();
        return this.state.acuerdos.filter((acuerdo) => {
            if (this.state.soloSinSeguimiento && acuerdo.seguimiento_ids.length) return false;
            if (this.state.tutor && (!acuerdo.tutor_interno_id || acuerdo.tutor_interno_id[0] !== Number(this.state.tutor))) return false;
            const estadoId = acuerdo.estado_acuerdo_id ? acuerdo.estado_acuerdo_id[0] : 0;
            if (this.state.estado !== "" && estadoId !== Number(this.state.estado)) return false;
            const alumno = acuerdo.alumno_id ? acuerdo.alumno_id[1] : "";
            return !texto || `${acuerdo.name || ""} ${alumno}`.toLocaleLowerCase().includes(texto);
        });
    }

    limpiarFiltros() {
        this.state.texto = "";
        this.state.tutor = "";
        this.state.estado = "";
        this.state.soloSinSeguimiento = false;
    }

    seleccionarEstado(id) {
        this.limpiarFiltros();
        this.state.estado = String(id);
    }

    mostrarSinSeguimiento() {
        this.limpiarFiltros();
        this.state.soloSinSeguimiento = true;
    }

    fecha(valor) {
        if (!valor) return "—";
        return valor.split("-").reverse().join("/");
    }

    abrirLista(modelo, nombre, dominio = []) {
        return this.action.doAction({
            type: "ir.actions.act_window", name: nombre, res_model: modelo,
            domain: dominio, views: [[false, "list"], [false, "form"]],
        });
    }

    abrirEmpresas() { return this.abrirLista("uprofe.empresa", "Empresas"); }
    abrirOfertas() { return this.abrirLista("uprofe.oferta_practica", "Ofertas abiertas", [["sEstado", "=", "abierta"]]); }
    abrirPlazas() { return this.abrirLista("uprofe.oferta_practica", "Ofertas abiertas con plazas", [["sEstado", "=", "abierta"], ["iPlazas_disp", ">", 0]]); }

    abrirAcuerdo(id) {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: "uprofe.acuerdo", res_id: id,
            views: [[false, "form"]],
        });
    }

    abrirSeguimientos(id) {
        return this.action.doAction({
            type: "ir.actions.act_window", name: "Seguimientos de prácticas",
            res_model: "uprofe.seguimiento_practica", domain: [["acuerdo_id", "=", id]],
            context: { default_acuerdo_id: id }, views: [[false, "list"], [false, "form"]],
        });
    }
}

PanelPracticasComponente.template = "owl.PanelPracticasComponente";
registry.category("actions").add("owl.action_PanelPracticasComponente_js", PanelPracticasComponente);
