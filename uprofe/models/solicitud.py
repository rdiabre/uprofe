# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class solicitud(models.Model):
    _name = 'uprofe.solicitud'
    _description = 'Solicitudes'
    _order = 'dFechaSolicitud desc'
    _rec_name = 'name'

    name = fields.Char(string="Número de solicitud", size=50, required=True)
    dFechaSolicitud = fields.Date(string="Fecha de solicitud", required=True, default=fields.Date.today)
    sObservaciones = fields.Text(string="Observaciones")

    tipo_solicitud_id = fields.Many2one('uprofe.tipo_solicitud', string="Tipo de solicitud", required=True)
    estado_solicitud_id = fields.Many2one('uprofe.estado_solicitud', string="Estado de la solicitud", required=True)
    doc_adjunta_ids = fields.One2many('uprofe.doc_adjunta', 'solicitud_id', string='Documentos adjuntos')

    @api.constrains('name')
    def _check_name_unique(self):
        for record in self:
            if self.search_count([("id", "!=", record.id), ("name", "=ilike", record.name.strip())]):
                raise ValidationError("Ya existe una solicitud con este número.")

    @api.constrains('name')
    def _check_name_not_empty(self):
        for record in self:
            if len(record.name.strip()) == 0:
                raise ValidationError("El número de solicitud no puede estar vacío.")

    def obtener_solicitudes_en_revision(self):
        en_revision = self.env.ref('uprofe.estado_sol_revision')
        return self.filtered(lambda s: s.estado_solicitud_id == en_revision)

    def obtener_estados_solicitudes(self):
        return self.mapped('estado_solicitud_id')

    def ordenar_solicitudes_por_fecha(self):
        return self.sorted(key=lambda s: s.dFechaSolicitud)

    def combinar_solicitudes(self, otras_solicitudes):
        return self | otras_solicitudes

    def obtener_solicitudes_comunes(self, otras_solicitudes):
        return self & otras_solicitudes

    def obtener_solicitudes_exclusivas(self, otras_solicitudes):
        return self - otras_solicitudes

    def comprobar_pertenencia(self, solicitud):
        return solicitud in self

    def comprobar_no_pertenencia(self, solicitud):
        return solicitud not in self

    def comprobar_subconjunto(self, otras_solicitudes):
        return self <= otras_solicitudes

    def comprobar_subconjunto_estricto(self, otras_solicitudes):
        return self < otras_solicitudes

    def comprobar_superconjunto(self, otras_solicitudes):
        return self >= otras_solicitudes

    def comprobar_superconjunto_estricto(self, otras_solicitudes):
        return self > otras_solicitudes
    
    def action_analizar(self):
        """Botón de la vista de lista: aplica los métodos de recordsets a las solicitudes seleccionadas."""
        en_revision = self.obtener_solicitudes_en_revision()
        resto = self.obtener_solicitudes_exclusivas(en_revision)
        ordenadas = self.ordenar_solicitudes_por_fecha()
        estados = self.obtener_estados_solicitudes()
        mensaje = "Seleccionadas: %d | En revisión: %d | Resto: %d | Estados distintos: %s | Más antigua: %s" % (
            len(self),
            len(en_revision),
            len(resto),
            ", ".join(estados.mapped('name')) or "-",
            ordenadas[:1].dFechaSolicitud or "-",
        )
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Análisis de solicitudes',
                'message': mensaje,
                'type': 'info',
                'sticky': False,
            },
        }

    # ------------------------------------------------------------------
    # Validaciones y reglas de negocio (capa ORM)
    # ------------------------------------------------------------------
    iDiasDesdeSolicitud = fields.Integer(
        string="Días desde la solicitud",
        compute='_compute_dias_desde_solicitud',
    )

    @api.depends('dFechaSolicitud')
    def _compute_dias_desde_solicitud(self):
        """Regla: calcula los días transcurridos desde la fecha de la solicitud."""
        hoy = fields.Date.today()
        for record in self:
            if record.dFechaSolicitud:
                record.iDiasDesdeSolicitud = (hoy - record.dFechaSolicitud).days
            else:
                record.iDiasDesdeSolicitud = 0

    @api.constrains('dFechaSolicitud')
    def _check_fecha_no_futura(self):
        """Validación: la fecha de la solicitud no puede ser futura."""
        hoy = fields.Date.today()
        for record in self:
            if record.dFechaSolicitud and record.dFechaSolicitud > hoy:
                raise ValidationError("La fecha de la solicitud no puede ser futura.")

    @api.constrains('estado_solicitud_id', 'sObservaciones')
    def _check_observaciones_si_rechazada(self):
        """Validación: una solicitud rechazada debe llevar observaciones."""
        rechazada = self.env.ref('uprofe.estado_sol_rechazada', raise_if_not_found=False)
        for record in self:
            if rechazada and record.estado_solicitud_id == rechazada \
                    and not (record.sObservaciones or '').strip():
                raise ValidationError("Una solicitud rechazada debe incluir observaciones.")

    @api.constrains('name')
    def _check_name_formato(self):
        """Validación: el número debe tener el formato SOL-AAAA-NNN."""
        import re
        for record in self:
            if record.name and not re.fullmatch(r'SOL-\d{4}-\d{3}', record.name.strip(), re.IGNORECASE):
                raise ValidationError("El número de solicitud debe tener el formato SOL-AAAA-NNN (por ejemplo, SOL-2026-001).")

    def write(self, vals):
        """Reglas: normaliza el número y bloquea fecha y tipo en solicitudes ya resueltas."""
        if vals.get('name'):
            vals['name'] = vals['name'].strip().upper()
        bloqueadas = self.env['uprofe.estado_solicitud']
        for xmlid in ('uprofe.estado_sol_aceptada', 'uprofe.estado_sol_rechazada'):
            estado = self.env.ref(xmlid, raise_if_not_found=False)
            if estado:
                bloqueadas |= estado
        if 'dFechaSolicitud' in vals or 'tipo_solicitud_id' in vals:
            for record in self.filtered(lambda r: r.estado_solicitud_id in bloqueadas):
                if 'dFechaSolicitud' in vals and \
                        fields.Date.to_date(vals['dFechaSolicitud']) != record.dFechaSolicitud:
                    raise ValidationError("No se puede cambiar la fecha de una solicitud ya resuelta.")
                if 'tipo_solicitud_id' in vals and \
                        (vals['tipo_solicitud_id'] or False) != record.tipo_solicitud_id.id:
                    raise ValidationError("No se puede cambiar el tipo de una solicitud ya resuelta.")
        return super().write(vals)

    def unlink(self):
        """Regla: no se puede borrar una solicitud que tenga documentos adjuntos."""
        for record in self:
            if self.env['uprofe.doc_adjunta'].search_count([('solicitud_id', '=', record.id)]):
                raise ValidationError("No se puede eliminar la solicitud %s porque tiene documentos adjuntos." % record.name)
        return super().unlink()

    @api.onchange('estado_solicitud_id')
    def _onchange_estado_solicitud(self):
        """Regla: al elegir Rechazada, avisa de que hay que rellenar las observaciones."""
        rechazada = self.env.ref('uprofe.estado_sol_rechazada', raise_if_not_found=False)
        if rechazada and self.estado_solicitud_id == rechazada and not self.sObservaciones:
            return {
                'warning': {
                    'title': "Solicitud rechazada",
                    'message': "Una solicitud rechazada debe incluir observaciones. Rellénalas antes de guardar.",
                }
            }
