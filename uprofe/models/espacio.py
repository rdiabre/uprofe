# -*- coding: utf-8 -*-

from odoo import models, api, fields
from odoo.exceptions import ValidationError, UserError


class Espacio(models.Model):
    _name = "uprofe.espacio"
    _description = "Espacios UPO"

    # Límites de infraestructura
    PLANTA_MINIMA = -3
    PLANTA_MAXIMA = 4
    CAPACIDAD_MAXIMA = 150

    name = fields.Char(string="Código de espacio", required=True)

    iCapacidad = fields.Integer(string="Capacidad", required=True)

    iPlanta = fields.Integer(string="Planta", required=True)

    edificio_id = fields.Many2one(
        "uprofe.edificio", string="Edificio", required=True, ondelete="restrict"
    )

    sala_estudio_ids = fields.One2many(
        "uprofe.sala_estudio", "espacio_id", string="Sala de estudio"
    )

    aula_ids = fields.One2many("uprofe.aula", "espacio_id", string="Aulas")

    laboratorio_ids = fields.One2many(
        "uprofe.laboratorio", "espacio_id", string="Laboratorios"
    )

    inventario_ids = fields.One2many(
        "uprofe.inventario", "espacio_id", string="Historial de inventarios"
    )

    horario_disponibilidad_ids = fields.Many2many(
        "resource.calendar",
        "uprofe_espacio_horario_rel",
        "espacio_id",
        "calendar_id",
        string="Horarios de disponibilidad",
    )

    reserva_ids = fields.One2many(
        "uprofe.reserva.horario", "espacio_id", string="Reservas"
    )

    _sql_constraints = [
        (
            "cod_espacio_unique",
            "UNIQUE(name, edificio_id)",
            "El código ya existe en el edificio.",
        )
    ]


    @api.constrains("iCapacidad")
    def _check_capacidad(self):
        for record in self:

            if record.iCapacidad <= 0:
                raise ValidationError("La capacidad debe ser mayor que cero.")

            if record.iCapacidad > self.CAPACIDAD_MAXIMA:
                raise ValidationError(
                    f"La capacidad no puede superar " f"{self.CAPACIDAD_MAXIMA} personas."
                )

    @api.constrains("iPlanta")
    def _check_planta(self):
        for record in self:

            if not (
                self.PLANTA_MINIMA
                <= record.iPlanta
                <= self.PLANTA_MAXIMA
            ):
                raise ValidationError(
                    f"La planta debe estar comprendida entre "
                    f"{self.PLANTA_MINIMA} y {self.PLANTA_MAXIMA}."
                )

    @api.constrains("name")
    def _check_codigo(self):
        for record in self:
            if not record.name or not record.name.strip():
                raise ValidationError("El código del espacio no puede estar vacío.")

    @api.constrains("horario_disponibilidad_ids")
    def _check_horarios_reservas(self):
        for record in self:

            reservas_activas = record.reserva_ids.filtered(
                lambda r: r.state in ("pendiente", "confirmada")
            )

            for reserva in reservas_activas:

                calendarios = reserva.franja_ids.mapped("calendar_id")

                if any(
                    calendario not in record.horario_disponibilidad_ids
                    for calendario in calendarios
                ):
                    raise ValidationError(
                        "No puedes eliminar un horario asociado "
                        "a reservas pendientes o confirmadas."
                    )

    @api.ondelete(at_uninstall=False)
    def _check_unlink(self):

        for record in self:

            if record.reserva_ids:
                raise UserError(
                    "No puedes eliminar un espacio que tiene " "reservas registradas."
                )

            if record.inventario_ids:
                raise UserError(
                    "No puedes eliminar un espacio que tiene " "inventarios asociados."
                )
                
            if record.sala_estudio_ids or record.aula_ids or record.laboratorio_ids:
                raise UserError(
                    "No puedes eliminar un espacio que está definido como "
                    "aula, laboratorio o sala de estudio."
                )