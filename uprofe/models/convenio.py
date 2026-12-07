# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class convenio(models.Model):
    _name = 'uprofe.convenio'
    _description = 'Convenios Erasmus'
    _order = 'dFechaFirma desc'
    _rec_name = 'name'

    name = fields.Char(string="Código del convenio", size=50, required=True)
    dFechaFirma = fields.Date(string="Fecha de firma", required=True)
    dFechaFin = fields.Date(string="Fecha de fin", required=True)

    estado_convenio_id = fields.Many2one('uprofe.estado_convenio', string="Estado del convenio", required=True)
    universidad_id = fields.Many2one(
        'uprofe.universidad_destino',
        string="Universidad de destino",
        ondelete='restrict',
        index=True,
    )

    bVigente = fields.Boolean(string="Vigente", compute='_compute_vigente')

    @api.depends('dFechaFirma', 'dFechaFin')
    def _compute_vigente(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            record.bVigente = bool(
                record.dFechaFirma and record.dFechaFin
                and record.dFechaFirma <= hoy <= record.dFechaFin
            )

    @api.constrains('name')
    def _check_name_unique(self):
        for record in self:
            if self.search_count([("id", "!=", record.id), ("name", "=ilike", record.name.strip())]):
                raise ValidationError("Ya existe un convenio con este código.")

    @api.constrains('name')
    def _check_name_not_empty(self):
        for record in self:
            if len(record.name.strip()) == 0:
                raise ValidationError("El código del convenio no puede estar vacío.")

    @api.constrains('dFechaFirma', 'dFechaFin')
    def _check_fechas(self):
        for record in self:
            if record.dFechaFin < record.dFechaFirma:
                raise ValidationError("La fecha de fin no puede ser anterior a la fecha de firma.")

    @api.constrains('dFechaFirma', 'dFechaFin')
    def _check_duracion_minima(self):
        for record in self:
            if record.dFechaFirma and record.dFechaFin \
                    and (record.dFechaFin - record.dFechaFirma).days < 30:
                raise ValidationError("El convenio debe tener una duración mínima de 30 días.")

    @api.constrains('dFechaFirma', 'dFechaFin')
    def _check_duracion_maxima(self):
        for record in self:
            if record.dFechaFirma and record.dFechaFin \
                    and (record.dFechaFin - record.dFechaFirma).days > 3650:
                raise ValidationError("El convenio no puede tener una duración superior a 10 años.")

    def write(self, vals):
        if vals.get('name'):
            vals['name'] = vals['name'].strip().upper()
        if 'dFechaFirma' in vals:
            nueva = fields.Date.to_date(vals['dFechaFirma'])
            for record in self.filtered('bVigente'):
                if nueva != record.dFechaFirma:
                    raise ValidationError("No se puede cambiar la fecha de firma de un convenio vigente.")
        return super().write(vals)

    def unlink(self):
        for record in self:
            if record.bVigente:
                raise ValidationError("No se puede eliminar el convenio %s porque está vigente." % record.name)
        return super().unlink()

    @api.onchange('dFechaFirma')
    def _onchange_fecha_firma(self):
        if self.dFechaFirma and (not self.dFechaFin or self.dFechaFin < self.dFechaFirma):
            self.dFechaFin = fields.Date.add(self.dFechaFirma, years=1)
