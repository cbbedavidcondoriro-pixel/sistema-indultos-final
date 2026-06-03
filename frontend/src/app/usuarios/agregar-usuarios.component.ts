import { Component, OnInit, ChangeDetectorRef } from '@angular/core'; // <-- Importamos ChangeDetectorRef
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';

@Component({
  selector: 'app-agregar-usuarios',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './agregar-usuarios.component.html',
  styleUrls: ['./agregar-usuarios.component.css']
})
export class AgregarUsuariosComponent implements OnInit {
  // Datos principales del usuario mapeados con el backend Flask
  nuevoUsuario = {
    nombreCompleto: '',
    username: '',
    password: '',
    rol: 'funcionario' 
  };

  // Datos del perfil extendido para instructores técnicos
  datosInstructor = {
    ci: '',
    edad: null as number | null,
    telefono: '',
    especialidades: ''
  };

  fotoSeleccionada: File | null = null;
  
  // Listas de almacenamiento dinámico para las tablas inferiores
  listaUsuarios: any[] = [];
  listaInstructores: any[] = [];
  
  // Catálogo homologado de talleres productivos
  listaEspecialidadesDisponibles: string[] = [
    'Carpintería y Ebanistería',
    'Sastrería y Confección Textil',
    'Metalmecánica y Soldadura',
    'Artesanías en Cuero',
    'Computación e Informática',
    'Panadería y Pastelería'
  ];
  
  especialidadesSeleccionadas: string[] = [];

  // Inyectamos el detector de cambios 'cdr' en el constructor
  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) {}

  ngOnInit(): void {
    // Al entrar al componente desde cualquier botón o ruta, inicializa la carga
    this.cargarTablasDePersonal();
  }

  // Realiza las llamadas secuenciales garantizando el renderizado reactivo inmediato
  cargarTablasDePersonal(): void {
    // 1. Obtener todos los usuarios del sistema primero
    this.http.get<any>('http://localhost:5000/api/admin/usuarios/listar').subscribe({
      next: (resUsuarios) => {
        if (resUsuarios.success) {
          this.listaUsuarios = resUsuarios.usuarios;
        }
        
        // 2. Ejecutar la carga de instructores inmediatamente después
        this.http.get<any>('http://localhost:5000/api/admin/instructores/listar').subscribe({
          next: (resInstructores) => {
            if (resInstructores.success) {
              this.listaInstructores = resInstructores.instructores;
            }
            // SOLUCIÓN AL ERROR: Fuerza a Angular a pintar el HTML al instante sin necesidad de clics
            this.cdr.detectChanges();
          },
          error: (err) => {
            console.error('Error al solicitar instructores:', err);
            this.cdr.detectChanges();
          }
        });

      },
      error: (err) => {
        console.error('Error al solicitar usuarios:', err);
        this.cdr.detectChanges();
      }
    });
  }

  // Captura el archivo binario de la imagen cargada
  onFotoChange(event: any): void {
    if (event.target.files && event.target.files.length > 0) {
      this.fotoSeleccionada = event.target.files[0];
    }
  }

  // Inserta o remueve especialidades dentro del array dinámico de control
  toggleEspecialidad(esp: string): void {
    const index = this.especialidadesSeleccionadas.indexOf(esp);
    if (index > -1) {
      this.especialidadesSeleccionadas.splice(index, 1);
    } else {
      this.especialidadesSeleccionadas.push(esp);
    }
    this.datosInstructor.especialidades = this.especialidadesSeleccionadas.join(', ');
  }

  registrarUsuarioSistema(): void {
    if (!this.nuevoUsuario.nombreCompleto || !this.nuevoUsuario.username || !this.nuevoUsuario.password) {
      alert('Por favor, complete todos los campos obligatorios del usuario.');
      return;
    }

    if (this.nuevoUsuario.rol === 'instructor') {
      if (!this.datosInstructor.ci || !this.datosInstructor.edad || this.especialidadesSeleccionadas.length === 0) {
        alert('Para el rol Instructor, es obligatorio ingresar CI, Edad y al menos una Especialidad técnica.');
        return;
      }
    }

    const formData = new FormData();
    const nombreLimpio = this.nuevoUsuario.nombreCompleto ? this.nuevoUsuario.nombreCompleto.trim() : '';
    formData.append('nombre', nombreLimpio);
    formData.append('username', this.nuevoUsuario.username);
    formData.append('password', this.nuevoUsuario.password);
    formData.append('rol', this.nuevoUsuario.rol);

    if (this.nuevoUsuario.rol === 'instructor') {
      formData.append('ci', this.datosInstructor.ci);
      formData.append('edad', String(this.datosInstructor.edad));
      formData.append('telefono', this.datosInstructor.telefono);
      formData.append('especialidades', this.datosInstructor.especialidades);
      
      if (this.fotoSeleccionada) {
        formData.append('foto', this.fotoSeleccionada);
      }
    }

    this.http.post<any>('http://localhost:5000/api/admin/usuarios/registrar', formData)
      .subscribe({
        next: (res) => {
          if (res.success) {
            alert(res.message || 'Usuario registrado exitosamente.');
            this.limpiarFormulario();
            this.cargarTablasDePersonal(); // <-- Refresca y actualiza la vista tras la inserción
          } else {
            alert('Error en el servidor: ' + res.message);
          }
        },
        error: (err) => {
          console.error('Detalle del error en petición:', err);
          alert(err.error?.message || 'Ocurrió un error de comunicación con el servidor API.');
        }
      });
  }

  limpiarFormulario(): void {
    this.nuevoUsuario = {
      nombreCompleto: '',
      username: '',
      password: '',
      rol: 'funcionario'
    };
    this.datosInstructor = {
      ci: '',
      edad: null,
      telefono: '',
      especialidades: ''
    };
    this.especialidadesSeleccionadas = [];
    this.fotoSeleccionada = null;
    this.cdr.detectChanges(); // Limpieza sincronizada en interfaz
  }
}