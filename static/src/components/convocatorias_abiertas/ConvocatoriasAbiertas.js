/** @odoo-module **/

import { Component } from '@odoo/owl';

export class ConvocatoriasAbiertas extends Component {
    static template = 'owl.ConvocatoriasAbiertas';
    static props = {
        convocatorias: Array,
    };

    diasRestantes(conv) {
        const cierre = new Date(conv.dtFechaCierre);
        const hoy = new Date();
        hoy.setHours(0, 0, 0, 0);
        return Math.max(Math.ceil((cierre - hoy) / 86400000), 0);
    }

    claseDias(conv) {
        const dias = this.diasRestantes(conv);
        if (dias <= 15) {
            return 'table-danger';
        }
        if (dias <= 45) {
            return 'table-warning';
        }
        return 'table-success';
    }
}
