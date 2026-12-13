import csv
import io
import re

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request


class InventariosController(http.Controller):

    @http.route(
        '/uprofe/inventario/<model("uprofe.inventario"):inventario>/csv',
        type='http',
        auth='user',
        methods=['GET']
    )
    def descargar_inventario_csv(self, inventario, **kw):
        try:
            if not inventario.exists():
                return request.not_found('El inventario solicitado no existe.')

            salida = io.StringIO()
            escritor = csv.writer(salida, delimiter=';')

            escritor.writerow([
                'Número de inventario',
                'Fecha de inventariado',
                'Espacio',
                'Responsable',
                'Objeto',
                'Tipo',
                'Estado',
                'Encontrado',
                'Observaciones'
            ])

            for linea in inventario.linea_ids:
                escritor.writerow([
                    inventario.name,
                    str(inventario.dFecha_inventariado or ''),
                    inventario.espacio_id.display_name,
                    inventario.responsable_id.display_name,
                    linea.objeto_id.display_name,
                    linea.objeto_id.sTipo_objeto,
                    linea.objeto_id.state,
                    'Sí' if linea.bEncontrado else 'No',
                    linea.sObservaciones or ''
                ])

            nombre = re.sub(
                r'[^A-Za-z0-9_-]+',
                '_',
                inventario.name or str(inventario.id)
            )

        except AccessError:
            return request.make_response(
                'No tienes permiso para consultar este inventario.',
                status=403,
                headers=[('Content-Type', 'text/plain; charset=utf-8')]
            )

        contenido = salida.getvalue().encode('utf-8-sig')

        return request.make_response(
            contenido,
            headers=[
                ('Content-Type', 'text/csv; charset=utf-8'),
                ('Content-Disposition', f'attachment; filename="{nombre}.csv"')
            ]
        )