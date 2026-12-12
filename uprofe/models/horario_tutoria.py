from datetime import timedelta
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class Horario_Tutoria(models.Model):
    _name = 'uprofe.horario_tutoria'
    _description = 'Horario de tutorías'

    sUsuProfesor = fields.Char(string='Usuario Profesor', required=True)
    dFecha = fields.Date(string='Fecha de Tutoría', default=fields.Date.context_today, required=True)
    fHoraIni = fields.Float(string='Hora de inicio de la tutoría.', required=True)
    fHoraFin = fields.Float(string='Hora de final de la tutoría.', required=True)

    # DEPENDENCIAS BLOQUEADAS
    # tutoria_id = fields.Many2one('uprofe.tutoria', string='Tutoría')
    # profesor_id = fields.Many2one('uprofe.profesor', string='Profesor')
    #soy paco, he descomentado esto porque petaba 'aula' y no me iba el odoo <3
    aula_id = fields.Many2one('uprofe.aula', string='Aula')

    _sql_constraints = [
        ('profesor_fecha_hora_unique', 'UNIQUE(sUsuProfesor, dFecha, fHoraIni)',
         'Este profesor ya tiene un horario de tutoría que empieza a esa hora en esa fecha.')
    ]

    @api.constrains('fHoraIni', 'fHoraFin')
    def _check_horas(self):
        for record in self:
            if record.fHoraFin <= record.fHoraIni:
                raise ValidationError("La hora de fin debe ser posterior a la hora de inicio.")

    @api.constrains('fHoraIni', 'fHoraFin')
    def _check_rango_horas(self):
        for record in self:
            if record.fHoraIni < 0 or record.fHoraFin > 24:
                raise ValidationError("Las horas deben estar comprendidas entre las 0:00 y las 24:00.")

    @api.constrains('sUsuProfesor', 'dFecha', 'fHoraIni', 'fHoraFin')
    def _check_solapamiento_profesor(self):
        for record in self:
            solapados = self.search_count([
                ('id', '!=', record.id),
                ('sUsuProfesor', '=', record.sUsuProfesor),
                ('dFecha', '=', record.dFecha),
                ('fHoraIni', '<', record.fHoraFin),
                ('fHoraFin', '>', record.fHoraIni),
            ])
            if solapados:
                raise ValidationError("El profesor ya tiene otro horario de tutoría que se solapa con este.")

    @api.constrains('aula_id', 'dFecha', 'fHoraIni', 'fHoraFin')
    def _check_solapamiento_aula(self):
        for record in self:
            if not record.aula_id:
                continue
            solapados = self.search_count([
                ('id', '!=', record.id),
                ('aula_id', '=', record.aula_id.id),
                ('dFecha', '=', record.dFecha),
                ('fHoraIni', '<', record.fHoraFin),
                ('fHoraFin', '>', record.fHoraIni),
            ])
            if solapados:
                raise ValidationError("El aula ya está ocupada por otro horario de tutoría en esa franja.")

    @api.depends('sUsuProfesor', 'dFecha', 'fHoraIni', 'fHoraFin')
    def _compute_display_name(self):
        for record in self:
            ini = '%02d:%02d' % divmod(round(record.fHoraIni * 60), 60)
            fin = '%02d:%02d' % divmod(round(record.fHoraFin * 60), 60)
            record.display_name = f"{record.sUsuProfesor or ''} · {record.dFecha or ''} ({ini}-{fin})"

    @api.onchange('sUsuProfesor', 'fHoraIni')
    def _onchange_datos_horario(self):
        if self.sUsuProfesor:
            self.sUsuProfesor = self.sUsuProfesor.strip().lower()
        if self.fHoraIni and self.fHoraFin <= self.fHoraIni:
            self.fHoraFin = min(self.fHoraIni + 1, 24)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('sUsuProfesor'):
                vals['sUsuProfesor'] = vals['sUsuProfesor'].strip().lower()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('sUsuProfesor'):
            vals['sUsuProfesor'] = vals['sUsuProfesor'].strip().lower()
        antes = {r.id: (r.sUsuProfesor, r.dFecha, r.fHoraIni, r.fHoraFin) for r in self}
        res = super().write(vals)
        Tutoria = self.env['uprofe.tutoria']
        for record in self:
            despues = (record.sUsuProfesor, record.dFecha, record.fHoraIni, record.fHoraFin)
            if antes[record.id] != despues and Tutoria.search_count([('horario_tutoria_id', '=', record.id)]):
                raise UserError("No se puede cambiar el profesor, la fecha ni las horas de un horario que ya tiene una tutoría reservada.")
        return res

    def unlink(self):
        if self.env['uprofe.tutoria'].search_count([('horario_tutoria_id', 'in', self.ids)]):
            raise UserError("No se puede eliminar un horario de tutoría que ya tiene una tutoría reservada.")
        return super().unlink()

    def action_duplicar_semana_siguiente(self):
        for record in self:
            record.copy({'dFecha': record.dFecha + timedelta(days=7)})


    #@api.constrains('hora_inicio', 'hora_fin')
    #def _check_horas(self):
        #for record in self:
            #if record.hora_inicio >= record.hora_fin:
                #raise ValidationError('La hora de inicio debe ser anterior a la hora de fin.')
            #if record.hora_inicio < 0 or record.hora_fin > 24:
                #raise ValidationError('Las horas deben estar comprendidas entre las 0 y las 24.')
