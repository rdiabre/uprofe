/** @odoo-module **/

import { Component, useEffect, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

export class OfertaUniversidad extends Component {
    static template = "uprofe.OfertaUniversidad";
    static props = ["record", "readonly?"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            pestana: "plazas", texto: "", soloLibres: false,
            plazas: [], asignaturas: [], cargando: false, error: false,
        });
        this.peticion = 0;
        useEffect(() => {
            this.state.texto = "";
            this.state.soloLibres = false;
            this.cargarOferta();
            return () => { this.peticion++; };
        }, () => [this.props.record.resId]);
    }

    async cargarOferta() {
        const id = this.props.record.resId;
        const peticion = ++this.peticion;
        this.state.error = false;
        this.state.cargando = Boolean(id);
        this.state.plazas = [];
        this.state.asignaturas = [];
        if (!id) {
            return;
        }
        const dominio = [["universidad_id", "=", id]];
        try {
            const [plazas, asignaturas] = await Promise.all([
                this.orm.searchRead("uprofe.plaza_erasmus", dominio, [
                    "cod_plaza", "nivel_estudios_id", "idioma_id", "iDuracion_meses",
                    "iVacantes_libres", "iNum_vacantes",
                ], { order: "cod_plaza" }),
                this.orm.searchRead("uprofe.asignatura_destino", dominio, [
                    "cod_asig_destino", "sName", "idioma_id", "fCreditos_ects",
                ], { order: "cod_asig_destino" }),
            ]);
            if (peticion === this.peticion) {
                this.state.plazas = plazas;
                this.state.asignaturas = asignaturas;
            }
        } catch {
            if (peticion === this.peticion) {
                this.state.error = true;
            }
        } finally {
            if (peticion === this.peticion) {
                this.state.cargando = false;
            }
        }
    }

    get vacantes() {
        return this.state.plazas.reduce((total, plaza) => total + plaza.iVacantes_libres, 0);
    }

    get filas() {
        const plazas = this.state.pestana === "plazas";
        const consulta = this.state.texto.trim().toLocaleLowerCase();
        const datos = plazas ? this.state.plazas : this.state.asignaturas;
        return datos.filter((fila) => {
            if (plazas && this.state.soloLibres && !fila.iVacantes_libres) {
                return false;
            }
            const nombre = plazas ? fila.cod_plaza : `${fila.cod_asig_destino} ${fila.sName}`;
            const idioma = fila.idioma_id?.[1] || "";
            const nivel = fila.nivel_estudios_id?.[1] || "";
            return `${nombre} ${idioma} ${nivel}`.toLocaleLowerCase().includes(consulta);
        });
    }

    seleccionar(pestana) {
        this.state.pestana = pestana;
        this.state.texto = "";
    }

    abrir(fila) {
        const modelo = this.state.pestana === "plazas" ? "uprofe.plaza_erasmus" : "uprofe.asignatura_destino";
        return this.action.doAction({
            type: "ir.actions.act_window",
            name: _t("Detalle de la oferta Erasmus"),
            res_model: modelo,
            res_id: fila.id,
            views: [[false, "form"]],
        });
    }
}

registry.category("view_widgets").add("uprofe_oferta_universidad", { component: OfertaUniversidad });
