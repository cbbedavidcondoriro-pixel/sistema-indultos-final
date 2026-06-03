import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';

declare const L: any;

@Component({
  selector: 'app-bienvenida',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './bienvenida.component.html',
  styleUrls: ['./bienvenida.component.css']
})
export class BienvenidaComponent implements OnInit {

  ngOnInit(): void {
    // Un retraso de 200ms asegura que el div 'map' ya renderizó en el HTML
    setTimeout(() => {
      this.inicializarMapa();
    }, 200);
  }

  inicializarMapa(): void {
    try {
      // Comprobamos si ya cargó desde el index.html
      if (typeof L !== 'undefined') {
        // Coordenadas de Cochabamba, Bolivia
        const map = L.map('map').setView([-17.397983, -66.160019], 14);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
          maxZoom: 19,
          attribution: '© OpenStreetMap'
        }).addTo(map);

        L.marker([-17.397983, -66.160019])
          .addTo(map)
          .bindPopup('<b>Centro Penitenciario de Seguridad Media</b><br>Cochabamba, Bolivia.')
          .openPopup();
          
        // Reajusta las dimensiones para evitar que cargue cortado
        map.invalidateSize();
      } else {
        console.error('Leaflet (L) aún no está disponible en el objeto window.');
      }
    } catch (error) {
      console.error('Error al inicializar el mapa:', error);
    }
  }
}