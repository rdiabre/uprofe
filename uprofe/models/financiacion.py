# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError

class financiacion(models.Model):
    _name = 'uprofe.financiacion'
    _description = 'Financiación de los proyectos de investigación'
    
    name = fields.Char(string="Código de la financiación", required=True)
    fImporte = fields.Float(string="Importe", digits="Account", required=True, default=1000)
    dFecha_concesion = fields.Datetime(string="Fecha de concesión", autodate=True, required=True)
    
    proyecto_investigacion_id = fields.Many2one('uprofe.proyecto_investigacion', string="Proyecto de investigación", required=True)
    empresa_id = fields.Many2one('uprofe.empresa', string="Empresa financiadora", required=True)
    persona_ids = fields.Many2many('uprofe.persona', string="Personas financiadas")
    
    def action_print_financiacion(self):
        self.ensure_one()
        report = self.env.ref('uprofe.action_uprofe_financiacion_report', raise_if_not_found=False)
        if not report:
            report = self.env['ir.actions.report'].search(
                [('report_name','=','uprofe.uprofe_financiacion_template')], limit=1
            )
        
        if not report:
            from odoo.exceptions import UserError
            raise UserError(
                "No se encontró la accion del informe 'uprofe.action_uprofe_financiacion_report' "
                "ni un reporte con report_name='uprofe.uprofe_financiacion_template'."
            )
        
        return report.report_action(self)
    
    def btn_desvincular_personas(self):
        self.write({'persona_ids': [(5,)]})
    
    @api.constrains('name')
    def _check_codigo_unico(self):
        for record in self:
            if self.search_count([('id', '!=', record.id), ('name', '=ilike', (record.name or '').strip())]):
                raise ValidationError("Ya existe una financiación con este código, debe ser único.")
    
    @api.constrains('name')
    def _check_codigo_valido(self):
        for record in self:
            if len((record.name or '').strip()) == 0:
                raise ValidationError("El código no puede estar vacío.")
            
    @api.constrains('fImporte')
    def _check_importe_valido(self):
        for record in self:
            if record.fImporte <= 0:
                raise ValidationError("El importe no puede ser 0 o negativo")
            
    @api.onchange('fImporte')
    def _onchange_importe_valido(self):
        if self.fImporte <= 0:
            return {
                'value': {'fImporte': 1000},
                'warning': {
                    'title': "Importe no válido",
                    'message': "El importe no puede ser menor o igual a 0."
                }
            }
