/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class VacantesErasmus extends Component {
    static template = "uprofe.VacantesErasmus";
    static props = { ...standardFieldProps };

    get libres() {
        return this.props.record.data[this.props.name] || 0;
    }

    get total() {
        return this.props.record.data.iNum_vacantes || 0;
    }

    get etiqueta() {
        if (!this.libres) {
            return "Sin vacantes";
        }
        return `${this.libres} de ${this.total} libres`;
    }
}

registry.category("fields").add("uprofe_vacantes_erasmus", {
    component: VacantesErasmus,
    supportedTypes: ["integer"],
    fieldDependencies: [{ name: "iNum_vacantes", type: "integer" }],
});
