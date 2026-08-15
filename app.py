from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from flask_bcrypt import Bcrypt
from datetime import datetime, date
from functools import wraps
import re
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'ssb-secret-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sistema_medico.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ==================== MODELOS ====================

class Especialidad(db.Model):
    __tablename__ = 'especialidad'
    id_especialidad = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False, unique=True)

class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuario'
    id_usuario = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    rol = db.Column(db.String(50), nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100))
    activo = db.Column(db.Integer, default=1)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, pwd):
        self.password = bcrypt.generate_password_hash(pwd).decode('utf-8')
    
    def check_password(self, pwd):
        return bcrypt.check_password_hash(self.password, pwd)
    
    def get_id(self):
        return str(self.id_usuario)
    
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"
    
    @property
    def is_active(self):
        return self.activo == 1
    
    @property
    def is_authenticated(self):
        return True
    
    @property
    def is_anonymous(self):
        return False

class Medico(db.Model):
    __tablename__ = 'medico'
    id_medico = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('usuario.id_usuario'), unique=True, nullable=False)
    id_especialidad = db.Column(db.Integer, db.ForeignKey('especialidad.id_especialidad'), nullable=False)
    numero_colegiatura = db.Column(db.String(50))
    
    # Relaciones
    usuario = db.relationship('Usuario', backref='medico_info', foreign_keys=[id_usuario])
    especialidad = db.relationship('Especialidad', backref='medicos', foreign_keys=[id_especialidad])
    
    def nombre_completo(self):
        return self.usuario.nombre_completo() if self.usuario else ""

class Paciente(db.Model):
    __tablename__ = 'paciente'
    id_paciente = db.Column(db.Integer, primary_key=True)
    ci = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    fecha_nacimiento = db.Column(db.Date)
    sexo = db.Column(db.String(10))
    telefono = db.Column(db.String(20))
    direccion = db.Column(db.String(200))
    alergias = db.Column(db.Text)
    condiciones_cronicas = db.Column(db.Text)
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)
    registrado_por = db.Column(db.Integer, db.ForeignKey('usuario.id_usuario'))
    id_usuario = db.Column(db.Integer, db.ForeignKey('usuario.id_usuario'), nullable=True)
    
    # Relaciones
    registrador = db.relationship('Usuario', foreign_keys=[registrado_por], backref='pacientes_registrados')
    usuario_paciente = db.relationship('Usuario', foreign_keys=[id_usuario], backref='paciente_datos')
    
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"
    
    def edad(self):
        if self.fecha_nacimiento:
            today = date.today()
            return today.year - self.fecha_nacimiento.year - ((today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))
        return 0
    
    def generar_username(self):
        apellido_parte = self.apellido.split()[0] if self.apellido else ''
        apellido_prefix = apellido_parte[:2].lower() if len(apellido_parte) >= 2 else apellido_parte.lower()
        
        nombre_parte = self.nombre.split()[0] if self.nombre else ''
        nombre_prefix = nombre_parte[:2].lower() if len(nombre_parte) >= 2 else nombre_parte.lower()
        
        ci_ultimos = self.ci[-4:] if len(self.ci) >= 4 else self.ci
        
        username = f"{apellido_prefix}{nombre_prefix}{ci_ultimos}"
        return username
    
    def generar_contraseña(self):
        username = self.generar_username()
        base = username[:-4] if len(username) > 4 else username
        return f"{base}41001"

class Cita(db.Model):
    __tablename__ = 'cita'
    id_cita = db.Column(db.Integer, primary_key=True)
    id_paciente = db.Column(db.Integer, db.ForeignKey('paciente.id_paciente'), nullable=False)
    id_medico = db.Column(db.Integer, db.ForeignKey('medico.id_medico'), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    hora = db.Column(db.String(5), nullable=False)
    tipo = db.Column(db.String(20), default='Cita')
    estado = db.Column(db.String(20), default='Pendiente')
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)
    registrado_por = db.Column(db.Integer, db.ForeignKey('usuario.id_usuario'))
    
    # Relaciones
    paciente = db.relationship('Paciente', backref='citas_lista', foreign_keys=[id_paciente])
    medico = db.relationship('Medico', backref='citas_lista', foreign_keys=[id_medico])
    registrador = db.relationship('Usuario', backref='citas_creadas', foreign_keys=[registrado_por])

