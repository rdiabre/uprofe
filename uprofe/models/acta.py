# -*- coding: utf-8 -*-

from odoo import models, fields, api

NOTA_APROBADO = 5


class Acta(models.Model):
    _name = 'uprofe.acta'
    _description = 'UPROFE Acta'
    _order = 'dFecha desc, iNum_acta desc'

    # Número de acta: el siguiente al último que existe (se usa como valor por defecto)
    def _siguiente_numero(self):
        ultima = self.search([], order='iNum_acta desc', limit=1)
        return ultima.iNum_acta + 1

    # PK
    iNum_acta = fields.Integer(string="Número de acta", required=True, default=_siguiente_numero)
    dFecha = fields.Date(string="Fecha", required=True, default=fields.Date.today)
    binFirma = fields.Binary(string="Firma del profesor")
    selEstado = fields.Selection([('borrador', 'Borrador'),
                                  ('publicada', 'Publicada'),
                                  ('cerrada', 'Cerrada')],
                                 string="Estado", default='borrador')

    # Asignatura del acta y profesor que la firma
    asignatura_id = fields.Many2one('uprofe.asignatura', string="Asignatura", required=True, ondelete='restrict')
    profesor_id = fields.Many2one('uprofe.profesor', string="Profesor", required=True, ondelete='restrict')
    # Un acta contiene las notas de sus alumnos (1,N)
    linea_ids = fields.One2many('uprofe.linea_acta', 'acta_id', string="Notas")
    # Y puede recibir reclamaciones (0,N)
    reclamacion_ids = fields.One2many('uprofe.reclamacion', 'acta_id', string="Reclamaciones")

    # Campos calculados (store=True para poder usarlos en los filtros y en el informe)
    # Nombre que se muestra al elegir el acta: "Acta 4 - Bases de Datos"
    name = fields.Char(string="Acta", compute='_compute_name', store=True)
    iNum_alumnos = fields.Integer(string="Alumnos", compute='_compute_resumen', store=True)
    iNum_aprobados = fields.Integer(string="Aprobados", compute='_compute_resumen', store=True)
    iNum_suspensos = fields.Integer(string="Suspensos", compute='_compute_resumen', store=True)
    fNota_media = fields.Float(string="Nota media", compute='_compute_resumen', store=True, digits=(4, 2))
    fPorcentaje_aprobados = fields.Float(string="% de aprobados", compute='_compute_resumen', store=True)
    iNum_pendientes = fields.Integer(string="Reclamaciones pendientes", compute='_compute_pendientes')

    _sql_constraints = [
        ('num_acta_unique', 'unique("iNum_acta")', 'Ya existe un acta con este número.'),
    ]

    @api.depends('iNum_acta', 'asignatura_id')
    def _compute_name(self):
        for record in self:
            asignatura = record.asignatura_id.name
            if not asignatura:
                asignatura = ''
            record.name = f"Acta {record.iNum_acta} - {asignatura}"

    @api.depends('linea_ids', 'linea_ids.fNota')
    def _compute_resumen(self):
        for record in self:
            aprobados = record.linea_ids.filtered(lambda l: l.fNota >= NOTA_APROBADO)
            record.iNum_alumnos = len(record.linea_ids)
            record.iNum_aprobados = len(aprobados)
            record.iNum_suspensos = record.iNum_alumnos - record.iNum_aprobados
            if record.linea_ids:
                record.fNota_media = sum(record.linea_ids.mapped('fNota')) / record.iNum_alumnos
                record.fPorcentaje_aprobados = record.iNum_aprobados * 100 / record.iNum_alumnos
            else:
                record.fNota_media = 0
                record.fPorcentaje_aprobados = 0

    @api.depends('reclamacion_ids', 'reclamacion_ids.selEstado')
    def _compute_pendientes(self):
        for record in self:
            record.iNum_pendientes = len(record.reclamacion_ids.filtered(lambda r: r.selEstado == 'pendiente'))

    # La fecha del acta no puede ser futura
    @api.constrains('dFecha')
    def _check_fecha(self):
        for record in self:
            if record.dFecha > fields.Date.today():
                raise models.ValidationError("La fecha del acta no puede ser posterior a hoy.")

    # Un acta publicada tiene que estar firmada
    @api.constrains('selEstado', 'binFirma')
    def _check_firma(self):
        for record in self:
            if record.selEstado != 'borrador' and not record.binFirma:
                raise models.ValidationError("El acta tiene que estar firmada para publicarla.")

    # Un acta publicada tiene que tener al menos un alumno
    @api.constrains('selEstado', 'linea_ids')
    def _check_lineas(self):
        for record in self:
            if record.selEstado != 'borrador' and not record.linea_ids:
                raise models.ValidationError("No se puede publicar un acta sin alumnos.")

    # El profesor que firma tiene que dar alguna sesión de la asignatura
    @api.constrains('profesor_id', 'asignatura_id')
    def _check_profesor(self):
        for record in self:
            asignaturas = record.profesor_id.sesion_ids.mapped('asignatura_id')
            if record.asignatura_id not in asignaturas:
                raise models.ValidationError(f"{record.profesor_id.name} {record.profesor_id.sApellidos} no da ninguna sesión de {record.asignatura_id.name}.")

    # No puede haber dos actas de la misma asignatura el mismo día
    @api.constrains('asignatura_id', 'dFecha')
    def _check_duplicada(self):
        for record in self:
            repetida = self.search([('id', '!=', record.id),
                                    ('asignatura_id', '=', record.asignatura_id.id),
                                    ('dFecha', '=', record.dFecha)], limit=1)
            if repetida:
                raise models.ValidationError(f"Ya existe el acta {repetida.iNum_acta} de esta asignatura en esa fecha.")

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Añadir una línea por cada alumno matriculado en la asignatura que tenga el expediente abierto
    def btn_cargar_alumnos(self):
        for record in self:
            # Botón
            if record.selEstado != 'borrador':
                raise models.ValidationError("Solo se pueden cargar alumnos en un acta en borrador.")
            # FK: alumnos que van a alguna sesión de la asignatura
            alumnos = self.env['uprofe.alumno'].search([('sesion_ids.asignatura_id', '=', record.asignatura_id.id)])
            if not alumnos:
                raise models.ValidationError(f"No hay alumnos matriculados en {record.asignatura_id.name}.")
            lineas = []
            # Los que ya están en el acta no se vuelven a añadir
            for alumno in alumnos - record.linea_ids.mapped('alumno_id'):
                expediente = self.env['uprofe.expediente'].search([('alumno_id', '=', alumno.id),
                                                                   ('selEstado', '=', 'abierto')], limit=1)
                if expediente:
                    # (0, 0, {...}): crea la línea desde la relación (en lugar de create)
                    lineas.append((0, 0, {'expediente_id': expediente.id, 'fNota': 0}))
            if not lineas:
                raise models.ValidationError("No hay alumnos nuevos con el expediente abierto.")
            # Todas las líneas en un solo write
            record.write({'linea_ids': lineas})

    # Publicar el acta: las asignaturas aprobadas pasan a los expedientes (workflow como en el gym, EPD 5)
    def btn_submit_to_publicada(self):
        for record in self:
            # Botón
            if record.selEstado != 'borrador':
                raise models.ValidationError("Solo se puede publicar un acta en borrador.")
            # Atributo sencillo
            if not record.binFirma:
                raise models.ValidationError("Firma el acta (pestaña Firma) antes de publicarla.")
            # FK
            if not record.linea_ids:
                raise models.ValidationError("El acta no tiene alumnos.")
            record.write({'selEstado': 'publicada'})
            # Los expedientes de los aprobados reciben todos la misma asignatura: un solo write.
            # (4, id): añade la asignatura sin quitar las que ya tenía cada expediente
            aprobados = record.linea_ids.filtered(lambda l: l.fNota >= NOTA_APROBADO)
            aprobados.mapped('expediente_id').write({'asignatura_ids': [(4, record.asignatura_id.id)]})

    # Cerrar el acta: ya no se pueden cambiar las notas
    def btn_submit_to_cerrada(self):
        for record in self:
            # Botón
            if record.selEstado != 'publicada':
                raise models.ValidationError("Solo se puede cerrar un acta publicada.")
            # FK: no puede quedar ninguna reclamación sin resolver
            if record.iNum_pendientes:
                raise models.ValidationError(f"El acta tiene {record.iNum_pendientes} reclamaciones pendientes.")
        self.write({'selEstado': 'cerrada'})

    # Volver a borrador para corregir alguna nota (un acta cerrada ya no)
    def btn_submit_to_borrador(self):
        for record in self:
            # Botón
            if record.selEstado != 'publicada':
                raise models.ValidationError("Solo se puede pasar a borrador un acta publicada.")
            # FK: si ya hay reclamaciones, las notas se cambian con ellas
            if record.reclamacion_ids:
                raise models.ValidationError("El acta tiene reclamaciones: las notas se cambian desde ellas.")
        self.write({'selEstado': 'borrador'})

    # Vaciar el acta (deshacer "Cargar alumnos") si todavía no hay ninguna nota puesta
    def btn_vaciar_acta(self):
        for record in self:
            # Botón
            if record.selEstado != 'borrador':
                raise models.ValidationError("Solo se puede vaciar un acta en borrador.")
            # FK
            if not record.linea_ids:
                raise models.ValidationError("El acta ya está vacía.")
            # Atributo sencillo: si ya hay notas puestas, no se borra nada
            if record.linea_ids.filtered(lambda l: l.fNota > 0):
                raise models.ValidationError("Ya hay notas puestas: quita a mano los alumnos que sobren.")
        # (5,): quita todas las líneas. Como una línea no existe sin su acta (ondelete='cascade'), se borran
        self.write({'linea_ids': [(5,)]})

    # Imprimir el acta en PDF (el informe está en reports/)
    def action_print_acta(self):
        self.ensure_one()
        # Botón: un acta en borrador todavía no se imprime
        if self.selEstado == 'borrador':
            raise models.ValidationError("Publica el acta antes de imprimirla.")
        return self.env.ref('uprofe.action_acta_report').report_action(self)
