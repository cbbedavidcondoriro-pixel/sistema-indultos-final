import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule],
  templateUrl: './login.component.html',
  styleUrls: ['./login.component.css']
})
export class LoginComponent {
  username = '';
  password = '';
  mensajeError = '';
  cargando = false;

  constructor(private router: Router) {}

  async enviarFormulario() {
    if (!this.username || !this.password) {
      this.mensajeError = 'Por favor, complete todos los campos requeridos.';
      return;
    }

    this.cargando = true;
    this.mensajeError = '';

    try {
      const respuesta = await fetch('http://localhost:5000/api/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          username: this.username,
          password: this.password
        })
      });

      const resultado = await respuesta.json();

      if (respuesta.ok && resultado.success) {
        // Almacenamos los datos de sesión en el navegador
        localStorage.setItem('id_usuario_activo', resultado.id_usuario);
        localStorage.setItem('usuario_activo', resultado.usuario);
        localStorage.setItem('rol_usuario', resultado.rol);

        this.cargando = false;
        
        // CONTROL PROFESIONAL DE ENRUTAMIENTO POR ROLES
        if (resultado.rol === 'admin') {
          await this.router.navigate(['/admin']);
        } else if (resultado.rol === 'instructor') {
          // Si el rol es instructor, se le redirige a su respectivo módulo de calificación
          await this.router.navigate(['/instructor/dashboard-instructor']);
        } else {
          // Fallback para otros roles del sistema
          await this.router.navigate(['/dashboard-operador']);
        }

      } else {
        this.mensajeError = resultado.error || 'Credenciales inválidas.';
        this.cargando = false;
      }
    } catch (error) {
      console.error('Error de comunicación con el backend:', error);
      this.mensajeError = 'No se pudo conectar con el servidor. Verifica que Flask esté encendido.';
      this.cargando = false;
    }
  }
}