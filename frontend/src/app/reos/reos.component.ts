import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpClientModule } from '@angular/common/http';

@Component({
  selector: 'app-reos',
  standalone: true,
  imports: [CommonModule, FormsModule, HttpClientModule],
  templateUrl: './reos.component.html',
  styleUrls: ['./reos.component.css']
})
export class ReosComponent implements OnInit {
  listaReos: any[] = [];
  
  reoForm: any = {
    id: null,
    nombre: '',
    apellido: '',
    alias: '',
    ci: '',
    delito: '',
    fecha: '',           
    tiempo: '',          
    pabellon: 'Bloque A',
    nivel_peligrosidad: 'Media', 
    estado: 'activo'             
  };

  // Atributos declarados de forma explícita para evitar errores de compilación
  tipoTiempo: string = 'meses'; 
  fotoSeleccionada: File | null = null;
  vistaPreviaFoto: string | null = null; 

  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.cargarReos();
  }

  cargarReos(): void {
    this.http.get<any[]>('http://localhost:5000/api/reos', { withCredentials: true }).subscribe({
      next: (res: any[]) => {
        this.listaReos = res || [];
        this.cdr.detectChanges();
      },
      error: (err: any) => {
        console.error('Error al traer internos:', err);
        this.listaReos = [];
        this.cdr.detectChanges();
      }
    });
  }

  onFileSelected(event: any): void {
    if (event.target.files && event.target.files.length > 0) {
      this.fotoSeleccionada = event.target.files[0];
      
      // SOLUCIÓN AL ERROR DE BLOB NULL: Validamos explícitamente que exista el archivo
      if (this.fotoSeleccionada) {
        const reader = new FileReader();
        reader.onload = () => {
          this.vistaPreviaFoto = reader.result as string;
          this.cdr.detectChanges();
        };
        reader.readAsDataURL(this.fotoSeleccionada);
      }
    }
  }

  guardar(): void {
    const formData = new FormData();
    
    let mesesTotales = parseInt(this.reoForm.tiempo) || 0;
    if (this.tipoTiempo === 'anios') {
      mesesTotales = mesesTotales * 12;
    }

    Object.keys(this.reoForm).forEach(key => {
      if (key === 'tiempo') {
        formData.append('tiempo', mesesTotales.toString());
      } else if (this.reoForm[key] !== null && this.reoForm[key] !== undefined) {
        formData.append(key, this.reoForm[key]);
      }
    });

    if (this.fotoSeleccionada) {
      formData.append('foto', this.fotoSeleccionada, this.fotoSeleccionada.name);
    }

    this.http.post<any>('http://localhost:5000/api/reos/guardar', formData, { withCredentials: true }).subscribe({
      next: (res: any) => {
        alert(res.message || 'Expediente penal guardado con éxito.');
        this.resetForm();
        this.cargarReos();
      },
      error: (err: any) => {
        console.error('Error al guardar expediente:', err);
        alert('Error en el servidor al procesar el expediente.');
      }
    });
  }

  editar(id: number): void {
    this.http.get<any>(`http://localhost:5000/api/reos/editar/${id}`, { withCredentials: true }).subscribe({
      next: (res: any) => {
        if (res && res.reo_edit) {
          const tiempoBD = res.reo_edit.tiempo_condena || 0;
          
          if (tiempoBD >= 12 && tiempoBD % 12 === 0) {
            this.reoForm.tiempo = tiempoBD / 12;
            this.tipoTiempo = 'anios';
          } else {
            this.reoForm.tiempo = tiempoBD;
            this.tipoTiempo = 'meses';
          }

          this.reoForm.id = res.reo_edit.id;
          this.reoForm.nombre = res.reo_edit.nombre;
          this.reoForm.apellido = res.reo_edit.apellido;
          this.reoForm.alias = res.reo_edit.alias || '';
          this.reoForm.ci = res.reo_edit.ci;
          this.reoForm.delito = res.reo_edit.delito;
          this.reoForm.fecha = res.reo_edit.fecha_ingreso; 
          this.reoForm.pabellon = res.reo_edit.pabellon;
          this.reoForm.nivel_peligrosidad = res.reo_edit.nivel_peligrosidad;
          this.reoForm.estado = res.reo_edit.estado;

          if (res.reo_edit.foto) {
            this.vistaPreviaFoto = `http://localhost:5000/static/uploads/reos/${res.reo_edit.foto}`;
          } else {
            this.vistaPreviaFoto = `http://localhost:5000/static/uploads/reos/default_reo.png`;
          }
        }
        
        if (res && res.reos) {
          this.listaReos = res.reos;
        }
        this.cdr.detectChanges();
      },
      error: (err: any) => {
        console.error('Error al precargar datos del interno:', err);
      }
    });
  }

  eliminar(id: number): void {
    if (confirm('¿Está seguro de eliminar permanentemente este expediente penal?')) {
      this.http.delete<any>(`http://localhost:5000/api/reos/eliminar/${id}`, { withCredentials: true }).subscribe({
        next: (res: any) => {
          alert(res.message || 'Registro eliminado.');
          this.cargarReos();
        },
        error: (err: any) => {
          console.error('Error al borrar de la BD:', err);
        }
      });
    }
  }

  resetForm(): void {
    this.reoForm = {
      id: null,
      nombre: '',
      apellido: '',
      alias: '',
      ci: '',
      delito: '',
      fecha: '',
      tiempo: '',
      pabellon: 'Bloque A',
      nivel_peligrosidad: 'Media',
      estado: 'activo'
    };
    this.tipoTiempo = 'meses';
    this.fotoSeleccionada = null;
    this.vistaPreviaFoto = null;
    this.cdr.detectChanges();
  }
}