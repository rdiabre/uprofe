/** @odoo-module **/

import { registry } from '@web/core/registry';
import { Component, onWillStart, useState } from '@odoo/owl';
import { useService } from '@web/core/utils/hooks';

const ETIQUETAS_TIPO_AULA = {
    docente: 'Aula docente',
    informatica: 'Aula de informática',
    seminario: 'Seminario',
    laboratorio: 'Aula tipo laboratorio',
};

class PanelInfraestructura extends Component {
    static template = 'uprofe.PanelInfraestructura';

    setup() {
        this.orm = useService('orm');
        this.action = useService('action');
        this.state = useState({
            cargando: true,
            error: null,
            espacios: [],
            edificios: [],
            busqueda: '',
            tipoSeleccionado: 'todos',
            edificioSeleccionado: 'todos',
        });

        onWillStart(async () => {
            await this.cargarDatos();
        });
    }

    async cargarDatos() {
        this.state.cargando = true;
        this.state.error = null;

        try {
            // Los atributos compartidos se leen siempre desde el modelo padre.
            const [espacios, edificios, aulas, laboratorios, salas] = await Promise.all([
                this.orm.searchRead(
                    'uprofe.espacio',
                    [],
                    ['name', 'iCapacidad', 'iPlanta', 'edificio_id']
                ),
                this.orm.searchRead('uprofe.edificio', [], ['name', 'sNombre']),
                this.orm.searchRead('uprofe.aula', [], ['espacio_id', 'tipo_aula', 'calendario_academico']),
                this.orm.searchRead('uprofe.laboratorio', [], ['espacio_id', 'especialidad']),
                this.orm.searchRead('uprofe.sala_estudio', [], ['espacio_id', 'sTipo']),
            ]);

            const edificiosPorId = new Map(edificios.map((edificio) => [edificio.id, edificio]));
            const aulasPorEspacio = this.registrosPorEspacio(aulas);
            const laboratoriosPorEspacio = this.registrosPorEspacio(laboratorios);
            const salasPorEspacio = this.registrosPorEspacio(salas);

            this.state.edificios = edificios.map((edificio) => ({
                id: edificio.id,
                nombre: `${edificio.name || ''}${edificio.sNombre ? ` - ${edificio.sNombre}` : ''}`,
                numero: edificio.name || '',
                totalEspacios: 0,
                capacidadTotal: 0,
                porcentaje: 0,
            }));

            const edificiosResumen = new Map(this.state.edificios.map((edificio) => [edificio.id, edificio]));

            this.state.espacios = espacios.map((espacio) => {
                const edificioId = Array.isArray(espacio.edificio_id) ? espacio.edificio_id[0] : false;
                const edificio = edificiosPorId.get(edificioId);
                const aula = aulasPorEspacio.get(espacio.id);
                const laboratorio = laboratoriosPorEspacio.get(espacio.id);
                const sala = salasPorEspacio.get(espacio.id);

                // Clasificamos por el modelo especializado que delega en Espacio.
                // No usamos los campos duplicados de Laboratorio (capacidad/planta/cod_espacio).
                let tipo = 'general';
                let tipoTexto = 'Espacio general';
                let detalle = 'Sin subtipo específico';
                let modelo = 'uprofe.espacio';
                let resId = espacio.id;

                if (aula) {
                    tipo = 'aula';
                    tipoTexto = 'Aula';
                    detalle = ETIQUETAS_TIPO_AULA[aula.tipo_aula] || aula.tipo_aula || 'Aula';
                    modelo = 'uprofe.aula';
                    resId = aula.id;
                } else if (laboratorio) {
                    tipo = 'laboratorio';
                    tipoTexto = 'Laboratorio';
                    detalle = laboratorio.especialidad || 'Sin especialidad indicada';
                    modelo = 'uprofe.laboratorio';
                    resId = laboratorio.id;
                } else if (sala) {
                    tipo = 'sala';
                    tipoTexto = 'Sala de estudio';
                    detalle = sala.sTipo || 'Sala de estudio';
                    modelo = 'uprofe.sala_estudio';
                    resId = sala.id;
                }

                const capacidad = Number(espacio.iCapacidad) || 0;
                const edificioResumen = edificiosResumen.get(edificioId);
                if (edificioResumen) {
                    edificioResumen.totalEspacios += 1;
                    edificioResumen.capacidadTotal += capacidad;
                }

                return {
                    id: espacio.id,
                    codigo: espacio.name || `Espacio ${espacio.id}`,
                    capacidad,
                    planta: espacio.iPlanta ?? '—',
                    edificioId,
                    edificio: edificio?.sNombre
                        ? `${edificio.name || ''} - ${edificio.sNombre}`
                        : (edificio?.name || (Array.isArray(espacio.edificio_id) ? espacio.edificio_id[1] : 'Sin edificio')),
                    tipo,
                    tipoTexto,
                    detalle,
                    modelo,
                    resId,
                };
            });

            const maxEspacios = Math.max(1, ...this.state.edificios.map((edificio) => edificio.totalEspacios));
            for (const edificio of this.state.edificios) {
                edificio.porcentaje = Math.round((edificio.totalEspacios / maxEspacios) * 100);
            }
            this.state.edificios.sort((a, b) => b.totalEspacios - a.totalEspacios || a.nombre.localeCompare(b.nombre));
        } catch (error) {
            this.state.error = error.message || 'No se pudieron cargar los datos de infraestructura.';
        } finally {
            this.state.cargando = false;
        }
    }

