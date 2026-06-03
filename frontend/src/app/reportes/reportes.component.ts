import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-reportes',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './reportes.component.html',
  styleUrls: ['./reportes.component.css']
})
export class ReportesComponent implements OnInit {
  reos: any[] = [];
  poblacion: any[] = [];
  filtroTexto: string = '';

  totalActivos: number = 0;
  faltasCriticas: number = 0;
  pacientesCronicos: number = 0;
  visitasMes: number = 0;
  talleresActivos: number = 0;
  tramitesTotales: number = 0;

  idReoSeleccionado: string = '';
  reo: any = null;
  condenaTexto: string = '';
  visitas: any[] = [];
  incidentes: any[] = [];
  medicos: any[] = [];
  talleres: any[] = [];

  private apiUrl = 'http://localhost:5000/api/reportes';

  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.cargarDashboard();
  }

  cargarDashboard(): void {
    this.http.get<any>(`${this.apiUrl}/dashboard`, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.reos = res.reos || [];
          this.poblacion = res.poblacion || [];
          this.totalActivos = res.total_activos || 0;
          this.faltasCriticas = res.faltas_criticas || 0;
          this.pacientesCronicos = res.pacientes_cronicos || 0;
          this.visitasMes = res.visitas_mes || 0;
          this.talleresActivos = res.talleres_activos || 0;
          this.tramitesTotales = res.tramites_totales || 0;
          this.cdr.detectChanges();
        }
      },
      error: (err) => console.error('Error cargando central de reportes:', err)
    });
  }

  consultarHistorial(): void {
    if (!this.idReoSeleccionado) {
      this.reo = null;
      return;
    }

    this.http.get<any>(`${this.apiUrl}/expediente/${this.idReoSeleccionado}`, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.reo = res.reo;
          this.condenaTexto = res.condena_texto;
          this.visitas = res.visitas || [];
          this.incidentes = res.incidentes || [];
          this.medicos = res.medicos || [];
          this.talleres = res.talleres || [];
          this.cdr.detectChanges();
        }
      },
      error: (err) => {
        console.error('Error al compilar expediente unificado:', err);
        alert('No se pudo estructurar el historial del interno seleccionado.');
      }
    });
  }

  get tableFilter() {
    if (!this.filtroTexto.trim()) return this.poblacion;
    const busqueda = this.filtroTexto.toLowerCase().trim();
    return this.poblacion.filter(p => 
      p.nombre.toLowerCase().includes(busqueda) ||
      p.apellido.toLowerCase().includes(busqueda) ||
      p.ci.includes(busqueda) ||
      p.delito.toLowerCase().includes(busqueda) ||
      p.pabellon.toLowerCase().includes(busqueda)
    );
  }

  verReporteGeneral(): void {
    this.reo = null;
    this.idReoSeleccionado = '';
    this.filtroTexto = '';
    this.cargarDashboard();
  }

  ejecutarImpresion(): void {
    window.print();
  }
}