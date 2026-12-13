/** @odoo-module **/

import { registry } from '@web/core/registry';
import { Component, onWillStart, useState } from '@odoo/owl';
import { useService } from '@web/core/utils/hooks';

const ETIQUETAS_ESTADO_EQUIPO = {
    nuevo: 'Nuevo',
    seminuevo: 'Seminuevo',
    desgastado: 'Desgastado',
    averiado: 'Averiado',
    desaparecido: 'Desaparecido',
};

class PanelPrestamosEquipo extends Component {
    static template = 'uprofe.PanelPrestamosEquipo';

    setup() {
        this.orm = useService('orm');
        this.action = useService('action');
        this.notification = useService('notification');

        this.state = useState({
            cargando: true,
            error: null,

            prestamos: [],

            totalEquipos: 0,
            equiposDisponibles: 0,
            prestamosActivos: 0,
            prestamosDevueltos: 0,

            busqueda: '',
            filtroEstado: 'todos',

            devolviendoId: false,
        });

        onWillStart(async () => {
            await this.cargarDatos();
        });
    }

    async cargarDatos() {
        this.state.cargando = true;
        this.state.error = null;

        try {
            const [prestamos, equipos] = await Promise.all([
                this.orm.searchRead(
                    'uprofe.prestamo.equipo',
                    [],
                    [
                        'name',
                        'equipo_id',
                        'alumno_id',
                        'dFecha_prestamo',
                        'dFecha_devolucion',
                    ]
                ),

                this.orm.searchRead(
                    'maintenance.equipment',
                    [['sTipo_objeto', '=', 'equipo']],
                    ['name', 'state']
                ),
            ]);

            const equiposPorId = new Map(
                equipos.map(equipo => [equipo.id, equipo])
            );

            this.state.prestamos = prestamos.map(prestamo => {
                const equipoId = Array.isArray(prestamo.equipo_id)
                    ? prestamo.equipo_id[0]
                    : false;

                const equipo = equiposPorId.get(equipoId);

                return {
                    id: prestamo.id,
                    codigo: prestamo.name || 'Sin código',

                    equipoId,
                    equipoNombre: equipo?.name || 'Equipo no disponible',
                    equipoEstado: equipo?.state || false,
                    equipoEstadoTexto:
                        ETIQUETAS_ESTADO_EQUIPO[equipo?.state] || 'Sin estado',

                    alumnoNombre: Array.isArray(prestamo.alumno_id)
                        ? prestamo.alumno_id[1]
                        : 'Sin alumno',

                    fechaPrestamo: prestamo.dFecha_prestamo,
                    fechaDevolucion: prestamo.dFecha_devolucion,

                    activo: !prestamo.dFecha_devolucion,
                };
            });

            const prestamosActivos = this.state.prestamos.filter(
                prestamo => prestamo.activo
            );

            const equiposPrestados = new Set(
                prestamosActivos.map(prestamo => prestamo.equipoId)
            );

            this.state.totalEquipos = equipos.length;

            this.state.prestamosActivos = prestamosActivos.length;

            this.state.prestamosDevueltos =
                this.state.prestamos.length - prestamosActivos.length;

            this.state.equiposDisponibles = equipos.filter(equipo => {
                const estadoNoDisponible = [
                    'averiado',
                    'desaparecido',
                ].includes(equipo.state);

                return (
                    !estadoNoDisponible &&
                    !equiposPrestados.has(equipo.id)
                );
            }).length;

        } catch (error) {
            this.state.error =
                error.message || 'No se pudieron cargar los préstamos.';
        } finally {
            this.state.cargando = false;
        }
    }

    get prestamosFiltrados() {
        const busqueda = this.state.busqueda.trim().toLowerCase();

        return this.state.prestamos.filter(prestamo => {
            const coincideTexto = !busqueda || [
                prestamo.codigo,
                prestamo.equipoNombre,
                prestamo.alumnoNombre,
            ].some(valor =>
                String(valor || '').toLowerCase().includes(busqueda)
            );

            const coincideEstado =
                this.state.filtroEstado === 'todos' ||
                (this.state.filtroEstado === 'activo' && prestamo.activo) ||
                (this.state.filtroEstado === 'devuelto' && !prestamo.activo);

            return coincideTexto && coincideEstado;
        });
    }

    async registrarDevolucion(prestamo) {
        if (!prestamo.activo || this.state.devolviendoId) {
            return;
        }

        this.state.devolviendoId = prestamo.id;

        try {
            await this.orm.call(
                'uprofe.prestamo.equipo',
                'action_registrar_devolucion',
                [[prestamo.id]]
            );

            this.notification.add(
                `Se ha registrado la devolución de ${prestamo.equipoNombre}.`,
                { type: 'success' }
            );

            await this.cargarDatos();

        } catch (error) {
            this.notification.add(
                error.message || 'No se ha podido registrar la devolución.',
                { type: 'danger' }
            );
        } finally {
            this.state.devolviendoId = false;
        }
    }

    async nuevoPrestamo() {
        await this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Nuevo préstamo',
            res_model: 'uprofe.prestamo.equipo',
            views: [[false, 'form']],
            target: 'new',
        }, {
            onClose: () => this.cargarDatos(),
        });
    }

    async abrirPrestamo(prestamo) {
        await this.action.doAction({
            type: 'ir.actions.act_window',
            name: prestamo.codigo,
            res_model: 'uprofe.prestamo.equipo',
            res_id: prestamo.id,
            views: [[false, 'form']],
            target: 'new',
        }, {
            onClose: () => this.cargarDatos(),
        });
    }
}

registry.category('actions').add(
    'uprofe.action_panel_prestamos_equipo',
    PanelPrestamosEquipo
);