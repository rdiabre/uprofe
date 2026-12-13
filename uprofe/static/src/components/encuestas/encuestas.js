/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, useRef } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class EncuestasComponente extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.searchInput = useRef("busqueda");
        this.model = "uprofe.encuesta";
        this.state = useState({
            filas: [], cargando: false, error: "", texto: "",
            editando: false, fechaFin: "", guardando: false, aviso: "", mensaje: "",
        });
        onWillStart(() => this.cargar());
    }

    editar(fila) {
        this.state.editando = fila.id;
        this.state.fechaFin = fila.dtFecha_fin;
        this.state.aviso = "";
        this.state.mensaje = "";
    }

    cancelar() {
        this.state.editando = false;
        this.state.fechaFin = "";
        this.state.aviso = "";
    }

    async guardar(fila) {
        if (this.state.guardando || this.state.editando !== fila.id) return;
        // Las dos fechas se reciben en formato AAAA-MM-DD.
        if (!this.state.fechaFin || this.state.fechaFin < fila.dtFecha_inicio) {
            this.state.aviso = "Elige una fecha igual o posterior al inicio.";
            return;
        }
        this.state.guardando = true;
        this.state.aviso = "";
        try {
            await this.orm.write(this.model, [fila.id], {dtFecha_fin: this.state.fechaFin});
            fila.dtFecha_fin = this.state.fechaFin;
            this.cancelar();
            this.state.mensaje = "Fecha de cierre actualizada para " + fila.sCod_encuesta + ".";
        } catch (error) {
            this.state.aviso = "No se pudo guardar. Comprueba la fecha y tus permisos.";
        } finally {
            this.state.guardando = false;
        }
    }

    async buscar() {
        if (this.state.editando || this.state.cargando) return;
        this.state.mensaje = "";
        this.state.texto = this.searchInput.el.value.trim();
        await this.cargar();
    }

    async cargar() {
        this.state.cargando = true;
        this.state.error = "";
        try {
            const domain = ["|", ["name", "ilike", this.state.texto],
                ["sCod_encuesta", "ilike", this.state.texto]];
            
            this.state.filas = await this.orm.searchRead(this.model, domain, ["name", "sCod_encuesta", "sCurso_academico", "profesor_id", "dtFecha_inicio", "dtFecha_fin"], {limit: 100, order: "id desc"});
        } catch (error) {
            this.state.filas = [];
            this.state.error = "No se pudieron cargar los datos. Revisa tus permisos o inténtalo de nuevo.";
        } finally {
            this.state.cargando = false;
        }
    }

    async abrir(id) {
        await this.action.doAction({type: "ir.actions.act_window", name: "Encuestas",
            res_model: this.model, res_id: id, views: [[false, "form"]], target: "current"});
    }

    async verRelacion(id) {
        await this.action.doAction({type: "ir.actions.act_window", name: "Preguntas",
            res_model: "uprofe.pregunta", views: [[false, "list"], [false, "form"]],
            domain: [["encuesta_id", "=", id]], target: "current"});
    }
}
EncuestasComponente.template = "owl.EncuestasComponente";
registry.category("actions").add("owl.action_EncuestasComponente_js", EncuestasComponente);
