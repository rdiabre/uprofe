/** @odoo-module **/

import { Component } from '@odoo/owl';

export class SolicitudesPorEstado extends Component {
    static template = 'owl.SolicitudesPorEstado';
    static props = {
        solicitudes: Array,
    };

    get grupos() {
        const cuenta = {};
        for (const s of this.props.solicitudes) {
            const estado = s.estado_solicitud_id ? s.estado_solicitud_id[1] : 'Sin estado';
            cuenta[estado] = (cuenta[estado] || 0) + 1;
        }
        const total = this.props.solicitudes.length || 1;
        return Object.entries(cuenta).map(([estado, n]) => ({
            estado: estado,
            n: n,
            porcentaje: Math.round((n * 100) / total),
        }));
    }
}
