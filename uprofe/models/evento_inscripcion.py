from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class EventoInscripcion(models.Model):
    _name = 'uprofe.evento_inscripcion'
    _description = 'Inscripción a Evento'

    evento_id = fields.Many2one('uprofe.evento', string='Evento', required=True, ondelete='cascade')
    alumno_id = fields.Many2one('uprofe.alumno', string='Alumno', required=True, ondelete='cascade')

    asiste = fields.Boolean(string='Asiste', default=False)
    estado = fields.Selection([
        ('pendiente', 'Pendiente'),
        ('confirmado', 'Confirmado'),
        ('cancelado', 'Cancelado')
    ], string='Estado', default='pendiente')
    fecha_inscripcion = fields.Date(string='Fecha de Inscripción', default=fields.Date.context_today)

    _sql_constraints = [
        ('evento_alumno_unique', 'UNIQUE(evento_id, alumno_id)', 'Este alumno ya está inscrito en este evento.')
    ]

    @api.constrains('estado', 'evento_id')
    def _check_aforo(self):
        for record in self:
            if record.estado != 'confirmado':
                continue
            confirmadas = self.search_count([
                ('evento_id', '=', record.evento_id.id),
                ('estado', '=', 'confirmado'),
            ])
            if confirmadas > record.evento_id.iAforo:
                raise ValidationError('El evento ya ha completado su aforo.')

    @api.constrains('fecha_inscripcion', 'evento_id')
    def _check_fecha_inscripcion(self):
        for record in self:
            if record.fecha_inscripcion and record.evento_id.dFecha and record.fecha_inscripcion > record.evento_id.dFecha:
                raise ValidationError('No es posible inscribirse en un evento que ya se ha celebrado.')

    @api.constrains('fecha_inscripcion')
    def _check_fecha_no_futura(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.fecha_inscripcion and record.fecha_inscripcion > hoy:
                raise ValidationError('La fecha de inscripción no puede ser posterior al día de hoy.')

    @api.constrains('asiste', 'estado')
    def _check_asistencia_confirmada(self):
        for record in self:
            if record.asiste and record.estado != 'confirmado':
                raise ValidationError('Solo se puede registrar la asistencia de una inscripción confirmada.')

    @api.constrains('asiste', 'evento_id')
    def _check_asistencia_fecha(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.asiste and record.evento_id.dFecha and record.evento_id.dFecha > hoy:
                raise ValidationError('No se puede registrar la asistencia a un evento que todavía no se ha celebrado.')

    @api.depends('alumno_id', 'evento_id')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.alumno_id.display_name or ''} · {record.evento_id.sTitulo or ''}"

    @api.onchange('asiste', 'estado')
    def _onchange_estado_asistencia(self):
        if self.asiste:
            self.estado = 'confirmado'
        if self.estado == 'cancelado':
            self.asiste = False

    def unlink(self):
        if self.filtered('asiste'):
            raise UserError('No se puede eliminar una inscripción con la asistencia ya registrada.')
        return super().unlink()

    def action_confirmar(self):
        for record in self:
            confirmadas = len(record.evento_id.inscripcion_ids.filtered(lambda i: i.estado == 'confirmado'))
            if record.estado != 'confirmado' and confirmadas >= record.evento_id.iAforo:
                raise UserError('No quedan plazas libres en este evento.')
            record.estado = 'confirmado'

    def action_cancelar(self):
        self.write({'estado': 'cancelado', 'asiste': False})

    def action_marcar_asistencia(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.estado != 'confirmado':
                raise UserError('Solo se puede marcar la asistencia de una inscripción confirmada.')
            if record.evento_id.dFecha and record.evento_id.dFecha > hoy:
                raise UserError('El evento todavía no se ha celebrado.')
            record.asiste = True
