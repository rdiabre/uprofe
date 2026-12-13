import json

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request


class PrestamosEquipoController(http.Controller):

    @http.route('/uprofe/api/prestamos_equipo', type='http', auth='user', methods=['GET'])
    def api_prestamos_equipo(self, **kw):
        dominio = []

        estado = (request.params.get('estado') or 'todos').strip().lower()

        if estado == 'activo':
            dominio.append(('dFecha_devolucion', '=', False))
        elif estado == 'devuelto':
            dominio.append(('dFecha_devolucion', '!=', False))
        elif estado != 'todos':
            return http.Response(
                json.dumps({
                    'status': 'error',
                    'message': 'El estado debe ser activo, devuelto o todos.'
                }, ensure_ascii=False),
                status=400,
                content_type='application/json; charset=utf-8'
            )

        equipo_param = (request.params.get('equipo_id') or '').strip()
        alumno_param = (request.params.get('alumno_id') or '').strip()

        try:
            if equipo_param:
                dominio.append(('equipo_id', '=', int(equipo_param)))

            if alumno_param:
                dominio.append(('alumno_id', '=', int(alumno_param)))

        except ValueError:
            return http.Response(
                json.dumps({
                    'status': 'error',
                    'message': 'El identificador del equipo o alumno no es válido.'
                }, ensure_ascii=False),
                status=400,
                content_type='application/json; charset=utf-8'
            )

        try:
            prestamos = request.env['uprofe.prestamo.equipo'].search(
                dominio,
                order='dFecha_prestamo desc',
                limit=200
            )

            datos = []

            for prestamo in prestamos:
                datos.append({
                    'id': prestamo.id,
                    'codigo': prestamo.name,
                    'equipo': prestamo.equipo_id.display_name,
                    'estado_equipo': prestamo.equipo_id.state,
                    'alumno': prestamo.alumno_id.display_name,
                    'fecha_prestamo': str(prestamo.dFecha_prestamo) if prestamo.dFecha_prestamo else None,
                    'fecha_devolucion': str(prestamo.dFecha_devolucion) if prestamo.dFecha_devolucion else None,
                    'estado_prestamo': 'devuelto' if prestamo.dFecha_devolucion else 'activo'
                })

        except AccessError:
            return http.Response(
                json.dumps({
                    'status': 'error',
                    'message': 'No tienes permiso para consultar los préstamos.'
                }, ensure_ascii=False),
                status=403,
                content_type='application/json; charset=utf-8'
            )

        respuesta = {
            'status': 'success',
            'total': len(datos),
            'prestamos': datos
        }

        return http.Response(
            json.dumps(respuesta, ensure_ascii=False),
            content_type='application/json; charset=utf-8'
        )