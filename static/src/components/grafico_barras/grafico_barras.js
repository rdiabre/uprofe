/** @odoo-module **/

import { Component } from "@odoo/owl";

export class GraficoBarras extends Component {
    static template = "uprofe.GraficoBarras";
    static props = {
        titulo: String,
        datos: Array,
        unidad: { type: String, optional: true },
        onSeleccion: { type: Function, optional: true },
    };
    static defaultProps = { unidad: "" };

    get maximo() {
        return Math.max(1, ...this.props.datos.map((d) => d.valor));
    }

    get total() {
        return this.props.datos.reduce((suma, d) => suma + d.valor, 0);
    }

    get barras() {
        return [...this.props.datos]
            .sort((a, b) => b.valor - a.valor)
            .map((d) => ({
                ...d,
                ancho: Math.round((d.valor * 100) / this.maximo),
                porcentaje: this.total ? Math.round((d.valor * 100) / this.total) : 0,
            }));
    }

    seleccionar(dato) {
        if (this.props.onSeleccion) {
            this.props.onSeleccion(dato);
        }
    }
}
