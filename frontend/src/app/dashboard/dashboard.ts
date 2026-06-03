import { Component, OnInit, OnDestroy, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { HttpClient, HttpClientModule } from '@angular/common/http';
import Chart from 'chart.js/auto';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule, HttpClientModule],
  templateUrl: './dashboard.html',
  styleUrls: ['./dashboard.css']
})
export class DashboardComponent implements OnInit, OnDestroy {
  total_reos: number = 0;
  total_usuarios: number = 0;
  reos: any[] = [];
  visitas: any[] = [];
  grafica: any = null;

  // Inyectamos ChangeDetectorRef para forzar el redibujado de las tarjetas
  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.obtenerDatosDeFlask();
  }

  ngOnDestroy(): void {
    if (this.grafica) {
      this.grafica.destroy();
    }
  }

  obtenerDatosDeFlask(): void {
    this.http.get<any>('http://localhost:5000/api/admin', { withCredentials: true }).subscribe({
      next: (res: any) => {
        if (res && res.success) {
          // Asignamos los datos reales de la BD
          this.total_reos = res.total_reos;
          this.total_usuarios = res.total_usuarios;
          this.reos = res.reos || [];
          this.visitas = res.visitas || [];
          
          // 1. LE DECIMOS A ANGULAR: "¡Oye, pinta las tarjetas y las tablas ya!"
          this.cdr.detectChanges();

          // 2. ESPERAMOS UN MILISEGUNDO A QUE EL CANVAS EXISTA Y PINTAMOS LA GRÁFICA
          setTimeout(() => {
            this.crearGrafica();
          }, 50);
        }
      },
      error: (err: any) => {
        console.error('Error al conectar con Flask desde Dashboard:', err);
        this.total_reos = 0;
        this.total_usuarios = 0;
        this.reos = [];
        this.visitas = [];
        this.cdr.detectChanges();
        setTimeout(() => this.crearGrafica(), 50);
      }
    });
  }

  crearGrafica(): void {
    const canvas = document.getElementById('grafica1') as HTMLCanvasElement;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    if (this.grafica) {
      this.grafica.destroy();
    }

    this.grafica = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['Población Penal', 'Operadores', 'Visitas'],
        datasets: [{
          label: 'Métricas Actuales',
          data: [this.total_reos, this.total_usuarios, this.visitas.length],
          backgroundColor: ['#10b981', '#3b82f6', '#f59e0b'],
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { 
          legend: { display: false } 
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { precision: 0, color: '#94a3b8' },
            grid: { color: 'rgba(148, 163, 184, 0.1)' }
          },
          x: {
            ticks: { color: '#94a3b8' },
            grid: { display: false }
          }
        }
      }
    });
  }
}