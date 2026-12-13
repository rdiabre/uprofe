/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class AforoEventoField extends Component {
    static template = "uprofe.AforoEventoField";
    static props = { ...standardFieldProps };

    get aforo() {
        return this.props.record.data[this.props.name] || 0;
    }

    get confirmados() {
        return this.props.record.data.inscripcion_ids.records.filter((r) => r.data.estado === "confirmado").length;
    }

    get porcentaje() {
        return this.aforo ? Math.min(100, Math.round((this.confirmados * 100) / this.aforo)) : 0;
    }

    get nivel() {
        if (this.porcentaje >= 90) {
            return "lleno";
        }
        return this.porcentaje >= 50 ? "medio" : "bajo";
    }
}

export const aforoEventoField = {
    component: AforoEventoField,
    displayName: "Aforo del evento (UPROFE)",
    supportedTypes: ["integer"],
};

registry.category("fields").add("uprofe_aforo_evento", aforoEventoField);
