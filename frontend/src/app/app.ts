import { Component, signal } from '@angular/core';
import { RouterOutlet, RouterModule, Router, NavigationEnd } from '@angular/router';
import { CommonModule } from '@angular/common';
import { filter } from 'rxjs/operators';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterModule],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App {
  protected readonly title = signal('frontend');

  constructor(private router: Router) {
    // DETECTOR INTELIGENTE DE NAVEGACIÓN MANUAL
    this.router.events.pipe(
      filter(event => event instanceof NavigationEnd)
    ).subscribe((event: any) => {
      const ruta = event.urlAfterRedirects || event.url;
      
      // Si el usuario vuelve a la bienvenida o al login de forma manual, limpiamos los layouts
      if (ruta === '/' || ruta === '/login' || ruta === '') {
        localStorage.removeItem('rol_usuario');
        localStorage.removeItem('usuario_activo');
      }
    });
  }

  /**
   * Verifica si la URL corresponde a una zona pública.
   */
  esRutaPublica(): boolean {
    const url = this.router.url;
    return url === '/' || url === '/login' || url === '';
  }

  /**
   * Renderiza el menú del Administrador.
   */
  esAdmin(): boolean {
    if (this.esRutaPublica()) return false;
    const rol = localStorage.getItem('rol_usuario');
    return rol === 'admin' && !this.router.url.startsWith('/instructor');
  }

  /**
   * Renderiza el menú del Instructor.
   */
  esInstructor(): boolean {
    if (this.esRutaPublica()) return false;
    const rol = localStorage.getItem('rol_usuario');
    return rol === 'instructor' || this.router.url.startsWith('/instructor');
  }

  /**
   * Obtiene el nombre del usuario para el Topbar.
   */
  obtenerUsuarioActivo(): string {
    return localStorage.getItem('usuario_activo') || 'Usuario Técnico';
  }

  /**
   * Limpieza de sesión al presionar "Salir".
   */
  cerrarSesion(): void {
    if (confirm('¿Está seguro de que desea salir del sistema de control?')) {
      localStorage.clear();
      sessionStorage.clear();
      this.router.navigate(['/login']);
    }
  }
}