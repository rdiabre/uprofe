# -*- coding: utf-8 -*-
# Autora: Isabel Cherino

from odoo import api, models

from .estilos_erasmus import cargar_css


class OfertaErasmusReport(models.AbstractModel):
    _name = 'report.uprofe.report_oferta_erasmus'
    _description = 'Informe de oferta Erasmus'

    @api.model
    def _get_report_values(self, docids, data=None):
        model = 'uprofe.universidad_destino'
        return {
            'doc_ids': docids,
            'doc_model': model,
            'docs': self.env[model].browse(docids),
            'estilos_erasmus': cargar_css('oferta_erasmus.css'),
        }
