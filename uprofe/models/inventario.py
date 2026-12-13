# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class Inventario(models.Model):
    _name = "uprofe.inventario"
    _description = "Inventarios UPO"

    name = fields.Char(string="Número de inventario", required=True)

    sObservaciones = fields.Text(string="Observaciones")

    dFecha_inventariado = fields.Date(
        string="Fecha de inventariado", required=True, default=fields.Date.context_today
    )

    espacio_id = fields.Many2one(
        "uprofe.espacio", string="Espacio", required=True, ondelete="restrict"
    )

    responsable_id = fields.Many2one(
        "uprofe.persona", string="Responsable", required=True, ondelete="restrict"
    )

    linea_ids = fields.One2many(
        "uprofe.inventario.linea", "inventario_id", string="Objetos inventariados"
    )

    _sql_constraints = [
        (
            "num_inventario_unique",
            "UNIQUE(name)",
            "El número de inventario ya existe.",
        )
    ]

    @api.constrains("name")
    def _check_numero_inventario(self):
        for record in self:
            if not record.name or not record.name.strip():
                raise ValidationError("El número de inventario no puede estar vacío.")

    @api.constrains("dFecha_inventariado")
    def _check_fecha_inventariado(self):
        for record in self:
            hoy = fields.Date.context_today(record)

            if record.dFecha_inventariado > hoy:
                raise ValidationError("La fecha de inventariado no puede ser futura.")

    @api.ondelete(at_uninstall=False)
    def _check_eliminar_inventario(self):
        for record in self:
            if record.linea_ids:
                raise UserError(
                    "No puedes eliminar un inventario que contiene "
                    "objetos inventariados."
                )
