/** @odoo-module **/

import { Component, useState, useRef, useSubEnv, onWillStart, onMounted } from '@odoo/owl';
import { registry } from '@web/core/registry';
import { useService } from '@web/core/utils/hooks';
import { FinTabla } from '@uprofe/components/fin_tabla/FinTabla';
import { FinFormulario } from '@uprofe/components/fin_formulario/FinFormulario';

const MODELO = 'uprofe.financiacion';
const CAMPOS = ['name', 'fImporte', 'dFecha_concesion', 'empresa_id', 'proyecto_investigacion_id'];

class GestorFinanciaciones extends Component {
    static template = 'owl.GestorFinanciaciones';
    static components = { FinTabla, FinFormulario };

    setup() {
        this.orm = useService('orm');
        this.notification = useService('notification');

        useSubEnv({
            formatoMoneda: (valor) =>
                new Intl.NumberFormat('es-ES', { style: 'currency', currency: 'EUR' }).format(valor || 0),
        });

        this.state = useState({
            lista: [],
            empresas: [],
            proyectos: [],
            texto: '',
            formulario: false,
            claveFormulario: 0,
        });
        this.caja = useRef('caja');

        onWillStart(async () => {
            await this.cargarDatos();
        });

        onMounted(() => {
            this.caja.el.focus();
        });
    }


    async cargarDatos() {
        this.state.lista = await this.orm.searchRead(MODELO, [], CAMPOS, { order: 'dFecha_concesion desc' });
        this.state.empresas = await this.orm.searchRead('uprofe.empresa', [], ['name'], { order: 'name' });
        this.state.proyectos = await this.orm.searchRead('uprofe.proyecto_investigacion', [], ['name', 'sTitulo'], { order: 'name' });
    }

    async recargarLista() {
        this.state.lista = await this.orm.searchRead(MODELO, [], CAMPOS, { order: 'dFecha_concesion desc' });
    }

    get filtradas() {
        const texto = this.state.texto.trim().toLowerCase();
        if (!texto) {
            return this.state.lista;
        }
        return this.state.lista.filter((f) =>
            (f.name + ' ' + f.empresa_id[1] + ' ' + f.proyecto_investigacion_id[1]).toLowerCase().includes(texto)
        );
    }

    get total() {
        return this.filtradas.reduce((suma, f) => suma + f.fImporte, 0);
    }

    get mayor() {
        return Math.max(0, ...this.filtradas.map((f) => f.fImporte));
    }

    moneda(valor) {
        return this.env.formatoMoneda(valor);
    }

    onBuscar(ev) {
        this.state.texto = ev.target.value;
    }

    nueva() {
        const hoy = new Date();
        const mes = String(hoy.getMonth() + 1).padStart(2, '0');
        const dia = String(hoy.getDate()).padStart(2, '0');
        this.abrirFormulario({
            id: false,
            name: '',
            fImporte: 1000,
            dFecha_concesion: hoy.getFullYear() + '-' + mes + '-' + dia,
            empresa_id: this.state.empresas.length ? this.state.empresas[0].id : false,
            proyecto_investigacion_id: this.state.proyectos.length ? this.state.proyectos[0].id : false,
        });
    }

    editar(fin) {
        this.abrirFormulario({
            id: fin.id,
            name: fin.name,
            fImporte: fin.fImporte,
            dFecha_concesion: fin.dFecha_concesion,
            empresa_id: fin.empresa_id[0],
            proyecto_investigacion_id: fin.proyecto_investigacion_id[0],
        });
    }

    abrirFormulario(financiacion) {
        this.state.claveFormulario++;
        this.state.formulario = financiacion;
    }

    cancelar() {
        this.state.formulario = false;
    }

    async guardar(valores) {
        const { id, ...datos } = valores;
        try {
            if (id) {
                await this.orm.write(MODELO, [id], datos);
            } else {
                await this.orm.create(MODELO, [datos]);
            }
            await this.recargarLista();
            this.state.formulario = false;
            this.notification.add(id ? 'Financiación actualizada' : 'Financiación creada', { type: 'success' });
            return true;
        } catch (error) {
            this.mostrarError(error);
            return false;
        }
    }

    async cambiarImporte(fin, importe) {
        try {
            await this.orm.write(MODELO, [fin.id], { fImporte: importe });
            await this.recargarLista();
            this.notification.add('Importe actualizado', { type: 'success' });
            return true;
        } catch (error) {
            this.mostrarError(error);
            return false;
        }
    }

    async eliminar(fin) {
        if (!window.confirm('¿Eliminar la financiación ' + fin.name + '?')) {
            return;
        }
        try {
            await this.orm.unlink(MODELO, [fin.id]);
            await this.recargarLista();
            this.notification.add('Financiación eliminada', { type: 'success' });
        } catch (error) {
            this.mostrarError(error);
        }
    }

    mostrarError(error) {
        const mensaje = (error && error.data && error.data.message) || (error && error.message) || String(error);
        this.notification.add(mensaje, { type: 'danger', title: 'No se ha podido guardar' });
    }
}

registry.category('actions').add('owl.action_GestorFinanciaciones_js', GestorFinanciaciones);