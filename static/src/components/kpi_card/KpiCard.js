/** @odoo-module **/

import { Component } from '@odoo/owl';

export class KpiCard extends Component {
    static template = 'owl.KpiCard';
    static props = {
        titulo: String,
        valor: [Number, String],
        color: { type: String, optional: true },
    };
    static defaultProps = {
        color: 'gris',
    };
}
