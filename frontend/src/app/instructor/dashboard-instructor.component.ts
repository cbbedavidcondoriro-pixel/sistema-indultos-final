import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-dashboard-instructor',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './dashboard-instructor.component.html',
  styleUrls: ['./dashboard-instructor.component.css']
})
export class DashboardInstructorComponent implements OnInit {
  instructor: any = null;
  reosAsignados: any[] = [];
  cargando = true;
  
  // Estado de las vistas expandibles
  mostrarModalPerfil = false;
  reoSeleccionado: any = null;

  // Parámetros del Formulario de Calificación
  calificacionSeleccionada = 'Excelente (Progreso Óptimo)';
  observacionesInstructor = '';
  horasAcreditar = 4;

  async ngOnInit() {
    await this.cargarDatosInstructor();
  }

  async cargarDatosInstructor() {
    const username = localStorage.getItem('usuario_activo') || 'saul'; // Fallback de seguridad
    try {
      const resp = await fetch(`http://localhost:5000/api/instructor/perfil-completo?username=${username}`);
      const data = await resp.json();
      
      if (data.success) {
        this.instructor = data.instructor;
        this.reosAsignados = data.reos;
      } else {
        console.error('Error de respuesta:', data.message);
      }
    } catch (error) {
      console.error('Error de red en la petición del perfil:', error);
    } finally {
      this.cargando = false;
    }
  }

  togglePerfil(): void {
    this.mostrarModalPerfil = !this.mostrarModalPerfil;
  }

  abrirEvaluacion(reo: any): void {
    this.reoSeleccionado = reo;
    this.observacionesInstructor = reo.observacion_instructor || '';
  }

  cerrarEvaluacion(): void {
    this.reoSeleccionado = null;
    this.observacionesInstructor = '';
  }

  get totalAsignados(): number { return this.reosAsignados.length; }
  get totalPendientes(): number { return this.reosAsignados.filter(r => r.estado_matricula !== 'Finalizado').length; }
  get totalEvaluados(): number { return this.reosAsignados.filter(r => r.estado_matricula === 'Finalizado').length; }

  async guardarCalificacion() {
    if (!this.observacionesInstructor || !this.observacionesInstructor.trim()) {
      alert('Por favor, añada una observación sobre el rendimiento técnico del reo.');
      return;
    }

    try {
      const resp = await fetch('http://localhost:5000/api/instructor/calificar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          id_taller: this.reoSeleccionado.id_taller,
          calificacion: this.calificacionSeleccionada,
          observacion: this.observacionesInstructor.trim(),
          horas_nuevas: this.horasAcreditar
        })
      });

      const res = await resp.json();
      if (res.success) {
        alert('¡Evaluación registrada y firmada con éxito!');
        this.cerrarEvaluacion();
        await this.cargarDatosInstructor(); // Recarga la grilla
      } else {
        alert('Error al guardar: ' + res.message);
      }
    } catch (error) {
      console.error('Error al enviar la calificación:', error);
    }
  }
}