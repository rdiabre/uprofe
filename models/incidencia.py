from odoo import models, fields, api

from odoo.exceptions import ValidationError

class Incidencia(models.Model):
    _inherit = "maintenance.request"

    codigo_incidencia = fields.Char(string="Código de incidencia", required=True)

    fCoste_relacionado = fields.Float(string="Coste relacionado", digits=(10, 2))

    _sql_constraints = [
        (
            "num_incidencia_unique",
            "UNIQUE(codigo_incidencia)",
            "El número de incidencia ya existe.",
        )
    ]


    @api.constrains("codigo_incidencia")
    def _check_codigo_incidencia(self):
        for record in self:
            if not record.codigo_incidencia or not record.codigo_incidencia.strip():
                raise ValidationError("El código de incidencia no puede estar vacío.")

    @api.constrains('fCoste_relacionado')
    def _check_coste_relacionado(self):
        for record in self:
            if record.fCoste_relacionado < 0:
                raise ValidationError(
                    'El coste relacionado no puede ser negativo.'
                )

    @api.constrains('equipment_id')
    def _check_equipo_inventariable(self):
        for record in self:
            if record.equipment_id and record.equipment_id.sTipo_objeto not in (
                'mobiliario', 'equipo'
            ):
                raise ValidationError(
                    'La incidencia debe estar asociada a un objeto inventariable.'
                )