# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class doc_adjunta(models.Model):
    _name = 'uprofe.doc_adjunta'
    _description = 'Documentos adjuntos'
    _order = 'dFechaSubida desc'
    _rec_name = 'name'

    name = fields.Char(string="Número de documento", size=50, required=True)
    sNombreFichero = fields.Char(string="Nombre del fichero", size=100, required=True)
    sTipoDocumento = fields.Char(string="Tipo de documento", size=50)
    dFechaSubida = fields.Date(string="Fecha de subida", required=True, default=fields.Date.today)
    binFichero = fields.Binary(string="Fichero", attachment=True)

    solicitud_id = fields.Many2one('uprofe.solicitud', string="Solicitud", required=True)

    @api.constrains('name')
    def _check_name_unique(self):
        for record in self:
            if record.name and self.search_count([
                ("id", "!=", record.id),
                ("name", "=ilike", record.name.strip())
            ]):
                raise ValidationError(
                    "Ya existe un documento con este número."
                )

    @api.constrains('name')
    def _check_name_not_empty(self):
        for record in self:
            if not record.name or not record.name.strip():
                raise ValidationError(
                    "El número de documento no puede estar vacío."
                )

    @api.constrains('sNombreFichero')
    def _check_nombre_fichero_not_empty(self):
        for record in self:
            if len(record.sNombreFichero.strip()) == 0:
                raise ValidationError("El nombre del fichero no puede estar vacío.")

    # ------------------------------------------------------------------
    # Validaciones y reglas de negocio (capa ORM)
    # ------------------------------------------------------------------
    EXTENSIONES_PERMITIDAS = ('pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png')

    sExtension = fields.Char(
        string="Extensión",
        compute='_compute_extension',
    )

    @api.depends('sNombreFichero')
    def _compute_extension(self):
        """Regla: calcula la extensión del fichero a partir de su nombre."""
        for record in self:
            nombre = (record.sNombreFichero or '').strip()
            record.sExtension = nombre.rsplit('.', 1)[-1].lower() if '.' in nombre else ''

    @api.constrains('dFechaSubida')
    def _check_fecha_subida_no_futura(self):
        """Validación: la fecha de subida no puede ser futura."""
        hoy = fields.Date.today()
        for record in self:
            if record.dFechaSubida and record.dFechaSubida > hoy:
                raise ValidationError("La fecha de subida no puede ser futura.")

    @api.constrains('sNombreFichero')
    def _check_extension_permitida(self):
        """Validación: el fichero debe tener una extensión permitida."""
        for record in self:
            nombre = (record.sNombreFichero or '').strip()
            if not nombre:
                continue
            extension = nombre.rsplit('.', 1)[-1].lower() if '.' in nombre else ''
            if extension not in self.EXTENSIONES_PERMITIDAS:
                raise ValidationError(
                    "La extensión del fichero no es válida. Extensiones permitidas: %s."
                    % ", ".join(self.EXTENSIONES_PERMITIDAS)
                )

    def write(self, vals):
        """Reglas: normaliza número y nombre de fichero, y impide cambiar de solicitud."""
        if vals.get('name'):
            vals['name'] = vals['name'].strip().upper()
        if vals.get('sNombreFichero'):
            vals['sNombreFichero'] = vals['sNombreFichero'].strip()
        if 'solicitud_id' in vals:
            for record in self:
                if (vals['solicitud_id'] or False) != record.solicitud_id.id:
                    raise ValidationError("No se puede mover un documento a otra solicitud.")
        return super().write(vals)

    def unlink(self):
        """Regla: no se puede borrar un documento de una solicitud aceptada."""
        aceptada = self.env.ref('uprofe.estado_sol_aceptada', raise_if_not_found=False)
        for record in self:
            if aceptada and record.solicitud_id.estado_solicitud_id == aceptada:
                raise ValidationError(
                    "No se puede eliminar el documento %s porque su solicitud ya está aceptada." % record.name
                )
        return super().unlink()

    @api.onchange('sNombreFichero')
    def _onchange_nombre_fichero(self):
        """Regla: sugiere el tipo de documento según la extensión y avisa si no es válida."""
        nombre = (self.sNombreFichero or '').strip()
        if not nombre:
            return
        extension = nombre.rsplit('.', 1)[-1].lower() if '.' in nombre else ''
        if extension not in self.EXTENSIONES_PERMITIDAS:
            return {
                'warning': {
                    'title': "Extensión no válida",
                    'message': "Extensiones permitidas: %s." % ", ".join(self.EXTENSIONES_PERMITIDAS),
                }
            }
        if not self.sTipoDocumento:
            self.sTipoDocumento = 'Imagen' if extension in ('jpg', 'jpeg', 'png') else 'Documento'
