/** @odoo-module **/
import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

// tramos de la nota (0-10). El orden importa: se toma el primero que cumple
const TRAMOS = [
    { max: 5, etiqueta: "Suspenso", clase: "suspenso", icono: "fa-times" },
    { max: 7, etiqueta: "Aprobado", clase: "aprobado", icono: "fa-check" },
    { max: 9, etiqueta: "Notable", clase: "notable", icono: "fa-star-half-o" },
    { max: Infinity, etiqueta: "Sobresaliente", clase: "sobresaliente", icono: "fa-star" },
];

export class InsigniaNotaField extends Component {
    static template = "uprofe.InsigniaNotaField";
    static props = { ...standardFieldProps };

    get nota() {
        return this.props.record.data[this.props.name] || 0;
    }

    // 0 significa "sin calificar" (así lo usan trabajo_final y defensa_tf)
    get sinCalificar() {
        return !this.nota;
    }

    get notaFormateada() {
        return this.nota.toLocaleString("es-ES", { minimumFractionDigits: 1, maximumFractionDigits: 2 });
    }

    get tramo() {
        return TRAMOS.find((t) => this.nota < t.max);
    }
}

export const insigniaNotaField = {
    component: InsigniaNotaField,
    displayName: "Insignia de nota (UPROFE)",
    supportedTypes: ["float"],
};

registry.category("fields").add("uprofe_insignia_nota", insigniaNotaField);