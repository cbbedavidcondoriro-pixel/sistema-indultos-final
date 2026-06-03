import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-talleres',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './talleres.component.html',
  styleUrls: ['./talleres.component.css']
})
export class TalleresComponent implements OnInit {
  reos: any[] = [];
  instructores: any[] = [];
  talleres: any[] = [];
  filtroTexto: string = '';
  
  reoSeleccionado: any = null;

  // Formulario adaptado con valores iniciales limpios
  tallerForm = {
    id_reo: '',
    id_instructor: '',
    nombre_curso: '',
    horario: '09:00 - 12:00',
    fecha_inscripcion: ''
  };

  private apiUrl = 'http://localhost:5000/api/talleres';

  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.cargarPanel();
  }

  cargarPanel(): void {
    this.http.get<any>(this.apiUrl, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.reos = res.reos || [];
          this.instructores = res.instructores || [];
          this.talleres = res.talleres || [];
          this.cdr.detectChanges();
        }
      },
      error: (err) => {
        console.error('Error al sincronizar el padrón de readaptación:', err);
        this.cdr.detectChanges();
      }
    });
  }

  // Se activa al cambiar de Curso y trae únicamente los instructores que tienen esa especialidad
  onCursoChange(): void {
    this.tallerForm.id_instructor = ''; // Reseteamos el campo anterior por seguridad
    
    // Mapeamos el nombre base para la búsqueda (Ej: extraer "Carpintería" de "Carpintería y Ebanistería")
    const palabraClave = this.tallerForm.nombre_curso.split(' ')[0];

    if (!palabraClave) {
      this.cargarPanel();
      return;
    }

    this.http.get<any>(`${this.apiUrl}?filtrar_especialidad=${palabraClave}`).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.instructores = res.instructores || [];
          this.cdr.detectChanges();
        }
      }
    });
  }

  // Detecta el cambio en el selector de reos para pintar la foto al instante
  onReoChange(): void {
    if (!this.tallerForm.id_reo) {
      this.reoSeleccionado = null;
      return;
    }
    this.reoSeleccionado = this.reos.find(r => r.id == this.tallerForm.id_reo) || null;
  }

  registrarProgreso(): void {
    this.http.post<any>(`${this.apiUrl}/registrar`, this.tallerForm, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res.success) {
          alert(res.message);
          this.resetForm();
          this.cargarPanel();
        }
      },
      error: (err) => {
        console.error('Error al asentar créditos académicos:', err);
        alert('No se pudo registrar la asignación en el sistema.');
      }
    });
  }

  get talleresFiltrados() {
    return this.talleres.filter(t => 
      t.interno.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      t.nombre_curso.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      t.instructor.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      t.ci.includes(this.filtroTexto)
    );
  }

  resetForm(): void {
    this.tallerForm = {
      id_reo: '',
      id_instructor: '',
      nombre_curso: '',
      horario: '09:00 - 12:00',
      fecha_inscripcion: ''
    };
    this.reoSeleccionado = null;
    this.cargarPanel(); // Restablece instructores generales
  }
}