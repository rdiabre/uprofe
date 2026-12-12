import { Component } from '@odoo/owl';

export class FinTabla extends Component {
    static template = 'owl.FinTabla';
    static props = {
        financiaciones: Array,
        onEditar: Function,
        onEliminar: Function,
        onCambiarImporte: Function,
    };

    moneda(valor) {
        return this.env.formatoMoneda(valor);
    }

    fecha(iso) {
        if (!iso) {
            return '—';
        }
        const partes = iso.split('-');
        return partes[2] + '/' + partes[1] + '/' + partes[0];
    }

    async guardarImporte(ev, fin) {
        const valor = parseFloat(ev.target.value);
        if (Number.isNaN(valor) || valor === fin.fImporte) {
            ev.target.value = fin.fImporte;
            return;
        }
        const correcto = await this.props.onCambiarImporte(fin, valor);
        if (!correcto) {
            ev.target.value = fin.fImporte;
        }
    }
}