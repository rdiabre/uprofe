from datetime import timedelta
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class ConvocatoriaAsignatura(models.Model):
    _name = 'uprofe.convocatoria_asignatura'
    _description = 'Convocatoria de Asignatura'

    # Atributos nativos
    fPorcentaje = fields.Float(string='Porcentaje (%)', required=True)
    sTipo = fields.Selection([
        ('ordinaria', 'Ordinaria'),
        ('extraordinaria', 'Extraordinaria')
    ], string='Tipo de Convocatoria', required=True)
    dFecha = fields.Date(string='Fecha', required=True)
    fHora = fields.Float(string='Hora', required=True)
    fDuracion = fields.Float(string='Duración (horas)')

    # --- DEPENDENCIAS BLOQUEADAS (Regla 2.6) ---
    #soy paco, he descomentado esto porque daba error con 'aula' y no podía usar odoo <3
    aula_id = fields.Many2one('uprofe.aula', string='Aula')
    # linea_acta_id = fields.Many2one('uprofe.linea_acta', string='Línea de Acta')
    # alumno_id = fields.Many2one('uprofe.alumno', string='Alumno') # o Many2many según cardinalidad exacta
    asignatura_id = fields.Many2one('uprofe.asignatura', string='Asignatura', required=True, ondelete='cascade')

    _sql_constraints = [
        ('asignatura_tipo_fecha_unique', 'UNIQUE(asignatura_id, sTipo, dFecha)',
         'Ya existe una convocatoria de ese tipo para esta asignatura en esa fecha.')
    ]

    def _curso_academico(self):
        fecha = self.dFecha or fields.Date.context_today(self)
        return fecha.year if fecha.month >= 9 else fecha.year - 1

    @api.constrains('fPorcentaje')
    def _check_porcentaje(self):
        for record in self:
            if record.fPorcentaje <= 0 or record.fPorcentaje > 100:
                raise ValidationError('El porcentaje debe ser mayor que 0 y no superar el 100 %.')

    @api.constrains('asignatura_id', 'sTipo', 'fPorcentaje', 'dFecha')
    def _check_porcentaje_total(self):
        for record in self:
            otras = self.search([
                ('id', '!=', record.id),
                ('asignatura_id', '=', record.asignatura_id.id),
                ('sTipo', '=', record.sTipo),
            ]).filtered(lambda c: c._curso_academico() == record._curso_academico())
            total = sum(otras.mapped('fPorcentaje')) + record.fPorcentaje
            if total > 100:
                raise ValidationError(
                    f'La suma de porcentajes de las convocatorias de este tipo para la asignatura sería {total:g} %, y no puede superar el 100 %.'
                )

    @api.constrains('fHora', 'fDuracion')
    def _check_horario(self):
        for record in self:
            if record.fHora < 0 or record.fHora >= 24:
                raise ValidationError('La hora debe estar entre las 0:00 y las 23:59.')
            if record.fDuracion < 0:
                raise ValidationError('La duración no puede ser negativa.')
            if record.fHora + record.fDuracion > 24:
                raise ValidationError('La convocatoria debe terminar antes de medianoche.')

    @api.constrains('aula_id', 'dFecha', 'fHora', 'fDuracion')
    def _check_aula_ocupada(self):
        for record in self:
            if not record.aula_id:
                continue
            mismas = self.search([
                ('id', '!=', record.id),
                ('aula_id', '=', record.aula_id.id),
                ('dFecha', '=', record.dFecha),
            ])
            fin = record.fHora + record.fDuracion
            for otra in mismas:
                if record.fHora < otra.fHora + otra.fDuracion and otra.fHora < fin:
                    raise ValidationError('El aula ya está ocupada por otra convocatoria en esa franja horaria.')

    @api.constrains('asignatura_id', 'sTipo', 'dFecha')
    def _check_extraordinaria_posterior(self):
        for record in self:
            if record.sTipo != 'extraordinaria':
                continue
            ordinarias = self.search([
                ('asignatura_id', '=', record.asignatura_id.id),
                ('sTipo', '=', 'ordinaria'),
                ('dFecha', '>', record.dFecha),
            ]).filtered(lambda c: c._curso_academico() == record._curso_academico())
            if ordinarias:
                raise ValidationError('La convocatoria extraordinaria debe ser posterior a la ordinaria de la asignatura.')

    @api.depends('asignatura_id', 'sTipo', 'dFecha')
    def _compute_display_name(self):
        tipos = dict(self._fields['sTipo'].selection)
        for record in self:
            record.display_name = f"{record.asignatura_id.name or ''} · {tipos.get(record.sTipo, '')} · {record.dFecha or ''}"

    @api.onchange('asignatura_id', 'sTipo')
    def _onchange_porcentaje_restante(self):
        if self.asignatura_id and self.sTipo and not self.fPorcentaje:
            otras = self.search([
                ('asignatura_id', '=', self.asignatura_id.id),
                ('sTipo', '=', self.sTipo),
            ]).filtered(lambda c: c._curso_academico() == self._curso_academico())
            self.fPorcentaje = max(100 - sum(otras.mapped('fPorcentaje')), 0)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('fDuracion'):
                vals['fDuracion'] = 2.0
        return super().create(vals_list)

    def write(self, vals):
        hoy = fields.Date.context_today(self)
        antes = {r.id: (r.dFecha, r.fHora) for r in self}
        res = super().write(vals)
        for record in self:
            fecha_antes, hora_antes = antes[record.id]
            if fecha_antes and fecha_antes < hoy and (record.dFecha, record.fHora) != (fecha_antes, hora_antes):
                raise UserError('No se puede cambiar la fecha ni la hora de una convocatoria que ya se ha celebrado.')
        return res

    def unlink(self):
        if self.env['uprofe.linea_acta'].search_count([('convocatoria_id', 'in', self.ids)]):
            raise UserError('No se puede eliminar una convocatoria que tiene líneas de acta asociadas.')
        return super().unlink()

    def action_crear_extraordinaria(self):
        for record in self:
            if record.sTipo != 'ordinaria':
                raise UserError('Solo se puede generar la extraordinaria a partir de una convocatoria ordinaria.')
            record.copy({
                'sTipo': 'extraordinaria',
                'dFecha': record.dFecha + timedelta(days=30),
                'fPorcentaje': 100,
                'aula_id': record.aula_id.id,
            })
