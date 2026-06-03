import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-medica',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './medica.component.html',
  styleUrls: ['./medica.component.css']
})
export class MedicaComponent implements OnInit {
  reos: any[] = [];
  historial: any[] = [];
  filtroTexto: string = '';
  
  // Guardará los datos del interno seleccionado en el formulario para mostrar su foto
  reoSeleccionado: any = null;

  medicaForm = {
    id_reo: '',
    diagnostico: '',
    fecha_consulta: '',
    descripcion_sintomas: '',
    tratamiento_requerido: '',
    cronico: false
  };

  private apiUrl = 'http://localhost:5000/api/medica';

  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.cargarModulo();
  }

  cargarModulo(): void {
    this.http.get<any>(this.apiUrl, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.reos = res.reos || [];
          this.historial = res.historial || [];
          
          // Renderizado inmediato al primer clic de carga
          this.cdr.detectChanges();
        }
      },
      error: (err) => {
        console.error('Error al sincronizar el historial clínico:', err);
        this.reos = [];
        this.historial = [];
        this.cdr.detectChanges();
      }
    });
  }

  // Se ejecuta cada vez que el usuario cambia de interno en el Select
  onReoChange(): void {
    if (!this.medicaForm.id_reo) {
      this.reoSeleccionado = null;
      return;
    }
    // Buscamos el objeto del reo correspondiente para pintar la foto
    this.reoSeleccionado = this.reos.find(r => r.id == this.medicaForm.id_reo) || null;
  }

  registrarFicha(): void {
    this.http.post<any>(`${this.apiUrl}/registrar`, this.medicaForm, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res.success) {
          alert(res.message);
          this.resetForm();
          this.cargarModulo();
        }
      },
      error: (err) => {
        console.error('Error al guardar el expediente clínico:', err);
        alert('Ocurrió un error al intentar archivar la ficha médica.');
      }
    });
  }

  get historialFiltrado() {
    return this.historial.filter(hm => 
      hm.interno.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      hm.diagnostico.toLowerCase().includes(this.filtroTexto.toLowerCase()) ||
      hm.ci.includes(this.filtroTexto)
    );
  }

  resetForm(): void {
    this.medicaForm = {
      id_reo: '',
      diagnostico: '',
      fecha_consulta: '',
      descripcion_sintomas: '',
      tratamiento_requerido: '',
      cronico: false
    };
    this.reoSeleccionado = null;
  }
}