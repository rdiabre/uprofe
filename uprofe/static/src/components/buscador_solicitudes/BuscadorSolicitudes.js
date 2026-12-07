/** @odoo-module **/

import { Component, useState, useRef, onMounted } from '@odoo/owl';

export class BuscadorSolicitudes extends Component {
    static template = 'owl.BuscadorSolicitudes';
    static props = {
        solicitudes: Array,
    };

    setup() {
        this.state = useState({ texto: '' });
        this.caja = useRef('caja');
        onMounted(() => {
            this.caja.el.focus();
        });
    }

    get resultados() {
        const texto = this.state.texto.trim().toLowerCase();
        if (!texto) {
            return this.props.solicitudes.slice(0, 10);
        }
        return this.props.solicitudes.filter((s) =>
            s.name.toLowerCase().includes(texto) ||
            (s.estado_solicitud_id && s.estado_solicitud_id[1].toLowerCase().includes(texto))
        );
    }

    onInput(ev) {
        this.state.texto = ev.target.value;
    }
}
