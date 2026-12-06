# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import timedelta

class Proyecto_investigacion(models.Model):
    _name = 'uprofe.proyecto_investigacion'
    _description = "Proyecto de investigación"
    
    name = fields.Char(string="Código", required=True)
    sTitulo = fields.Char(string="Título", required=True)
    fPresupuesto = fields.Float(string="Presupuesto", compute='_compute_presupuesto', store=True)
    dFecha_inicio = fields.Datetime(string="Fecha de inicio", autodate=True, required=True)
    dFecha_fin = fields.Datetime(string="Fecha de fin", required=True)
    
    grupo_inv_id = fields.Many2one('uprofe.grupo_inv', string="Grupo de investigación", required=True)
    financiacion_ids = fields.One2many('uprofe.financiacion', 'proyecto_investigacion_id', "Financiaciones")
    publicacion_ids = fields.One2many('uprofe.publicacion', 'proyecto_investigacion_id', "Publicaciones")
    
    def action_print_proyecto(self):
            self.ensure_one()
            report = self.env.ref('uprofe.action_uprofe_proyecto_investigacion_report', raise_if_not_found=False)
            if not report:
                report = self.env['ir.actions.report'].search(
                    [('report_name','=','uprofe.uprofe_proyecto_investigacion_template')], limit=1
                )
            
            if not report:
                from odoo.exceptions import UserError
                raise UserError(
                    "No se encontró la accion del informe 'uprofe.action_uprofe_proyecto_investigacion_report' "
                    "ni un reporte con report_name='uprofe.uprofe_proyecto_investigacion_template'."
                )
            
            return report.report_action(self)
    
    def btn_desvincular_publicaciones(self):
        self.write({'publicacion_ids': [(5,)]})
    
    @api.constrains('name')
    def _check_codigo_unico(self):
        for record in self:
            if self.search_count([('id', '!=', record.id), ('name', '=ilike', (record.name or '').strip())]):
                raise ValidationError("Este código ya está utilizado, debe ser único.")

    @api.constrains('name')
    def _check_codigo_valido(self):
        for record in self:
            if len((record.name or '').strip()) == 0:
                raise ValidationError("El código no puede estar vacío.")
            
    @api.constrains('sTitulo')
    def _check_titulo_valido(self):
        for record in self:
            if len((record.sTitutlo or '').strip()) == 0:
                raise ValidationError("El título no puede estar vacío.")
            
    @api.constrains('fPresupuesto')
    def _check_presupuesto_valido(self):
        for record in self:
            if record.fPresupuesto <= 0:
                raise ValidationError("El presupuesto debe ser mayor a 0.")
            
    @api.constrains('dFecha_inicio', 'dFecha_fin')
    def _check_fechas_validas(self):
        for record in self:
            if record.dFecha_fin and record.dFecha_inicio:
                if record.dFecha_fin <= record.dFecha_inicio:
                    raise ValidationError("La fecha de fin debe ser posterior a la fecha de inicio.")
                
    @api.onchange('dFecha_inicio', 'dFecha_fin')
    def _onchange_fechas_validas(self):
        if self.dFecha_fin and self.dFecha_inicio:
            if self.dFecha_fin <= self.dFecha_inicio:
                ahora = fields.Datetime.now()
                un_dia_despues = ahora + timedelta(days=1)
                return {
                    'values': {
                        'fecha_inicio': ahora,
                        'fecha_fin': un_dia_despues                     
                    },
                    'warning': {
                        'title': 'Fechas no válidas',
                        'message': 'La fecha de fin debe ser posterior a la fecha de inicio.'
                    }
                }
                
    @api.depends('financiacion_ids')
    def _compute_presupuesto(self):
        for record in self:
            record.fPresupuesto = sum(record.financiacion_ids.mapped('fImporte'))