class Atencion(db.Model):
    __tablename__ = 'atencion'
    id_atencion = db.Column(db.Integer, primary_key=True)
    id_cita = db.Column(db.Integer, db.ForeignKey('cita.id_cita'), nullable=False)
    id_paciente = db.Column(db.Integer, db.ForeignKey('paciente.id_paciente'), nullable=False)
    id_medico = db.Column(db.Integer, db.ForeignKey('medico.id_medico'), nullable=False)
    diagnostico = db.Column(db.Text)
    tratamiento = db.Column(db.Text)
    fecha_atencion = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relaciones
    cita = db.relationship('Cita', backref='atencion_registro', foreign_keys=[id_cita])
    paciente = db.relationship('Paciente', backref='atenciones_lista', foreign_keys=[id_paciente])
    medico = db.relationship('Medico', backref='atenciones_lista', foreign_keys=[id_medico])

class Auditoria(db.Model):
    __tablename__ = 'auditoria'
    id_auditoria = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey('usuario.id_usuario'))
    accion = db.Column(db.String(200))
    detalle = db.Column(db.Text)
    ip = db.Column(db.String(45))
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relación
    usuario = db.relationship('Usuario', backref='auditorias', foreign_keys=[id_usuario])

# ==================== CARGAR USUARIO ====================

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Inicie sesión', 'warning')
                return redirect(url_for('login'))
            if current_user.rol not in roles and 'Administrador' not in roles:
                flash('No tiene permisos', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator

# ==================== RUTAS PRINCIPALES ====================

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        user = Usuario.query.filter_by(username=request.form['username'], activo=1).first()
        if user and user.check_password(request.form['password']):
            login_user(user)
            auditoria = Auditoria(id_usuario=user.id_usuario, accion='LOGIN', detalle='Inicio de sesión', ip=request.remote_addr)
            db.session.add(auditoria)
            db.session.commit()
            flash(f'Bienvenido {user.nombre_completo()}', 'success')
            return redirect(url_for('dashboard'))
        flash('Usuario o contraseña incorrectos', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    auditoria = Auditoria(id_usuario=current_user.id_usuario, accion='LOGOUT', detalle='Cierre de sesión', ip=request.remote_addr)
    db.session.add(auditoria)
    db.session.commit()
    logout_user()
    flash('Sesión cerrada', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    rol = current_user.rol
    if rol == 'Administrador':
        return redirect(url_for('dashboard_admin'))
    elif rol == 'Medico':
        return redirect(url_for('dashboard_medico'))
    elif rol == 'Enfermera':
        return redirect(url_for('dashboard_enfermera'))
    else:
        return redirect(url_for('dashboard_paciente'))

# ==================== DASHBOARD ADMIN ====================

@app.route('/admin/dashboard')
@login_required
@role_required('Administrador')
def dashboard_admin():
    total_pacientes = Paciente.query.count()
    total_citas_pendientes = Cita.query.filter_by(estado='Pendiente').count()
    total_atenciones = Atencion.query.count()
    total_usuarios = Usuario.query.count()
    return render_template('dashboard_admin.html', 
                         total_pacientes=total_pacientes,
                         total_citas_pendientes=total_citas_pendientes,
                         total_atenciones=total_atenciones,
                         total_usuarios=total_usuarios)

@app.route('/admin/usuarios')
@login_required
@role_required('Administrador')
def admin_usuarios():
    usuarios = Usuario.query.all()
    return render_template('usuarios_lista.html', usuarios=usuarios, Paciente=Paciente)

@app.route('/admin/usuario/crear', methods=['POST'])
@login_required
@role_required('Administrador')
def admin_crear_usuario():
    try:
        usuario = Usuario(
            username=request.form['username'],
            rol=request.form['rol'],
            nombre=request.form['nombre'],
            apellido=request.form['apellido'],
            email=request.form.get('email')
        )
        usuario.set_password(request.form['password'])
        db.session.add(usuario)
        db.session.flush()
        
        if request.form['rol'] == 'Medico':
            # Buscar especialidad por nombre o crear una por defecto
            especialidad = Especialidad.query.filter_by(nombre=request.form.get('especialidad', 'Medicina General')).first()
            if not especialidad:
                especialidad = Especialidad(nombre='Medicina General')
                db.session.add(especialidad)
                db.session.flush()
            
            medico = Medico(
                id_usuario=usuario.id_usuario, 
                id_especialidad=especialidad.id_especialidad,
                numero_colegiatura=request.form.get('numero_colegiatura', '')
            )
            db.session.add(medico)
        
        db.session.commit()
        flash('Usuario creado', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('admin_usuarios'))

# ==================== DASHBOARD MEDICO ====================

@app.route('/medico/dashboard')
@login_required
@role_required('Medico', 'Administrador')
def dashboard_medico():
    medico = Medico.query.filter_by(id_usuario=current_user.id_usuario).first()
    if not medico and current_user.rol == 'Administrador':
        medico = Medico.query.first()
    
    hoy = date.today()
    citas_hoy = Cita.query.filter_by(id_medico=medico.id_medico if medico else 0, fecha=hoy, estado='Pendiente').count()
    citas_pendientes = Cita.query.filter_by(id_medico=medico.id_medico if medico else 0, estado='Pendiente').count()
    atenciones_hoy = Atencion.query.filter(db.func.date(Atencion.fecha_atencion) == hoy).count()
    
    return render_template('dashboard_medico.html',
                         citas_hoy=citas_hoy,
                         citas_pendientes=citas_pendientes,
                         atenciones_hoy=atenciones_hoy)

@app.route('/medico/pacientes')
@login_required
@role_required('Medico', 'Administrador')
def medico_pacientes():
    busqueda = request.args.get('buscar', '')
    if busqueda:
        pacientes = Paciente.query.filter(
            db.or_(
                Paciente.ci.contains(busqueda),
                Paciente.nombre.contains(busqueda),
                Paciente.apellido.contains(busqueda)
            )
        ).all()
    else:
        pacientes = Paciente.query.all()
    return render_template('pacientes_lista.html', pacientes=pacientes, busqueda=busqueda, rol='medico')

@app.route('/medico/atender/<int:paciente_id>')
@login_required
@role_required('Medico', 'Administrador')
def medico_atender(paciente_id):
    paciente = Paciente.query.get_or_404(paciente_id)
    medico = Medico.query.filter_by(id_usuario=current_user.id_usuario).first()
    if not medico and current_user.rol == 'Administrador':
        medico = Medico.query.first()
    
    citas_pendientes = Cita.query.filter_by(id_paciente=paciente_id, id_medico=medico.id_medico if medico else 0, estado='Pendiente').order_by(Cita.fecha, Cita.hora).all()
    
    return render_template('atencion_registrar.html', paciente=paciente, citas=citas_pendientes)

@app.route('/medico/guardar_atencion', methods=['POST'])
@login_required
@role_required('Medico', 'Administrador')
def medico_guardar_atencion():
    try:
        id_cita = request.form['id_cita']
        cita = Cita.query.get_or_404(id_cita)
        
        medico = Medico.query.filter_by(id_usuario=current_user.id_usuario).first()
        if not medico and current_user.rol == 'Administrador':
            medico = Medico.query.first()
        
        atencion = Atencion(
            id_cita=id_cita,
            id_paciente=cita.id_paciente,
            id_medico=medico.id_medico if medico else cita.id_medico,
            diagnostico=request.form.get('diagnostico'),
            tratamiento=request.form.get('tratamiento')
        )
        db.session.add(atencion)
        
        cita.estado = 'Atendido'
        db.session.commit()
        
        auditoria = Auditoria(id_usuario=current_user.id_usuario, accion='ATENCION_MEDICA', detalle=f'Atención a paciente ID {cita.id_paciente}')
        db.session.add(auditoria)
        db.session.commit()
        
        flash('Atención registrada', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('medico_pacientes'))

# ==================== DASHBOARD ENFERMERA ====================

@app.route('/enfermera/dashboard')
@login_required
@role_required('Enfermera', 'Administrador')
def dashboard_enfermera():
    total_pacientes = Paciente.query.count()
    citas_hoy = Cita.query.filter_by(fecha=date.today()).count()
    return render_template('dashboard_enfermera.html', total_pacientes=total_pacientes, citas_hoy=citas_hoy)

@app.route('/enfermera/pacientes')
@login_required
@role_required('Enfermera', 'Administrador')
def enfermera_pacientes():
    busqueda = request.args.get('buscar', '')
    if busqueda:
        pacientes = Paciente.query.filter(
            db.or_(
                Paciente.ci.contains(busqueda),
                Paciente.nombre.contains(busqueda),
                Paciente.apellido.contains(busqueda)
            )
        ).all()
    else:
        pacientes = Paciente.query.all()
    return render_template('pacientes_lista.html', pacientes=pacientes, busqueda=busqueda, rol='enfermera')

@app.route('/enfermera/paciente/nuevo', methods=['GET', 'POST'])
@login_required
@role_required('Enfermera', 'Administrador')
def enfermera_nuevo_paciente():
    if request.method == 'POST':
        try:
            # Crear el paciente
            paciente = Paciente(
                ci=request.form['ci'],
                nombre=request.form['nombre'],
                apellido=request.form['apellido'],
                fecha_nacimiento=datetime.strptime(request.form['fecha_nacimiento'], '%Y-%m-%d').date() if request.form['fecha_nacimiento'] else None,
                sexo=request.form.get('sexo'),
                telefono=request.form.get('telefono'),
                direccion=request.form.get('direccion'),
                alergias=request.form.get('alergias'),
                condiciones_cronicas=request.form.get('condiciones_cronicas'),
                registrado_por=current_user.id_usuario
            )
            db.session.add(paciente)
            db.session.flush()
            
            # Generar username y contraseña automáticamente
            username = paciente.generar_username()
            password_plain = paciente.generar_contraseña()
            
            # Verificar que el username no exista
            existing_user = Usuario.query.filter_by(username=username).first()
            if existing_user:
                username = f"{username}{paciente.id_paciente}"
                password_plain = f"{username[:-4] if len(username) > 4 else username}41001"
            
            # Crear usuario para el paciente
            usuario_paciente = Usuario(
                username=username,
                rol='Paciente',
                nombre=paciente.nombre,
                apellido=paciente.apellido,
                email=request.form.get('correo'),
                activo=1
            )
            usuario_paciente.set_password(password_plain)
            db.session.add(usuario_paciente)
            db.session.flush()
            
            # Vincular el paciente con su usuario
            paciente.id_usuario = usuario_paciente.id_usuario
            db.session.commit()
            
            # Mostrar las credenciales al usuario
            flash(f'Paciente registrado exitosamente', 'success')
            flash(f'Usuario: {username}', 'info')
            flash(f'Contraseña: {password_plain}', 'info')
            flash('ENTREGUE ESTAS CREDENCIALES AL PACIENTE', 'warning')
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
        
        return redirect(url_for('enfermera_pacientes'))
    
    return render_template('paciente_form.html')

@app.route('/enfermera/paciente/editar/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('Enfermera', 'Administrador')
def enfermera_editar_paciente(id):
    paciente = Paciente.query.get_or_404(id)
    if request.method == 'POST':
        try:
            paciente.ci = request.form['ci']
            paciente.nombre = request.form['nombre']
            paciente.apellido = request.form['apellido']
            paciente.fecha_nacimiento = datetime.strptime(request.form['fecha_nacimiento'], '%Y-%m-%d').date() if request.form['fecha_nacimiento'] else None
            paciente.sexo = request.form.get('sexo')
            paciente.telefono = request.form.get('telefono')
            paciente.direccion = request.form.get('direccion')
            paciente.alergias = request.form.get('alergias')
            paciente.condiciones_cronicas = request.form.get('condiciones_cronicas')
            
            if paciente.id_usuario:
                usuario = Usuario.query.get(paciente.id_usuario)
                if usuario:
                    usuario.nombre = paciente.nombre
                    usuario.apellido = paciente.apellido
            
            db.session.commit()
            flash('Paciente actualizado', 'success')
            return redirect(url_for('enfermera_pacientes'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
    
    return render_template('paciente_form.html', paciente=paciente)

@app.route('/enfermera/citas')
@login_required
@role_required('Enfermera', 'Administrador')
def enfermera_citas():
    pacientes = Paciente.query.all()
    medicos = Medico.query.all()
    citas = Cita.query.order_by(Cita.fecha, Cita.hora).all()
    return render_template('citas.html', citas=citas, pacientes=pacientes, medicos=medicos)

@app.route('/enfermera/cita/crear', methods=['POST'])
@login_required
@role_required('Enfermera', 'Administrador')
def enfermera_crear_cita():
    try:
        tipo = request.form['tipo']
        fecha_str = request.form['fecha']
        hora_str = request.form['hora']
        
        if tipo == 'Ficha':
            fecha_str = date.today().strftime('%Y-%m-%d')
            hora_str = datetime.now().strftime('%H:%M')
        
        cita = Cita(
            id_paciente=request.form['id_paciente'],
            id_medico=request.form['id_medico'],
            fecha=datetime.strptime(fecha_str, '%Y-%m-%d').date(),
            hora=hora_str,
            tipo=tipo,
            estado='Pendiente',
            registrado_por=current_user.id_usuario
        )
        db.session.add(cita)
        db.session.commit()
        flash(f'{tipo} registrada', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('enfermera_citas'))

@app.route('/enfermera/credenciales/<int:paciente_id>')
@login_required
@role_required('Enfermera', 'Administrador')
def ver_credenciales(paciente_id):
    paciente = Paciente.query.get_or_404(paciente_id)
    if paciente.id_usuario:
        usuario = Usuario.query.get(paciente.id_usuario)
        password = paciente.generar_contraseña()
        flash(f'Credenciales de {paciente.nombre_completo()}:', 'info')
        flash(f'Usuario: {usuario.username}', 'info')
        flash(f'Contraseña: {password}', 'info')
    else:
        flash('Este paciente no tiene credenciales', 'danger')
    
    return redirect(url_for('enfermera_pacientes'))

# ==================== DASHBOARD PACIENTE ====================

@app.route('/paciente/dashboard')
@login_required
@role_required('Paciente', 'Administrador')
def dashboard_paciente():
    paciente = Paciente.query.filter_by(id_usuario=current_user.id_usuario).first()
    if not paciente and current_user.rol == 'Administrador':
        paciente = Paciente.query.first()
    
    if paciente:
        atenciones = Atencion.query.filter_by(id_paciente=paciente.id_paciente).order_by(Atencion.fecha_atencion.desc()).all()
    else:
        atenciones = []
    
    return render_template('dashboard_paciente.html', paciente=paciente, atenciones=atenciones)

@app.route('/paciente/historial')
@login_required
@role_required('Paciente', 'Administrador')
def paciente_historial():
    paciente = Paciente.query.filter_by(id_usuario=current_user.id_usuario).first()
    if not paciente and current_user.rol == 'Administrador':
        paciente = Paciente.query.first()
    
    atenciones = Atencion.query.filter_by(id_paciente=paciente.id_paciente if paciente else 0).order_by(Atencion.fecha_atencion.desc()).all() if paciente else []
    return render_template('paciente_historial.html', paciente=paciente, atenciones=atenciones)

# ==================== PERFIL PACIENTE (para enfermera/medico ver historial) ====================

@app.route('/paciente/historial/<int:paciente_id>')
@login_required
def ver_historial_paciente(paciente_id):
    paciente = Paciente.query.get_or_404(paciente_id)
    atenciones = Atencion.query.filter_by(id_paciente=paciente_id).order_by(Atencion.fecha_atencion.desc()).all()
    return render_template('paciente_historial.html', paciente=paciente, atenciones=atenciones)

# ==================== REPORTES ====================

@app.route('/reportes')
@login_required
def reportes():
    citas_por_mes = [5, 8, 12, 10, 15, 18]
    diagnosticos_top = [
        {'nombre': 'Infección respiratoria', 'cantidad': 3},
        {'nombre': 'Hipertensión', 'cantidad': 2},
        {'nombre': 'Asma', 'cantidad': 1}
    ]
    return render_template('reportes.html', citas_por_mes=citas_por_mes, diagnosticos_top=diagnosticos_top)

# ==================== INICIALIZAR ====================

def init_db():
    with app.app_context():
        db.create_all()
        
        # Crear especialidades por defecto
        especialidades = ['Medicina General', 'Pediatría', 'Ginecología', 'Cardiología', 'Dermatología']
        for esp in especialidades:
            if not Especialidad.query.filter_by(nombre=esp).first():
                db.session.add(Especialidad(nombre=esp))
        db.session.commit()
        
        # Crear usuarios si no existen
        if Usuario.query.count() == 0:
            # Admin
            admin = Usuario(username='admin', rol='Administrador', nombre='Admin', apellido='Sistema', email='admin@ssb.bo')
            admin.set_password('admin123')
            db.session.add(admin)
            
            # Médico
            medico_user = Usuario(username='dr.carlos', rol='Medico', nombre='Carlos', apellido='Rojas', email='carlos@ssb.bo')
            medico_user.set_password('medico123')
            db.session.add(medico_user)
            db.session.flush()
            
            especialidad = Especialidad.query.filter_by(nombre='Medicina General').first()
            db.session.add(Medico(id_usuario=medico_user.id_usuario, id_especialidad=especialidad.id_especialidad, numero_colegiatura='MED-001'))
            
            # Enfermera
            enfermera = Usuario(username='enfermera.ana', rol='Enfermera', nombre='Ana', apellido='Perez', email='ana@ssb.bo')
            enfermera.set_password('enfermera123')
            db.session.add(enfermera)
            
            db.session.commit()
        
        print("=" * 50)
        print("SSB - Sistema Médico Boliviano")
        print("Base de datos inicializada")
        print("")
        print("USUARIOS DE ACCESO:")
        print("  Administrador: admin / admin123")
        print("  Médico: dr.carlos / medico123")
        print("  Enfermera: enfermera.ana / enfermera123")
        print("=" * 50)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)