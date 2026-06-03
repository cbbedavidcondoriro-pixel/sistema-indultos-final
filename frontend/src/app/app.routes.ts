import { Routes } from '@angular/router';
import { BienvenidaComponent } from './bienvenida/bienvenida.component';
import { LoginComponent } from './login/login.component';
import { DashboardComponent } from './dashboard/dashboard';
import { ReosComponent } from './reos/reos.component';
import { VisitasComponent } from './visitas/visitas.component';
import { IndultosComponent } from './indultos/indultos.component';
import { ConductaComponent } from './conducta/conducta.component';
import { MedicaComponent } from './medica/medica.component';
import { TalleresComponent } from './talleres/talleres.component';
import { ReportesComponent } from './reportes/reportes.component';
import { AgregarUsuariosComponent } from './usuarios/agregar-usuarios.component';
import { DashboardInstructorComponent } from './instructor/dashboard-instructor.component';

export const routes: Routes = [
  // 1. Páginas de Acceso Público e Iniciales
  { path: '', component: BienvenidaComponent },
  { path: 'login', component: LoginComponent },

  // 2. Ruta Especializada e Independiente del Instructor (Su propia pantalla)
  { path: 'instructor/dashboard-instructor', component: DashboardInstructorComponent },

  // 3. Rutas del Panel Administrativo (Administrador y sus barras)
  { path: 'admin', component: DashboardComponent },
  { path: 'reos', component: ReosComponent }, 
  { path: 'visitas', component: VisitasComponent },
  { path: 'indultos', component: IndultosComponent },
  { path: 'conducta', component: ConductaComponent },
  { path: 'medica', component: MedicaComponent },
  { path: 'talleres', component: TalleresComponent },
  { path: 'reportes', component: ReportesComponent },
  { path: 'usuarios/nuevo', component: AgregarUsuariosComponent },

  // 4. Redirecciones de Control de Errores (SIEMPRE AL FINAL DE TODO)
  { path: '404', redirectTo: '/login', pathMatch: 'full' },
  { path: '**', redirectTo: '/login' } // Si la ruta no existe o falla, al Login por seguridad
];