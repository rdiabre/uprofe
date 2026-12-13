import { Component, useState, useRef, onMounted } from '@odoo/owl';

export class FinFormulario extends Component {
    static template = 'owl.FinFormulario';
    static props = {
        financiacion: Object,
        empresas: Array,
        proyectos: Array,
        onGuardar: Function,
        onCancelar: Function,
    };

    setup() {
        this.state = useState({ form: { ...this.props.financiacion }, guardando: false });
        this.codigo = useRef('codigo');
        onMounted(() => {
            this.codigo.el.focus();
        });
    }

    get titulo() {
        return this.props.financiacion.id ? 'Editar financiación' : 'Nueva financiación';
    }

    get esValido() {
        const f = this.state.form;
        return Boolean(f.name.trim() && f.fImporte > 0 && f.dFecha_concesion && f.empresa_id && f.proyecto_investigacion_id);
    }

    cambiarTexto(campo, ev) {
        this.state.form[campo] = ev.target.value;
    }

    cambiarNumero(campo, ev) {
        this.state.form[campo] = parseFloat(ev.target.value) || false;
    }

    async guardar() {
        if (!this.esValido || this.state.guardando) {
            return;
        }
        this.state.guardando = true;
        const correcto = await this.props.onGuardar({ ...this.state.form, name: this.state.form.name.trim() });
        if (!correcto) {
            this.state.guardando = false;
        }
    }
}