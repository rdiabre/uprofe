/** @odoo-module **/

import { registry } from '@web/core/registry';
import { Component, useState, onWillStart } from '@odoo/owl';
import { useService } from '@web/core/utils/hooks';
import { KpiCard } from '@uprofe/components/kpi_card/KpiCard';
import { SolicitudesPorEstado } from '@uprofe/components/solicitudes_por_estado/SolicitudesPorEstado';
import { ConvocatoriasAbiertas } from '@uprofe/components/convocatorias_abiertas/ConvocatoriasAbiertas';
import { BuscadorSolicitudes } from '@uprofe/components/buscador_solicitudes/BuscadorSolicitudes';

class PanelUprofe extends Component {
    static template = 'owl.PanelUprofe';
    static components = { KpiCard, SolicitudesPorEstado, ConvocatoriasAbiertas, BuscadorSolicitudes };

    setup() {
        this.orm = useService('orm');
        this.state = useState({
            cargado: false,
            solicitudes: [],
            convocatorias: [],
            numConvenios: 0,
        });
        onWillStart(async () => {
            await this.cargarDatos();
        });
    }

    async cargarDatos() {
        this.state.solicitudes = await this.orm.searchRead(
            'uprofe.solicitud', [], ['name', 'dFechaSolicitud', 'estado_solicitud_id']
        );
        this.state.convocatorias = await this.orm.searchRead(
            'uprofe.convocatoria',
            [['estado_convocatoria_id.name', '=', 'Abierta']],
            ['name', 'dtFechaApertura', 'dtFechaCierre']
        );
        this.state.numConvenios = await this.orm.searchCount('uprofe.convenio', []);
        this.state.cargado = true;
    }

    get cierreMasProximo() {
        if (!this.state.convocatorias.length) {
            return '-';
        }
        const hoy = new Date();
        hoy.setHours(0, 0, 0, 0);
        const dias = this.state.convocatorias.map((c) =>
            Math.max(Math.ceil((new Date(c.dtFechaCierre) - hoy) / 86400000), 0)
        );
        return Math.min(...dias);
    }
}

registry.category('actions').add('owl.action_PanelUprofe_js', PanelUprofe);
