import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-conducta',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './conducta.component.html',
  styleUrls: ['./conducta.component.css']
})
export class ConductaComponent implements OnInit {
  reos: any[] = [];
  incidentes: any[] = [];
  filtroTexto: string = ''; // Filtro profesional en tiempo real

  // Estado del formulario reactivo
  incidenteForm = {
    id_reo: '',
    gravedad: 'Leve',
    fecha_incidente: '',
    descripcion: '',
    sancion_aplicada: ''
  };

  private apiUrl = 'http://localhost:5000/api/conducta';

  // Inyectamos ChangeDetectorRef para pintar todo al instante con 1 solo clic
  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.cargarPanel();
  }

  cargarPanel(): void {
    this.http.get<any>(this.apiUrl, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.reos = res.reos || [];
          this.incidentes = res.incidentes || [];
          
          // FORZAMOS A ANGULAR A REDIBUJAR LA PANTALLA INMEDIATAMENTE
          this.cdr.detectChanges();
        }
      },
      error: (err) => {
        console.error('Error al sincronizar el libro de disciplina:', err);
        this.reos = [];
        this.incidentes = [];
        this.cdr.detectChanges();
      }
    });
  }

  registrarSancion(): void {
    this.http.post<any>(`${this.apiUrl}/registrar`, this.incidenteForm, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res.success) {
          alert(res.message);
          this.resetForm();
          this.cargarPanel(); // Refrescar tabla en tiempo real con detectChanges() interno
        }
      },
      error: (err) => {
        console.error('Error al asentar la infracción:', err);
        alert('No se pudo registrar la penalización en el sistema corporativo.');
      }
    });
  }

  // Filtrado profesional dinámico para auditorías rápidas
  get incidentesFiltrados() {
    return this.incidentes.filter(inc => 
      inc.interno.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      inc.descripcion.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      inc.sancion_aplicada.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      inc.ci.includes(this.filtroTexto)
    );
  }

  resetForm(): void {
    this.incidenteForm = {
      id_reo: '',
      gravedad: 'Leve',
      fecha_incidente: '',
      descripcion: '',
      sancion_aplicada: ''
    };
  }
}