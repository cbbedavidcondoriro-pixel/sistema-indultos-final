import { Component, OnInit, OnDestroy, ChangeDetectorRef } from '@angular/core'; 
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-visitas',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './visitas.component.html',
  styleUrls: ['./visitas.component.css']
})
export class VisitasComponent implements OnInit, OnDestroy {
  visitas: any[] = [];
  historial: any[] = [];
  reos: any[] = [];
  
  visitaForm: any = {
    nombre_visitante: '',
    ci: '',
    id_reo: '',
    parentesco: '',
    horas_permitidas: 2
  };

  private urlBackend = 'http://localhost:5000/api/visitas';
  private timerIntervalId: any = null;

  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.cargarDatos();
  }

  ngOnDestroy(): void {
    this.detenerReloj();
  }

  detenerReloj(): void {
    if (this.timerIntervalId) {
      clearInterval(this.timerIntervalId);
      this.timerIntervalId = null;
    }
  }

  iniciarReloj(): void {
    this.detenerReloj();
    this.timerIntervalId = setInterval(() => {
      this.actualizarRelojes();
    }, 1000);
  }

  cargarDatos(): void {
    this.http.get<any>(this.urlBackend, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res && res.success) {
          this.visitas = (res.visitas || []).map((v: any) => ({
            ...v,
            tiempoRestante: 'Calculando...',
            esExpirado: false
          }));
          
          this.reos = res.reos || [];
          this.historial = res.historial || []; // Cargamos la bitácora de salidas
          
          this.actualizarRelojes();
          this.cdr.detectChanges();
          
          if (this.visitas.length > 0) {
            this.iniciarReloj();
          }
        }
      },
      error: (err) => {
        console.error('Error al cargar datos de visitas:', err);
      }
    });
  }

  guardar(): void {
    this.http.post<any>(`${this.urlBackend}/agregar`, this.visitaForm, { withCredentials: true }).subscribe({
      next: (res) => {
        if (res.success) {
          alert(res.message);
          this.resetForm();
          this.cargarDatos();
        } else {
          alert(res.message);
        }
      },
      error: (err) => {
        console.error('Error al registrar visita:', err);
        alert(err.error?.message || 'Ocurrió un error al registrar el acceso.');
      }
    });
  }

  eliminar(id: number): void {
    if (confirm('¿Confirmar salida del ciudadano y archivar el pase de control?')) {
      this.http.delete<any>(`${this.urlBackend}/eliminar/${id}`, { withCredentials: true }).subscribe({
        next: (res) => {
          if (res.success) {
            alert(res.message);
            this.cargarDatos();
          }
        },
        error: (err) => console.error('Error al registrar salida:', err)
      });
    }
  }

  actualizarRelojes(): void {
    if (!this.visitas || this.visitas.length === 0) return;

    const ahora = new Date().getTime();

    this.visitas.forEach(v => {
      if (!v || !v.fecha) return;

      try {
        const partes = v.fecha.split(" ");
        if (partes.length < 2) return;

        const partesFecha = partes[0].split("-");
        const partesHora = partes[1].split(":");

        const fechaInicio = new Date(
          parseInt(partesFecha[0], 10),
          parseInt(partesFecha[1], 10) - 1,
          parseInt(partesFecha[2], 10),
          parseInt(partesHora[0], 10),
          parseInt(partesHora[1], 10),
          parseInt(partesHora[2], 10)
        ).getTime();

        const horasMililisegundos = parseFloat(v.horas_permitidas) * 60 * 60 * 1000;
        const fechaLimite = fechaInicio + horasMililisegundos;
        const milisegundosRestantes = fechaLimite - ahora;

        if (milisegundosRestantes <= 0) {
          v.tiempoRestante = "TIEMPO AGOTADO";
          v.esExpirado = true;
        } else {
          const totalSegundos = Math.floor(milisegundosRestantes / 1000);
          const horas = Math.floor(totalSegundos / 3600);
          const minutos = Math.floor((totalSegundos % 3600) / 60);
          const segundos = totalSegundos % 60;

          const hDisplay = horas < 10 ? '0' + horas : horas;
          const mDisplay = minutos < 10 ? '0' + minutos : minutos;
          const sDisplay = segundos < 10 ? '0' + segundos : segundos;

          v.tiempoRestante = `${hDisplay}:${mDisplay}:${sDisplay}`;
          v.esExpirado = false;
        }
      } catch (e) {
        v.tiempoRestante = "Formato inválido";
      }
    });

    this.cdr.detectChanges();
  }

  resetForm(): void {
    this.visitaForm = {
      nombre_visitante: '',
      ci: '',
      id_reo: '',
      parentesco: '',
      horas_permitidas: 2
    };
  }
}