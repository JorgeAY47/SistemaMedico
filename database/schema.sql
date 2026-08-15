-- ============================================
-- SISTEMA MÉDICO BOLIVIANO (SSB)
-- Base de datos completa
-- ============================================

-- TABLA USUARIOS
CREATE TABLE usuario (
    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    rol TEXT NOT NULL,
    nombre TEXT NOT NULL,
    apellido TEXT NOT NULL,
    email TEXT,
    activo INTEGER DEFAULT 1,
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- TABLA PACIENTES
CREATE TABLE paciente (
    id_paciente INTEGER PRIMARY KEY AUTOINCREMENT,
    ci TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    apellido TEXT NOT NULL,
    fecha_nacimiento DATE,
    sexo TEXT,
    telefono TEXT,
    direccion TEXT,
    alergias TEXT,
    condiciones_cronicas TEXT,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    registrado_por INTEGER,
    FOREIGN KEY (registrado_por) REFERENCES usuario(id_usuario)
);

-- TABLA MEDICOS (usuarios con rol médico)
CREATE TABLE medico (
    id_medico INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER NOT NULL UNIQUE,
    especialidad TEXT,
    numero_colegiatura TEXT,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

-- TABLA CITAS / FICHAS
CREATE TABLE cita (
    id_cita INTEGER PRIMARY KEY AUTOINCREMENT,
    id_paciente INTEGER NOT NULL,
    id_medico INTEGER NOT NULL,
    fecha DATE NOT NULL,
    hora TIME NOT NULL,
    tipo TEXT DEFAULT 'Cita',  -- 'Cita' o 'Ficha'
    estado TEXT DEFAULT 'Pendiente',  -- 'Pendiente', 'Atendido', 'Cancelado'
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    registrado_por INTEGER,
    FOREIGN KEY (id_paciente) REFERENCES paciente(id_paciente),
    FOREIGN KEY (id_medico) REFERENCES medico(id_medico),
    FOREIGN KEY (registrado_por) REFERENCES usuario(id_usuario)
);

-- TABLA ATENCIONES (registro médico)
CREATE TABLE atencion (
    id_atencion INTEGER PRIMARY KEY AUTOINCREMENT,
    id_cita INTEGER NOT NULL,
    id_paciente INTEGER NOT NULL,
    id_medico INTEGER NOT NULL,
    diagnostico TEXT,
    tratamiento TEXT,
    fecha_atencion DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_cita) REFERENCES cita(id_cita),
    FOREIGN KEY (id_paciente) REFERENCES paciente(id_paciente),
    FOREIGN KEY (id_medico) REFERENCES medico(id_medico)
);

-- TABLA AUDITORIA
CREATE TABLE auditoria (
    id_auditoria INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario INTEGER,
    accion TEXT,
    detalle TEXT,
    ip TEXT,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

-- ============================================
-- DATOS INICIALES
-- ============================================

-- Usuarios
INSERT INTO usuario (username, password, rol, nombre, apellido, email) VALUES
('admin', 'admin123', 'Administrador', 'Admin', 'Sistema', 'admin@ssb.bo'),
('dr.carlos', 'medico123', 'Medico', 'Carlos', 'Rojas', 'carlos@ssb.bo'),
('enfermera.ana', 'enfermera123', 'Enfermera', 'Ana', 'Perez', 'ana@ssb.bo'),
('paciente.juan', 'paciente123', 'Paciente', 'Juan', 'Perez', 'juan@ssb.bo');

-- Médicos
INSERT INTO medico (id_usuario, especialidad, numero_colegiatura) VALUES
(2, 'Medicina General', 'MED-001');

-- Pacientes de ejemplo
INSERT INTO paciente (ci, nombre, apellido, fecha_nacimiento, sexo, telefono, direccion, alergias, condiciones_cronicas, registrado_por) VALUES
('4852123', 'Ana Maria', 'Mamani', '1992-03-15', 'Femenino', '71234567', 'Trinidad', 'Penicilina', 'Diabetes tipo 2', 3),
('9213345', 'Luis Fernando', 'Quispe', '1966-08-22', 'Masculino', '69887744', 'Trinidad', 'Ninguna', 'Hipertension', 3),
('6732190', 'Carmen Rosa', 'Vargas', '1999-12-10', 'Femenino', '78901234', 'Trinidad', 'Polvo', 'Asma', 3);