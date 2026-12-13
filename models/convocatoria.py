# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class convocatoria(models.Model):
    _name = 'uprofe.convocatoria'
    _description = 'Convocatoria'
    _order = 'dtFechaApertura desc'
    _rec_name = 'name'

    name = fields.Char(string="Código de la convocatoria", size=50, required=True)
    sCursoAcademico = fields.Char(string="Curso académico", size=9, required=True)
    dtFechaApertura = fields.Date(string="Fecha de apertura", required=True)
    dtFechaCierre = fields.Date(string="Fecha de cierre", required=True)

    tipo_convocatoria_id = fields.Many2one('uprofe.tipo_convocatoria', string="Tipo de convocatoria", required=True)
    estado_convocatoria_id = fields.Many2one('uprofe.estado_convocatoria', string="Estado", required=True)

    iDiasRestantes = fields.Integer(string="Días para el cierre", compute='_compute_dias_restantes')

    @api.depends('dtFechaCierre')
    def _compute_dias_restantes(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.dtFechaCierre:
                record.iDiasRestantes = max((record.dtFechaCierre - hoy).days, 0)
            else:
                record.iDiasRestantes = 0
                
    @api.constrains('name')
    def _check_name_unique(self):
        for record in self:
            if self.search_count([("id", "!=", record.id), ("name", "=ilike", record.name.strip())]):
                raise ValidationError("Ya existe una convocatoria con este código.")

    @api.constrains('name')
    def _check_name_not_empty(self):
        for record in self:
            if len(record.name.strip()) == 0:
                raise ValidationError("El código de la convocatoria no puede estar vacío.")

    @api.constrains('sCursoAcademico')
    def _check_curso_not_empty(self):
        for record in self:
            if len(record.sCursoAcademico.strip()) == 0:
                raise ValidationError("El curso académico no puede estar vacío.")

    @api.constrains('dtFechaApertura', 'dtFechaCierre')
    def _check_fechas(self):
        for record in self:
            if record.dtFechaCierre < record.dtFechaApertura:
                raise ValidationError("La fecha de cierre no puede ser anterior a la de apertura.")

    # ------------------------------------------------------------------
    # Validaciones y reglas de negocio (capa ORM)
    # ------------------------------------------------------------------
    @api.constrains('sCursoAcademico')
    def _check_curso_formato(self):
        """Validación: el curso debe tener el formato AAAA/AAAA con años consecutivos."""
        import re
        for record in self:
            curso = (record.sCursoAcademico or '').strip()
            if not curso:
                continue
            m = re.fullmatch(r'(\d{4})/(\d{4})', curso)
            if not m or int(m.group(2)) != int(m.group(1)) + 1:
                raise ValidationError("El curso académico debe tener el formato AAAA/AAAA con años consecutivos (por ejemplo, 2026/2027).")

    def write(self, vals):
        """Reglas: normaliza código y curso, y bloquea las fechas de convocatorias cerradas o resueltas."""
        if vals.get('name'):
            vals['name'] = vals['name'].strip().upper()
        if vals.get('sCursoAcademico'):
            vals['sCursoAcademico'] = vals['sCursoAcademico'].strip()
        if 'dtFechaApertura' in vals or 'dtFechaCierre' in vals:
            bloqueadas = self.env['uprofe.estado_convocatoria']
            for xmlid in ('uprofe.estado_conv_cerrada', 'uprofe.estado_conv_resuelta'):
                estado = self.env.ref(xmlid, raise_if_not_found=False)
                if estado:
                    bloqueadas |= estado
            for record in self.filtered(lambda r: r.estado_convocatoria_id in bloqueadas):
                if 'dtFechaApertura' in vals and \
                        fields.Date.to_date(vals['dtFechaApertura']) != record.dtFechaApertura:
                    raise ValidationError("No se puede cambiar la fecha de apertura de una convocatoria cerrada o resuelta.")
                if 'dtFechaCierre' in vals and \
                        fields.Date.to_date(vals['dtFechaCierre']) != record.dtFechaCierre:
                    raise ValidationError("No se puede cambiar la fecha de cierre de una convocatoria cerrada o resuelta.")
        return super().write(vals)

    def unlink(self):
        """Regla: solo se pueden borrar convocatorias en estado Borrador."""
        borrador = self.env.ref('uprofe.estado_conv_borrador', raise_if_not_found=False)
        for record in self:
            if borrador and record.estado_convocatoria_id != borrador:
                raise ValidationError("Solo se pueden eliminar convocatorias en estado Borrador (%s no lo está)." % record.name)
        return super().unlink()

    @api.onchange('dtFechaApertura')
    def _onchange_fecha_apertura(self):
        """Regla: si no hay cierre o es anterior a la apertura, propone el cierre 30 días después."""
        if self.dtFechaApertura and (not self.dtFechaCierre or self.dtFechaCierre < self.dtFechaApertura):
            self.dtFechaCierre = fields.Date.add(self.dtFechaApertura, days=30)