    registrosPorEspacio(registros) {
        return new Map(
            registros
                .filter((registro) => Array.isArray(registro.espacio_id) && registro.espacio_id[0])
                .map((registro) => [registro.espacio_id[0], registro])
        );
    }

    get espaciosFiltrados() {
        const busqueda = this.state.busqueda.trim().toLowerCase();
        return this.state.espacios.filter((espacio) => {
            const coincideTexto = !busqueda || [
                espacio.codigo,
                espacio.edificio,
                espacio.tipoTexto,
                espacio.detalle,
                String(espacio.planta),
            ].some((valor) => String(valor || '').toLowerCase().includes(busqueda));

            const coincideTipo = this.state.tipoSeleccionado === 'todos'
                || espacio.tipo === this.state.tipoSeleccionado;
            const coincideEdificio = this.state.edificioSeleccionado === 'todos'
                || String(espacio.edificioId) === String(this.state.edificioSeleccionado);

            return coincideTexto && coincideTipo && coincideEdificio;
        });
    }

    get totalCapacidad() {
        return this.state.espacios.reduce((total, espacio) => total + espacio.capacidad, 0);
    }

    get capacidadMedia() {
        if (!this.state.espacios.length) {
            return 0;
        }
        return Math.round(this.totalCapacidad / this.state.espacios.length);
    }

    get resumenTipos() {
        const tipos = [
            { key: 'aula', nombre: 'Aulas' },
            { key: 'laboratorio', nombre: 'Laboratorios' },
            { key: 'sala', nombre: 'Salas de estudio' },
            { key: 'general', nombre: 'Espacios generales' },
        ];
        return tipos.map((tipo) => {
            const cantidad = this.state.espacios.filter((espacio) => espacio.tipo === tipo.key).length;
            const porcentaje = this.state.espacios.length
                ? Math.round((cantidad / this.state.espacios.length) * 100)
                : 0;
            return { ...tipo, cantidad, porcentaje };
        });
    }

    async abrirEspacio(espacio) {
        await this.action.doAction({
            type: 'ir.actions.act_window',
            name: espacio.codigo,
            res_model: espacio.modelo,
            res_id: espacio.resId,
            views: [[false, 'form']],
            target: 'current',
        });
    }
}

registry.category('actions').add('uprofe.action_panel_infraestructura', PanelInfraestructura);
