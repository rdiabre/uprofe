# -*- coding: utf-8 -*-

from odoo import models, api, fields
from odoo.exceptions import ValidationError


class Edificio(models.Model):
    _name = "uprofe.edificio"
    _description = "Edificios UPO"

    name = fields.Char(string="Número de edificio", required=True)

    sNombre = fields.Char(string="Nombre", required=True)

    iNumero_de_espacios = fields.Integer(
        string="Número de espacios", compute="_compute_numero_de_espacios", store=True
    )

    iCapacidad_total = fields.Integer(
        string="Capacidad total", compute="_compute_capacidad_total", store=True
    )

    ubicacion_id = fields.Many2one(
        "uprofe.ubicacion", string="Ubicación", required=True, ondelete="restrict"
    )

    espacio_ids = fields.One2many("uprofe.espacio", "edificio_id", string="Espacios")

    _sql_constraints = [
        ("numero_edificio_unique", "UNIQUE(name)", "El número de edificio ya existe."),
        (
            "ubicacion_unique",
            "UNIQUE(ubicacion_id)",
            "Esta ubicación ya está asociada a otro edificio.",
        ),
    ]

    @api.depends("espacio_ids")
    def _compute_numero_de_espacios(self):
        for record in self:
            record.iNumero_de_espacios = len(record.espacio_ids)

    @api.constrains("name", "sNombre")
    def _check_identificacion(self):
        for record in self:

            if not record.name or not record.name.strip():
                raise ValidationError("El número de edificio no puede estar vacío.")

            if not record.sNombre or not record.sNombre.strip():
                raise ValidationError("El nombre del edificio no puede estar vacío.")

    @api.depends("espacio_ids.iCapacidad")
    def _compute_capacidad_total(self):
        for record in self:
            record.iCapacidad_total = sum(record.espacio_ids.mapped("iCapacidad"))
