/** @odoo-module **/

import { registry } from '@web/core/registry';
import { Component, useState, onWillStart } from '@odoo/owl';
import { useService } from "@web/core/utils/hooks";

// Componente para poner las notas de un acta en borrador sin entrar en el formulario. Se elige el acta
// en el desplegable y se ven sus alumnos con la nota y la calificación (como en la EPD 10)
class CalificarComponente extends Component {
    setup() {
        this.state = useState({
            actaList: [],       // actas en borrador
            actaId: "",         // acta elegida
            acta: false,        // resumen del acta elegida
            lineaList: [],      // notas del acta elegida
        })
        this.orm = useService("orm")
        this.notification = useService("notification")
        this.calificaciones = {suspenso: "Suspenso", aprobado: "Aprobado", notable: "Notable",
                               sobresaliente: "Sobresaliente", matricula: "Matrícula de honor"}

        onWillStart(async () => {
            await this.getActas()
        })
    }

    async getActas() {
        this.state.actaList = await this.orm.searchRead("uprofe.acta", [['selEstado', '=', 'borrador']],
            ["name", "dFecha", "iNum_alumnos"])
    }

    async elegirActa(e) {
        this.state.actaId = e.target.value
        await this.getLineas()
    }

    async getLineas() {
        if (!this.state.actaId) {
            this.state.acta = false
            this.state.lineaList = []
            return
        }
        const id = parseInt(this.state.actaId)
        const actas = await this.orm.searchRead("uprofe.acta", [['id', '=', id]],
            ["name", "asignatura_id", "profesor_id", "iNum_alumnos", "iNum_aprobados", "iNum_suspensos", "fNota_media"])
        this.state.acta = actas[0]
        this.state.lineaList = await this.orm.searchRead("uprofe.linea_acta", [['acta_id', '=', id]],
            ["iNum_linea", "alumno_id", "expediente_id", "fNota", "selCalificacion"])
    }

    // La nota se guarda al cambiarla (orm.write) y se vuelven a leer las líneas para ver la calificación nueva
    async updateNota(e, linea) {
        await this.orm.write("uprofe.linea_acta", [linea.id], {fNota: e.target.value})
        await this.getLineas()
    }

    // Llama al botón "Cargar alumnos" del acta: llamada RPC a un método del modelo (Parte V: integración con el backend)
    async cargarAlumnos() {
        await this.orm.call("uprofe.acta", "btn_cargar_alumnos", [[parseInt(this.state.actaId)]])
        await this.getLineas()
        await this.getActas()
    }

    // Llama al botón "Publicar" del acta. Al publicarse ya no está en borrador: desaparece del desplegable
    async publicar() {
        await this.orm.call("uprofe.acta", "btn_submit_to_publicada", [[parseInt(this.state.actaId)]])
        this.notification.add("Acta publicada. Las asignaturas aprobadas se han añadido a los expedientes.", {type: "success"})
        this.state.actaId = ""
        await this.getLineas()
        await this.getActas()
    }

    // Clase de la fila según la nota
    claseFila(linea) {
        if (linea.fNota >= 5) {
            return "table-success"
        }
        return "table-danger"
    }
}

CalificarComponente.template = 'owl.CalificarComponente';
registry.category('actions').add('owl.action_CalificarComponente_js', CalificarComponente);
