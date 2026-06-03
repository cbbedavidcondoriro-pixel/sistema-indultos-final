import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-indultos',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './indultos.component.html',
  styleUrls: ['./indultos.component.css']
})
export class IndultosComponent implements OnInit {
  indultos: any[] = [];
  internos: any[] = [];
  filtroTexto: string = '';
  
  stats = {
    total: 0,
    pendientes: 0,
    aprobados: 0,
    rechazados: 0
  };

  indultoForm = {
    id_reo: '',
    motivo: ''
  };

  private urlBackend = 'http://localhost:5000/api/indultos';

  // Inyectamos ChangeDetectorRef igual que en el Dashboard para forzar el redibujado inmediato
  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.cargarDatos();
  }

  cargarDatos(): void {
    this.http.get<any>(this.urlBackend, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.indultos = res.indultos || [];
          this.internos = res.internos || [];
          this.stats = res.stats || { total: 0, pendientes: 0, aprobados: 0, rechazados: 0 };
          
          // FORZAMOS A ANGULAR A PINTAR LA DATA INMEDIATAMENTE SIN ESPERAR DOBLE CLIC
          this.cdr.detectChanges();
        }
      },
      error: (err) => {
        console.error('Error al cargar panel de indultos:', err);
        this.indultos = [];
        this.internos = [];
        this.stats = { total: 0, pendientes: 0, aprobados: 0, rechazados: 0 };
        this.cdr.detectChanges(); // Forzar actualización incluso en caso de error
      }
    });
  }

  guardar(): void {
    this.http.post<any>(`${this.urlBackend}/agregar`, this.indultoForm, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res.success) {
          alert(res.message);
          this.resetForm();
          this.cargarDatos();
        }
      },
      error: (err) => {
        console.error('Error al tramitar indulto:', err);
        alert('Ocurrió un error al intentar registrar el expediente.');
      }
    });
  }

  cambiarEstado(idIndulto: number, estadoDestino: string): void {
    const resolucion = prompt(`Ingrese los argumentos y justificación legal para cambiar el estado a [${estadoDestino.toUpperCase()}]:`);
    
    if (resolucion === null) return; // Operación cancelada por el usuario
    if (resolucion.trim() === '') {
      alert('La resolución jurídica es obligatoria para cambiar el estado del trámite.');
      return;
    }

    this.http.put<any>(`${this.urlBackend}/evaluar/${idIndulto}`, {
      estado: estadoDestino,
      resolucion: resolucion
    }, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res.success) {
          alert(res.message);
          this.cargarDatos();
        }
      },
      error: (err) => console.error('Error al actualizar dictamen:', err)
    });
  }

  get indultosFiltrados() {
    return this.indultos.filter(i => 
      i.interno.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      i.delito.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      i.ci.includes(this.filtroTexto)
    );
  }

  resetForm(): void {
    this.indultoForm = {
      id_reo: '',
      motivo: ''
    };
  }
}