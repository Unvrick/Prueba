import sys
import sqlite3
from PySide6.QtWidgets import (
    QMainWindow, QApplication, QWidget, 
    QPushButton, QVBoxLayout, QTabWidget, 
    QSpacerItem, QSizePolicy, QMessageBox,
    QLabel, QLineEdit, QTableWidget, QTableWidgetItem, 
    QDialog, QGridLayout,QComboBox,
    QRadioButton, QCheckBox, QDialogButtonBox, QButtonGroup,
    QTreeWidgetItem, QListWidget, QTreeWidget, QListWidgetItem,
    QInputDialog, QDateEdit, QAbstractItemView 
)
from PySide6.QtCore import QDateTime, Qt, QSize, QDate
from PySide6.QtUiTools import QUiLoader
from PySide6.QtGui import QPixmap, QDoubleValidator, QIntValidator
from datetime import datetime

# Materia Prima 

class FormularioMP(QDialog):
    def __init__(self, parent, is_new=True, item_data=None):
        super().__init__(parent)
        self.setObjectName("FormDialog")
        self.setWindowTitle("Agregar Nueva Materia Prima" if is_new else "Modificar Materia Prima")
        self.parent_app = parent
        self.is_new = is_new
        self.item_data = item_data 
        
        
        self.setup_ui()
        
        if not self.is_new and self.item_data:
            self.load_data()


    def setup_ui(self):
        """ Configura el formulario de entrada usando QGridLayout. """
        layout = QGridLayout(self)
        
        campos = [
            ("Nombre:", "txt_nombre"), ("Presentación:", "txt_presentacion"),
            ("Unidad:", "combo_unidad"), 
            ("Cantidad (Stock):", "txt_cantidad"), # <-- NUMÉRICO
            ("Caducidad:", "date_caducidad"),
            ("Precio Unitario:", "txt_precio"), # <-- NUMÉRICO
            ("Stock Mínimo:", "txt_min_stock"), # <-- NUMÉRICO
        ]
        
        self.fields = {}
        unidades_list = ["Kg", "gr", "lts", "ml", "galones", "libras"]
        
        for i, (label_text, object_name) in enumerate(campos):
            label = QLabel(label_text)
            
            if object_name == "combo_unidad":
                field = QComboBox()
                field.addItems(unidades_list)
            elif object_name == "date_caducidad":
                field = QDateEdit()
                field.setCalendarPopup(True) 
                field.setDisplayFormat("yyyy-MM-dd") 
                field.setDate(QDate.currentDate().addDays(7)) 
            else: 
                field = QLineEdit()
                
                # --- INICIO DE VALIDACIÓN (MATERIA PRIMA) ---
                if object_name in ["txt_cantidad", "txt_precio", "txt_min_stock"]:
                    # Permite números decimales (ej. 10.5 Kg o $150.75)
                    validator = QDoubleValidator()
                    validator.setNotation(QDoubleValidator.Notation.StandardNotation) # Evita notación científica
                    validator.setDecimals(2) # Máximo 2 decimales
                    field.setValidator(validator)
                # --- FIN DE VALIDACIÓN ---
            
            field.setObjectName(object_name)
            layout.addWidget(label, i, 0)
            layout.addWidget(field, i, 1)
            self.fields[object_name] = field
            
        # ... (Botones Guardar/Cancelar) ...
        btn_guardar = QPushButton("Guardar" if self.is_new else "Actualizar")
        btn_cancelar = QPushButton("Cancelar")
        btn_guardar.clicked.connect(self.guardar_datos)
        btn_cancelar.clicked.connect(self.reject)
        layout.addWidget(btn_guardar, len(campos), 0)
        layout.addWidget(btn_cancelar, len(campos), 1)

    def load_data(self):
        """ Carga los datos existentes en los campos para modificación. """
        # Datos: (id, nombre, presentacion, unidad, cantidad, caducidad, precio_unidad, min_stock)
        
        self.fields['txt_nombre'].setText(self.item_data[1])
        self.fields['txt_presentacion'].setText(self.item_data[2])
        self.fields['combo_unidad'].setCurrentText(self.item_data[3]) 
        self.fields['txt_cantidad'].setText(str(self.item_data[4]))
        # Cargar la fecha de caducidad
        fecha_db = self.item_data[5]
        if fecha_db:
            # Convertir el string 'YYYY-MM-DD' de la DB a un objeto QDate
            qdate = QDate.fromString(fecha_db, "yyyy-MM-dd")
            if qdate.isValid():
                self.fields['date_caducidad'].setDate(qdate)
        self.fields['txt_precio'].setText(str(self.item_data[6]))
        self.fields['txt_min_stock'].setText(str(self.item_data[7]))


    def guardar_datos(self):
        """ Valida la entrada (con 1 semana de margen de caducidad) y guarda. """
        
        # ... (Toda tu lógica de validación de campos, fecha, números, etc. se mantiene igual) ...
        nombre = self.fields['txt_nombre'].text().strip()
        presentacion = self.fields['txt_presentacion'].text().strip()
        unidad = self.fields['combo_unidad'].currentText()
        cantidad_str = self.fields['txt_cantidad'].text().strip()
        fecha_seleccionada = self.fields['date_caducidad'].date() 
        caducidad = fecha_seleccionada.toString("yyyy-MM-dd")
        precio_str = self.fields['txt_precio'].text().strip()
        min_stock_str = self.fields['txt_min_stock'].text().strip()
        
        if not nombre or not unidad:
            QMessageBox.warning(self, "Error de Validación", "El **Nombre** y la **Unidad** son campos obligatorios.")
            return
            
        fecha_limite = QDate.currentDate().addDays(7) 
        if fecha_seleccionada < fecha_limite:
            QMessageBox.warning(self, "Error de Validación", 
                                f"La **Fecha de Caducidad** debe ser de al menos una semana (después del {fecha_limite.toString('yyyy-MM-dd')}).")
            return

        try:
            cantidad = float(cantidad_str)
            precio = float(precio_str)
            min_stock = float(min_stock_str)
            if cantidad < 0 or precio < 0 or min_stock < 0:
                 QMessageBox.warning(self, "Error de Validación", "Cantidad, Precio y Stock Mínimo no pueden ser negativos.")
                 return
        except ValueError:
            QMessageBox.warning(self, "Error de Validación", "Cantidad, Precio y Stock Mínimo deben ser números válidos.")
            return

        # --- 5. GUARDADO EN DB ---
        datos = (nombre, presentacion, unidad, cantidad, caducidad, precio, min_stock)
        
        try:
            item_id_a_verificar = None
            
            if self.is_new:
                sql = """INSERT INTO materia_prima 
                         (nombre, presentacion, unidad, cantidad, caducidad, precio_unidad, min_stock) 
                         VALUES (?, ?, ?, ?, ?, ?, ?)"""
                self.parent_app.cursor.execute(sql, datos)
                item_id_a_verificar = self.parent_app.cursor.lastrowid # Obtener el ID del nuevo ítem
            else:
                item_id_a_verificar = self.item_data[0] # Usar el ID existente
                sql = """UPDATE materia_prima SET 
                         nombre=?, presentacion=?, unidad=?, cantidad=?, caducidad=?, precio_unidad=?, min_stock=?
                         WHERE id=?"""
                self.parent_app.cursor.execute(sql, datos + (item_id_a_verificar,))
                
            self.parent_app.conn.commit()
            self.parent_app.cargar_materia_prima() 
            self.accept()
            
            # --- LLAMADA A LA ALERTA DESPUÉS DE GUARDAR ---
            if item_id_a_verificar:
                self.parent_app.verificar_alerta_stock(item_id_a_verificar)
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al guardar datos: {e}")

class FormularioEmpleado(QDialog):
    def __init__(self, parent, is_new=True, empleado_data=None):
        super().__init__(parent)
        self.setObjectName("FormDialog")
        self.setWindowTitle("Nuevo Empleado" if is_new else "Modificar Empleado")
        self.parent_app = parent
        self.is_new = is_new
        self.empleado_data = empleado_data 
        
        self.setup_ui()
        if not self.is_new and self.empleado_data:
            self.load_data()

    def setup_ui(self):
        layout = QGridLayout(self)
        
        # --- CORRECCIÓN DE CAMPOS DE NOMBRE ---
        campos = [
            ("ID (Solo Lectura):", "txt_id_empleado"), 
            ("Nombre(s):", "txt_nombres"), # <-- CAMBIADO
            ("Apellido Paterno:", "txt_apellido_paterno"), # <-- NUEVO
            ("Apellido Materno:", "txt_apellido_materno"), # <-- NUEVO
            ("Dirección:", "txt_direccion"),
            ("Teléfono (10 dig.):", "txt_telefono"), 
            ("Puesto:", "combo_puesto"), 
            ("Sueldo Semanal:", "txt_sueldo"), 
            ("Horas Requeridas:", "txt_horas_req"), 
            ("Usuario:", "txt_usuario"),
            ("Contraseña:", "txt_password"),
        ]
        
        self.fields = {}
        puestos = ['Barista', 'Cocina', 'Gerente', 'Cajero']
        
        for i, (label_text, object_name) in enumerate(campos):
            label = QLabel(label_text)
            
            if object_name == "combo_puesto":
                field = QComboBox()
                field.addItems(puestos)
            else:
                field = QLineEdit()

                # --- Validadores (sin cambios) ---
                if object_name in ["txt_sueldo", "txt_horas_req"]:
                    validator = QDoubleValidator()
                    validator.setNotation(QDoubleValidator.Notation.StandardNotation)
                    validator.setDecimals(2)
                    field.setValidator(validator)
                elif object_name in ["txt_id_empleado", "txt_telefono"]:
                    validator = QIntValidator()
                    validator.setBottom(0) 
                    field.setValidator(validator)
                    if object_name == "txt_telefono":
                        field.setMaxLength(10) 
                
            field.setObjectName(object_name)
            layout.addWidget(label, i, 0)
            layout.addWidget(field, i, 1)
            self.fields[object_name] = field
        
        self.fields['txt_id_empleado'].setReadOnly(not self.is_new) 
        
        # ... (Botones Guardar/Cancelar se mantienen igual) ...
        btn_guardar = QPushButton("Guardar" if self.is_new else "Actualizar")
        btn_cancelar = QPushButton("Cancelar")
        btn_guardar.clicked.connect(self.guardar_datos)
        btn_cancelar.clicked.connect(self.reject)
        layout.addWidget(btn_guardar, len(campos), 0)
        layout.addWidget(btn_cancelar, len(campos), 1)

    def load_data(self):
        # Campos en BD: (id_empleado, username, password, nombres, direccion, telefono, 
        #                puesto, sueldo_semanal, horas_requeridas, 
        #                apellido_paterno, apellido_materno)
        data = self.empleado_data
        
        self.fields['txt_id_empleado'].setText(str(data[0]))
        self.fields['txt_usuario'].setText(data[1])
        self.fields['txt_password'].setText(data[2])
        self.fields['txt_nombres'].setText(data[3] if data[3] else "")
        self.fields['txt_apellido_paterno'].setText(data[9] if data[9] else "") 
        self.fields['txt_apellido_materno'].setText(data[10] if data[10] else "") 
        self.fields['txt_direccion'].setText(data[4] if data[4] else "")
        self.fields['txt_telefono'].setText(data[5] if data[5] else "")
        self.fields['combo_puesto'].setCurrentText(data[6])
        self.fields['txt_sueldo'].setText(str(data[7]))
        self.fields['txt_horas_req'].setText(str(data[8]))
        
    # En main_app.py (reemplaza esta función dentro de FormularioEmpleado)

    def guardar_datos(self):
        # --- 1. LECTURA Y VALIDACIÓN DE DATOS ---
        id_empleado_str = self.fields['txt_id_empleado'].text().strip()
        nombres = self.fields['txt_nombres'].text().strip()
        apellido_paterno = self.fields['txt_apellido_paterno'].text().strip()
        apellido_materno = self.fields['txt_apellido_materno'].text().strip()
        telefono = self.fields['txt_telefono'].text().strip()
        puesto = self.fields['combo_puesto'].currentText()
        sueldo_str = self.fields['txt_sueldo'].text().strip()
        horas_str = self.fields['txt_horas_req'].text().strip()
        usuario = self.fields['txt_usuario'].text().strip()
        password = self.fields['txt_password'].text() 
        direccion = self.fields['txt_direccion'].text().strip()
        
        # 2. VALIDACIONES DE REQUERIMIENTO
        if not id_empleado_str or not nombres or not apellido_paterno or not usuario or not password or not sueldo_str or not horas_str:
            QMessageBox.warning(self, "Error", 
                                "ID, Nombre(s), Apellido Paterno, Usuario, Contraseña, Sueldo y Horas Requeridas son obligatorios.")
            return
            
        if not id_empleado_str.isdigit():
            QMessageBox.warning(self, "Error", "El ID de empleado debe ser un número entero.")
            return
        id_empleado = int(id_empleado_str)

        if telefono and (not telefono.isdigit() or len(telefono) != 10):
            QMessageBox.warning(self, "Error", "El Teléfono debe ser numérico y de 10 dígitos.")
            return

        try:
            sueldo = float(sueldo_str)
            horas_req = float(horas_str)
            if sueldo < 0 or horas_req <= 0:
                QMessageBox.warning(self, "Error", "El Sueldo y Horas Requeridas deben ser positivos.")
                return
        except ValueError:
            QMessageBox.warning(self, "Error", "El Sueldo y Horas Requeridas deben ser valores numéricos válidos.")
            return
            
        # 3. VERIFICACIÓN DE ID ÚNICO (Solo al crear uno nuevo)
        if self.is_new:
            # --- INICIO DE BLOQUE CORREGIDO (ANTES VACÍO) ---
            self.parent_app.cursor.execute("SELECT 1 FROM empleados WHERE id_empleado = ?", (id_empleado,))
            if self.parent_app.cursor.fetchone():
                QMessageBox.warning(self, "Error", f"El ID de empleado {id_empleado} ya existe.")
                return
            # --- FIN DE BLOQUE CORREGIDO ---

        # 4. VERIFICACIÓN DE USUARIO ÚNICO
        try:
            # --- INICIO DE BLOQUE CORREGIDO (ANTES TENÍA 'pass') ---
            sql_check_user = "SELECT id_empleado FROM empleados WHERE username = ?"
            self.parent_app.cursor.execute(sql_check_user, (usuario,))
            resultado = self.parent_app.cursor.fetchone()

            if resultado: 
                id_existente = resultado[0]
                if self.is_new:
                    QMessageBox.warning(self, "Error de Validación", 
                                        f"El nombre de usuario '{usuario}' ya está registrado. Por favor, elija otro.")
                    return
                elif not self.is_new and id_existente != id_empleado:
                    QMessageBox.warning(self, "Error de Validación", 
                                        f"El nombre de usuario '{usuario}' ya pertenece a otro empleado.")
                    return
            # --- FIN DE BLOQUE CORREGIDO ---
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Error al verificar el usuario: {e}")
            return

        # 5. GUARDADO EN DB (CORREGIDO)
        datos = (usuario, password, nombres, direccion, telefono, puesto, sueldo, horas_req, apellido_paterno, apellido_materno)
        
        try:
            if self.is_new:
                sql = """INSERT INTO empleados 
                         (id_empleado, username, password, nombres, direccion, telefono, 
                          puesto, sueldo_semanal, horas_requeridas, apellido_paterno, apellido_materno) 
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
                self.parent_app.cursor.execute(sql, (id_empleado,) + datos)
            else:
                # Actualizar
                sql = """UPDATE empleados SET 
                         username=?, password=?, nombres=?, direccion=?, telefono=?, puesto=?, 
                         sueldo_semanal=?, horas_requeridas=?, apellido_paterno=?, apellido_materno=?
                         WHERE id_empleado=?"""
                self.parent_app.cursor.execute(sql, datos + (id_empleado,))
                
            self.parent_app.conn.commit()
            self.parent_app.cargar_empleados()
            self.accept()
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al guardar empleado: {e}")

class FormularioProducto(QDialog):
    def __init__(self, parent, is_new=True, producto_data=None):
        super().__init__(parent)
        self.setObjectName("FormDialog")
        self.setWindowTitle("Nuevo Producto" if is_new else "Modificar Producto")
        self.parent_app = parent
        self.is_new = is_new
        self.producto_data = producto_data 
        
        self.setup_ui()
        if not self.is_new and self.producto_data:
            self.load_data()


    def setup_ui(self):
        layout = QGridLayout(self)
        
        campos = [
            ("ID (Solo Lectura):", "txt_id_producto"),
            ("Nombre:", "txt_nombre"),
            ("Descripción:", "txt_descripcion"),
            ("Precio:", "txt_precio"), # <-- DECIMAL
            ("Costo Producción:", "txt_costo_prod"), # <-- DECIMAL
            ("Categoría:", "combo_categoria"), 
            ("Activo en Menú:", "combo_activo"), 
        ]
        
        self.fields = {}
        
        # ... (Llenado de categorías) ...
        self.parent_app.cursor.execute("SELECT id, nombre FROM categorias")
        categorias = self.parent_app.cursor.fetchall() 
        self.categoria_map = {nombre: id_cat for id_cat, nombre in categorias}
        
        for i, (label_text, object_name) in enumerate(campos):
            label = QLabel(label_text)
            
            if object_name == "combo_categoria":
                field = QComboBox()
                field.addItems(self.categoria_map.keys())
            elif object_name == "combo_activo":
                field = QComboBox()
                field.addItems(["Sí", "No"])
            else:
                field = QLineEdit()

                # --- INICIO DE VALIDACIÓN (PRODUCTOS) ---
                if object_name in ["txt_precio", "txt_costo_prod"]:
                    validator = QDoubleValidator()
                    validator.setNotation(QDoubleValidator.Notation.StandardNotation)
                    validator.setDecimals(2)
                    field.setValidator(validator)
                # --- FIN DE VALIDACIÓN ---

            field.setObjectName(object_name)
            layout.addWidget(label, i, 0)
            layout.addWidget(field, i, 1)
            self.fields[object_name] = field
        
        self.fields['txt_id_producto'].setReadOnly(True) 
        
        # ... (Botones Guardar/Cancelar) ...
        btn_guardar = QPushButton("Guardar" if self.is_new else "Actualizar")
        btn_cancelar = QPushButton("Cancelar")
        btn_guardar.clicked.connect(self.guardar_datos)
        btn_cancelar.clicked.connect(self.reject)
        layout.addWidget(btn_guardar, len(campos), 0)
        layout.addWidget(btn_cancelar, len(campos), 1)

    def load_data(self):
        # Campos en BD: (id, nombre, descripcion, precio, categoria_id, costo_produccion, activo)
        data = self.producto_data
        
        self.fields['txt_id_producto'].setText(str(data[0]))
        self.fields['txt_nombre'].setText(data[1])
        self.fields['txt_descripcion'].setText(data[2] if data[2] else "")
        self.fields['txt_precio'].setText(str(data[3]))
        self.fields['txt_costo_prod'].setText(str(data[5]))
        
        # Obtener nombre de la categoría para el ComboBox
        self.parent_app.cursor.execute("SELECT nombre FROM categorias WHERE id = ?", (data[4],))
        nombre_categoria = self.parent_app.cursor.fetchone()
        if nombre_categoria:
            self.fields['combo_categoria'].setCurrentText(nombre_categoria[0])

        self.fields['combo_activo'].setCurrentText("Sí" if data[6] == 1 else "No")
        
    def guardar_datos(self):
        # Lectura y validación
        nombre = self.fields['txt_nombre'].text().strip()
        descripcion = self.fields['txt_descripcion'].text().strip()
        precio_str = self.fields['txt_precio'].text().strip()
        costo_prod_str = self.fields['txt_costo_prod'].text().strip()
        categoria_nombre = self.fields['combo_categoria'].currentText()
        activo = 1 if self.fields['combo_activo'].currentText() == "Sí" else 0
        
        # 1. VALIDACIONES DE REQUERIMIENTO
        if not nombre or not precio_str or not costo_prod_str:
            QMessageBox.warning(self, "Error", "Nombre, Precio y Costo de Producción son obligatorios.")
            return

        # 2. VALIDACIÓN NUMÉRICA Y DE RANGO
        try:
            precio = float(precio_str)
            costo_prod = float(costo_prod_str)
            if precio <= 0 or costo_prod < 0:
                QMessageBox.warning(self, "Error", "El Precio debe ser positivo y el Costo de Producción no puede ser negativo.")
                return
        except ValueError:
            QMessageBox.warning(self, "Error", "Precio y Costo de Producción deben ser valores numéricos válidos.")
            return
            
        # 3. Mapeo de Categoría
        categoria_id = self.categoria_map.get(categoria_nombre)
        if categoria_id is None:
             QMessageBox.critical(self, "Error", "Categoría no válida. Verifique la tabla `categorias`.")
             return
        
        # 4. GUARDADO EN DB
        datos = (nombre, descripcion, precio, categoria_id, costo_prod, activo)
        
        try:
            if self.is_new:
                sql = """INSERT INTO productos 
                         (nombre, descripcion, precio, categoria_id, costo_produccion, activo) 
                         VALUES (?, ?, ?, ?, ?, ?)"""
                self.parent_app.cursor.execute(sql, datos)
            else:
                item_id = self.producto_data[0]
                sql = """UPDATE productos SET 
                         nombre=?, descripcion=?, precio=?, categoria_id=?, costo_produccion=?, activo=?
                         WHERE id=?"""
                self.parent_app.cursor.execute(sql, datos + (item_id,))
                
            self.parent_app.conn.commit()
            self.parent_app.cargar_productos()
            self.accept()
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al guardar producto: {e}")

class FormularioOpcionesProducto(QDialog):
    """
    Diálogo modal para seleccionar Tamaño, Leche y Extras.
    (Versión Corregida: Acepta opciones existentes para modificar)
    """
    def __init__(self, parent, producto_id, existing_options=None): # <-- Acepta opciones existentes
        super().__init__(parent)
        self.parent_app = parent
        self.producto_id = producto_id
        self.opciones_seleccionadas = []

        self.setWindowTitle("Personalizar Bebida")
        layout = QVBoxLayout(self)
        
        # Consultar opciones disponibles
        self.opciones_db = {'TAMAÑO': [], 'LECHE': [], 'EXTRA': []}
        try:
            self.parent_app.cursor.execute("SELECT id, nombre, tipo, costo_extra FROM opciones WHERE activo = 1")
            for op_id, nombre, tipo, costo in self.parent_app.cursor.fetchall():
                if tipo in self.opciones_db:
                    op_dict = {'id': op_id, 'nombre': nombre, 'costo': costo, 'tipo': tipo}
                    self.opciones_db[tipo].append(op_dict)
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"No se pudieron cargar opciones: {e}")
            return

        # 1. TAMAÑOS (Radio Buttons)
        layout.addWidget(QLabel("Tamaño:"))
        self.group_tamanos = QButtonGroup(self)
        for op in self.opciones_db['TAMAÑO']:
            rb = QRadioButton(f"{op['nombre']} (+${op['costo']:.2f})")
            rb.setProperty("opcion_data", op)
            self.group_tamanos.addButton(rb)
            layout.addWidget(rb)
        if self.group_tamanos.buttons():
            self.group_tamanos.buttons()[0].setChecked(True)

        # 2. LECHE (Radio Buttons)
        layout.addWidget(QLabel("Tipo de Leche:"))
        self.group_leche = QButtonGroup(self)
        for op in self.opciones_db['LECHE']:
            rb = QRadioButton(f"{op['nombre']} (+${op['costo']:.2f})")
            rb.setProperty("opcion_data", op)
            self.group_leche.addButton(rb)
            layout.addWidget(rb)
        if self.group_leche.buttons():
            self.group_leche.buttons()[0].setChecked(True)

        # 3. EXTRAS (Check Boxes)
        layout.addWidget(QLabel("Extras:"))
        self.lista_extras_cb = []
        for op in self.opciones_db['EXTRA']:
            cb = QCheckBox(f"{op['nombre']} (+${op['costo']:.2f})")
            cb.setProperty("opcion_data", op)
            self.lista_extras_cb.append(cb)
            layout.addWidget(cb)
            
        # --- NUEVO: Cargar datos existentes si se están modificando ---
        if existing_options:
            self.load_existing_options(existing_options)
            
        # Botones Aceptar/Cancelar
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.validar_y_aceptar)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def load_existing_options(self, options_list):
        """ Pre-selecciona los widgets basados en las opciones guardadas. """
        existing_ids = {op['id'] for op in options_list}
        
        # TAMAÑOS (Radio)
        for rb in self.group_tamanos.buttons():
            op_data = rb.property("opcion_data")
            if op_data['id'] in existing_ids:
                rb.setChecked(True)
                break 
                
        # LECHE (Radio)
        for rb in self.group_leche.buttons():
            op_data = rb.property("opcion_data")
            if op_data['id'] in existing_ids:
                rb.setChecked(True)
                break
                
        # EXTRAS (Checkbox)
        for cb in self.lista_extras_cb:
            op_data = cb.property("opcion_data")
            if op_data['id'] in existing_ids:
                cb.setChecked(True)

    def validar_y_aceptar(self):
        """ Recopila las opciones seleccionadas antes de cerrar. """
        # (Esta función no necesita el 'precio_base' y se mantiene igual)
        tamano_seleccionado = self.group_tamanos.checkedButton()
        if tamano_seleccionado:
            self.opciones_seleccionadas.append(tamano_seleccionado.property("opcion_data"))
        
        leche_seleccionada = self.group_leche.checkedButton()
        if leche_seleccionada:
            self.opciones_seleccionadas.append(leche_seleccionada.property("opcion_data"))

        for cb in self.lista_extras_cb:
            if cb.isChecked():
                self.opciones_seleccionadas.append(cb.property("opcion_data"))
                
        self.accept()


# 2. CLASE PRINCIPAL DEL DASHBOARD

class MainApp(QMainWindow):
    def __init__(self, empleado_id_logueado, empleado_puesto_logueado):
        super().__init__()
        
        flags = Qt.WindowType.Window | Qt.WindowType.WindowTitleHint | \
                Qt.WindowType.WindowMinimizeButtonHint | Qt.WindowType.WindowCloseButtonHint
        self.setWindowFlags(flags)
        
        # Bandera para controlar el cierre
        self.is_logging_out = False
        
        self.empleado_id_logueado = empleado_id_logueado

        self.empleado_id_logueado = empleado_id_logueado
        self.empleado_puesto_logueado = empleado_puesto_logueado
        self.roles_admin = ["Gerente", "Dueño"]  # Roles con acceso a administración
        print(f"--- DEBUG: Empleado ID {self.empleado_id_logueado} ({self.empleado_puesto_logueado}) ha iniciado sesión.")

        self.db_name = 'cafeteria.db'
        self.conn = None
        self.cursor = None
        self.conectar_db()
        
        
        loader = QUiLoader()
        self.ui_instance = loader.load("main_dashboard.ui") 
        
        if self.ui_instance is None:
            QMessageBox.critical(self, "Error de Carga", "No se pudo cargar main_dashboard.ui.")
            sys.exit(1)
            
        central_widget = self.ui_instance.centralWidget()
        
        if central_widget:
            central_widget.setParent(None) 
            self.setCentralWidget(central_widget)
        
        self.setWindowTitle("Sistema de Gestión de Cafetería - Dashboard")
        self.setGeometry(self.ui_instance.geometry())
        self.carrito_actual = []
        self.tab_control = self.findChild(QTabWidget, 'tab_control')
        
        self.btn_logout = self.findChild(QPushButton, 'btn_logout')
        if self.btn_logout:
            self.btn_logout.clicked.connect(self.logout_y_terminar_turno)
        else:
            print("--- ADVERTENCIA DEBUG: Botón 'btn_logout' no encontrado en el .ui")

        if self.tab_control:
            self.tab_control.currentChanged.connect(self.controlar_acceso_tabs)
            print("QTabWidget cargado y encontrado.")
           
            self.setup_turno_inicio_tab()
            self.setup_turno_fin_tab()
            self.setup_venta_tab() 
            self.setup_materia_prima_tab()
            self.setup_admin_tab()   
        else:
             print("Error: QTabWidget 'tab_control' no encontrado.")
    


    def controlar_acceso_tabs(self, index):
        """
        Se ejecuta CADA VEZ que el usuario intenta cambiar de pestaña.
        Verifica el permiso para la pestaña de Administración (Índice 4).
        """
        
        # Índice 4 corresponde a la 5ta pestaña: "Administrar"
        admin_tab_index = 4 
        
        if index == admin_tab_index:
            # Verificar si el rol del usuario NO está en la lista de roles permitidos
            if self.empleado_puesto_logueado not in self.roles_admin:
                
                # 1. Mostrar advertencia
                QMessageBox.warning(self, "Acceso Denegado", 
                                    f"Acceso restringido.\nSolo los roles {self.roles_admin} pueden acceder a esta sección.")
                
                # 2. Forzar el regreso a una pestaña segura (ej. Venta, índice 2)
                self.tab_control.setCurrentIndex(2)
    

    def logout_y_terminar_turno(self):
        """ Cierra el turno actual y cierra la ventana principal. """
        
        respuesta = QMessageBox.question(self, "Cerrar Sesión", 
                                        "¿Está seguro de que desea cerrar sesión y terminar su turno actual?",
                                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if respuesta == QMessageBox.StandardButton.No:
            # Si el usuario presiona "No" (y vino del 'closeEvent'),
            # el cierre se cancela y la app sigue abierta.
            return

        try:
            # ... (Toda tu lógica de buscar el turno abierto y cerrarlo en la DB) ...
            
            self.cursor.execute("""
                SELECT id FROM turnos 
                WHERE empleado_id = ? AND hora_salida IS NULL
                ORDER BY hora_entrada DESC LIMIT 1
            """, (self.empleado_id_logueado,))
            
            turno_abierto = self.cursor.fetchone()
            
            if turno_abierto:
                turno_id = turno_abierto[0]
                ahora = QDateTime.currentDateTime().toString(Qt.DateFormat.ISODate)
                self.cursor.execute("UPDATE turnos SET hora_salida = ? WHERE id = ?", (ahora, turno_id))
                self.conn.commit()
                print(f"--- DEBUG: Turno {turno_id} cerrado automáticamente para el empleado {self.empleado_id_logueado}.")
            else:
                print(f"--- DEBUG: No se encontró un turno abierto para cerrar (Empleado {self.empleado_id_logueado}).")

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"No se pudo registrar la salida del turno: {e}")
            
        # Cerrar la conexión a la DB
        if self.conn:
            self.conn.close()

        self.is_logging_out = True
        

        self.close() 

    def closeEvent(self, event):
        """
        Intercepta la señal de cierre de la ventana (el clic en la 'X').
        """
        if self.is_logging_out:
            event.accept()
            return
        event.ignore()

        self.logout_y_terminar_turno()
        
    def conectar_db(self):
        """Intenta establecer la conexión a la base de datos."""
        try:
            self.conn = sqlite3.connect(self.db_name)
            self.cursor = self.conn.cursor()
            print("--- DEBUG: Conexión a DB exitosa.") 
        except sqlite3.Error as e:
            print(f"--- ERROR DEBUG: Fallo CRÍTICO de conexión a DB: {e}") 
            QMessageBox.critical(self, "Error de DB", f"No se pudo conectar a {self.db_name}: {e}")
            sys.exit(1)

    # LÓGICA DE INICIAR/TERMINAR TURNO
    
    def setup_turno_inicio_tab(self):
        self.txt_inicio_empleado_id = self.findChild(QLineEdit, 'txt_inicio_empleado_id')
        self.btn_iniciar_turno = self.findChild(QPushButton, 'btn_iniciar_turno')
        self.lbl_inicio_mensaje = self.findChild(QLabel, 'lbl_inicio_mensaje')
        
        if self.btn_iniciar_turno:
            self.btn_iniciar_turno.clicked.connect(self.registrar_entrada)
        if self.lbl_inicio_mensaje:
            self.lbl_inicio_mensaje.setStyleSheet("color: blue;")
            self.lbl_inicio_mensaje.setText("")
        
    def registrar_entrada(self):
        empleado_id = self.txt_inicio_empleado_id.text().strip()
        if not empleado_id.isdigit():
            self.lbl_inicio_mensaje.setStyleSheet("color: red;")
            self.lbl_inicio_mensaje.setText("Error: ID de empleado debe ser numérico.")
            return
            
        self.cursor.execute("SELECT (nombres || ' ' || IFNULL(apellido_paterno, '')) FROM empleados WHERE id_empleado = ?", (empleado_id,))
        empleado = self.cursor.fetchone()
        if not empleado:
            self.lbl_inicio_mensaje.setStyleSheet("color: red;")
            self.lbl_inicio_mensaje.setText(f"Error: Empleado con ID {empleado_id} no encontrado.")
            return
            
        nombre_empleado = empleado[0]
        self.cursor.execute("SELECT id FROM turnos WHERE empleado_id = ? AND hora_salida IS NULL", (empleado_id,))
        if self.cursor.fetchone():
            self.lbl_inicio_mensaje.setStyleSheet("color: orange;")
            self.lbl_inicio_mensaje.setText(f"Advertencia: {nombre_empleado} ya tiene un turno abierto.")
            return

        ahora = QDateTime.currentDateTime().toString(Qt.DateFormat.ISODate)
        try:
            self.cursor.execute("INSERT INTO turnos (empleado_id, hora_entrada, hora_salida) VALUES (?, ?, NULL)", (empleado_id, ahora))
            self.conn.commit()
            self.lbl_inicio_mensaje.setStyleSheet("color: green;")
            self.lbl_inicio_mensaje.setText(f"✅ Turno INICIADO para {nombre_empleado} ({ahora})")
            self.txt_inicio_empleado_id.clear()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al registrar entrada: {e}")

    def setup_turno_fin_tab(self):
        self.txt_fin_empleado_id = self.findChild(QLineEdit, 'txt_fin_empleado_id')
        self.btn_terminar_turno = self.findChild(QPushButton, 'btn_terminar_turno')
        self.lbl_fin_mensaje = self.findChild(QLabel, 'lbl_fin_mensaje')
        
        if self.btn_terminar_turno:
            self.btn_terminar_turno.clicked.connect(self.registrar_salida)
        if self.lbl_fin_mensaje:
            self.lbl_fin_mensaje.setStyleSheet("color: blue;")
            self.lbl_fin_mensaje.setText("")
        
    def registrar_salida(self):
        empleado_id = self.txt_fin_empleado_id.text().strip()
        if not empleado_id.isdigit():
            self.lbl_fin_mensaje.setStyleSheet("color: red;")
            self.lbl_fin_mensaje.setText("Error: ID de empleado debe ser numérico.")
            return
            
        self.cursor.execute("SELECT (nombres || ' ' || IFNULL(apellido_paterno, '')) FROM empleados WHERE id_empleado = ?", (empleado_id,))
        empleado = self.cursor.fetchone()
        if not empleado:
            self.lbl_fin_mensaje.setStyleSheet("color: red;")
            self.lbl_fin_mensaje.setText(f"Error: Empleado con ID {empleado_id} no encontrado.")
            return
            
        nombre_empleado = empleado[0]
        self.cursor.execute("""
            SELECT id, hora_entrada FROM turnos 
            WHERE empleado_id = ? AND hora_salida IS NULL
            ORDER BY hora_entrada DESC LIMIT 1
        """, (empleado_id,))
        
        turno = self.cursor.fetchone()
        if not turno:
            self.lbl_fin_mensaje.setStyleSheet("color: orange;")
            self.lbl_fin_mensaje.setText(f"Advertencia: {nombre_empleado} no tiene un turno abierto.")
            return

        turno_id = turno[0]
        hora_entrada = turno[1]
        ahora = QDateTime.currentDateTime().toString(Qt.DateFormat.ISODate)
        
        try:
            self.cursor.execute("UPDATE turnos SET hora_salida = ? WHERE id = ?", (ahora, turno_id))
            self.conn.commit()
            self.lbl_fin_mensaje.setStyleSheet("color: green;")
            self.lbl_fin_mensaje.setText(f"✅ Turno FINALIZADO para {nombre_empleado}. Entrada: {hora_entrada}")
            self.txt_fin_empleado_id.clear()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al registrar salida: {e}")

    # LÓGICA DE MATERIA PRIMA (Inventario)

    def setup_materia_prima_tab(self):
        """ Configura la lógica de la pestaña Materia Prima. """
        
        # Obtener referencias
        self.tabla_mp = self.findChild(QTableWidget, 'tabla_materia_prima')
        self.btn_agregar_mp = self.findChild(QPushButton, 'btn_agregar_mp')
        self.btn_modificar_mp = self.findChild(QPushButton, 'btn_modificar_mp')
        self.btn_eliminar_mp = self.findChild(QPushButton, 'btn_eliminar_mp')
        self.btn_actualizar_mp = self.findChild(QPushButton, 'btn_actualizar_mp')
        self.btn_ajustar_stock_mp = self.findChild(QPushButton, 'btn_ajustar_stock_mp')

        if self.tabla_mp:
            self.tabla_mp.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_mp.setColumnCount(7)
            headers = ["ID", "Nombre", "Presentación", "Unidad", "Cantidad", "Caducidad", "Precio Unitario"]
            self.tabla_mp.setHorizontalHeaderLabels(headers)
            self.tabla_mp.verticalHeader().setDefaultSectionSize(40)
            self.tabla_mp.setColumnHidden(0, True) 
            self.cargar_materia_prima() 
            
            # Conexiones de botones
            if self.btn_agregar_mp:
                self.btn_agregar_mp.clicked.connect(lambda: self.abrir_formulario_mp(is_new=True))
            if self.btn_modificar_mp:
                self.btn_modificar_mp.clicked.connect(lambda: self.abrir_formulario_mp(is_new=False))
            if self.btn_eliminar_mp:
                self.btn_eliminar_mp.clicked.connect(self.eliminar_materia_prima)
            if self.btn_actualizar_mp:
                self.btn_actualizar_mp.clicked.connect(self.cargar_materia_prima)
            if self.btn_ajustar_stock_mp:
                self.btn_ajustar_stock_mp.clicked.connect(self.ajustar_stock_mp)


    # En main_app.py (reemplaza esta función)

    def ajustar_stock_mp(self):
        """
        Permite reducir el stock de un ítem seleccionado (con validación de stock).
        """
        if not self.tabla_mp: return
        
        selected_rows = self.tabla_mp.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Ajustar Stock", "Por favor, seleccione un elemento de la tabla.")
            return

        row_index = selected_rows[0].row()
        item_id = self.tabla_mp.item(row_index, 0).text()
        item_nombre = self.tabla_mp.item(row_index, 1).text()
        
        try:
            # Obtener cantidad actual de la DB
            self.cursor.execute("SELECT cantidad, unidad FROM materia_prima WHERE id = ?", (item_id,))
            resultado = self.cursor.fetchone()
            if not resultado:
                QMessageBox.critical(self, "Error", "No se pudo encontrar el ítem en la base de datos.")
                return
                
            current_cantidad, unidad = resultado

            # Preguntar cuánto se va a restar
            cantidad_a_restar, ok = QInputDialog.getDouble(
                self, 
                "Ajustar Stock", 
                f"Ítem: {item_nombre}\nStock Actual: {current_cantidad} {unidad}\n\n¿Cuánto stock desea RESTAR/REDUCIR?",
                0.0, 0, 10000, 2 
            )
            
            if not ok or cantidad_a_restar <= 0:
                return # Si presiona cancelar o no pone nada

            # --- INICIO DE LA NUEVA VALIDACIÓN ---
            if cantidad_a_restar > current_cantidad:
                QMessageBox.warning(self, "Cantidad Excesiva", 
                                    f"No se puede restar {cantidad_a_restar} {unidad}.\n\n"
                                    f"La cantidad máxima disponible en almacén es {current_cantidad} {unidad}.")
                return # Detener la operación
            # --- FIN DE LA NUEVA VALIDACIÓN ---

            nueva_cantidad = current_cantidad - cantidad_a_restar
            
            # Actualizar la DB
            sql = "UPDATE materia_prima SET cantidad = ? WHERE id = ?"
            self.cursor.execute(sql, (nueva_cantidad, item_id))
            self.conn.commit()
            
            QMessageBox.information(self, "Stock Actualizado", 
                                    f"Se restaron {cantidad_a_restar} {unidad}.\n"
                                    f"Nuevo stock de '{item_nombre}': {nueva_cantidad} {unidad}")
            
            self.cargar_materia_prima() 
            
            # Verificar si el nuevo stock está bajo
            self.verificar_alerta_stock(item_id)

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al ajustar stock: {e}")

    def cargar_materia_prima(self):
        """ Carga los datos de la tabla materia_prima en el QTableWidget. """
        if not self.tabla_mp: return
        
        try:
            sql = "SELECT id, nombre, presentacion, unidad, cantidad, caducidad, precio_unidad, min_stock FROM materia_prima"
            self.cursor.execute(sql)
            resultados = self.cursor.fetchall()
            
            self.tabla_mp.setRowCount(len(resultados))
            
            for fila_idx, fila_data in enumerate(resultados):

                for col_idx, valor in enumerate(fila_data[:7]): 
                    item = QTableWidgetItem(str(valor))
                    
                    if col_idx in [4, 6]: 
                         item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    
                    self.tabla_mp.setItem(fila_idx, col_idx, item)
                    
            self.tabla_mp.resizeColumnsToContents()
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al cargar materia prima: {e}")

    def eliminar_materia_prima(self):
        """ Elimina el elemento seleccionado de la tabla MP. """
        if not self.tabla_mp: return
        
        selected_rows = self.tabla_mp.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Eliminar", "Por favor, seleccione un elemento para eliminar.")
            return

        row_index = selected_rows[0].row()
        item_id = self.tabla_mp.item(row_index, 0).text()
        item_nombre = self.tabla_mp.item(row_index, 1).text()
        
        respuesta = QMessageBox.question(self, "Confirmar Eliminación", 
                                        f"¿Está seguro de eliminar '{item_nombre}'?", 
                                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if respuesta == QMessageBox.StandardButton.Yes:
            try:
                self.cursor.execute("DELETE FROM materia_prima WHERE id = ?", (item_id,))
                self.conn.commit()
                QMessageBox.information(self, "Éxito", f"'{item_nombre}' eliminado correctamente.")
                self.cargar_materia_prima()
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Error DB", f"Fallo al eliminar: {e}")

    def abrir_formulario_mp(self, is_new=True):
        """ Abre el diálogo para agregar o modificar materia prima. """
        item_data = None
        
        if not is_new:
            selected_rows = self.tabla_mp.selectionModel().selectedRows()
            if not selected_rows:
                QMessageBox.warning(self, "Modificar", "Seleccione un elemento para modificar.")
                return

            row_index = selected_rows[0].row()
            item_id = self.tabla_mp.item(row_index, 0).text()
            
            self.cursor.execute("SELECT * FROM materia_prima WHERE id = ?", (item_id,))
            item_data = self.cursor.fetchone()
            if not item_data:
                 QMessageBox.critical(self, "Error", "No se encontraron los datos del ítem.")
                 return

        dialog = FormularioMP(self, is_new=is_new, item_data=item_data)
        dialog.exec()

#------------------------------------------------------------------------------------------------------------------
    # LÓGICA DE VENTA

    def setup_venta_tab(self):
        """ Configura la lógica de la pestaña Venta. """
        
        # Referencias del Panel Izquierdo (Productos)
        self.tab_productos_categorias = self.findChild(QTabWidget, 'tab_productos_categorias')
        self.list_bebidas_calientes = self.findChild(QListWidget, 'list_bebidas_calientes')
        self.list_bebidas_frias = self.findChild(QListWidget, 'list_bebidas_frias')
        self.list_alimentos = self.findChild(QListWidget, 'list_alimentos')
        self.list_otros = self.findChild(QListWidget, 'list_otros')
        self.btn_actualizar_catalogo = self.findChild(QPushButton, 'btn_actualizar_catalogo')

        # Referencias del Panel Derecho (Carrito)
        self.tree_ticket = self.findChild(QTreeWidget, 'tree_ticket')
        self.lbl_venta_total = self.findChild(QLabel, 'lbl_venta_total')
        self.combo_metodo_pago = self.findChild(QComboBox, 'combo_metodo_pago')
        self.btn_eliminar_item = self.findChild(QPushButton, 'btn_eliminar_item')
        self.btn_finalizar_venta = self.findChild(QPushButton, 'btn_finalizar_venta')

        # Configuración inicial
        if self.tree_ticket:
            self.tree_ticket.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tree_ticket.setHeaderLabels(["Producto", "Precio"])
            self.tree_ticket.setColumnWidth(0, 250) 
        
        if self.lbl_venta_total:
            self.lbl_venta_total.setText("Total: $0.00")

        if self.combo_metodo_pago:
            self.combo_metodo_pago.clear()
            self.combo_metodo_pago.addItems(["Efectivo", "Tarjeta"])

        # Cargar productos en las listas
        self.cargar_productos_venta()

        # Conectar Señales
        if self.list_bebidas_calientes:
            self.list_bebidas_calientes.itemDoubleClicked.connect(self.gestionar_agregado_producto)
        if self.list_bebidas_frias:
            self.list_bebidas_frias.itemDoubleClicked.connect(self.gestionar_agregado_producto)
        if self.list_alimentos:
            self.list_alimentos.itemDoubleClicked.connect(self.gestionar_agregado_producto)
        if self.list_otros:
            self.list_otros.itemDoubleClicked.connect(self.gestionar_agregado_producto)
            
        if self.btn_eliminar_item:
            self.btn_eliminar_item.clicked.connect(self.eliminar_item_del_carrito)
        if self.btn_finalizar_venta:
            self.btn_finalizar_venta.clicked.connect(self.finalizar_venta)
        if self.btn_actualizar_catalogo:
            self.btn_actualizar_catalogo.clicked.connect(self.cargar_productos_venta)
        if self.tree_ticket:
            self.tree_ticket.itemDoubleClicked.connect(self.gestionar_modificacion_item)



    def gestionar_modificacion_item(self, item, column):
        """
        Maneja el doble clic en el carrito (tree_ticket) para modificar un ítem.
        """
        
        # 1. Obtener los datos del ítem seleccionado
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data: return
        
        tipo, idx_padre, idx_opcion = data
        
        # 2. Solo podemos modificar el ítem "padre" (el producto), no los extras
        if tipo != 'producto':
            QMessageBox.information(self, "Modificar Opción", 
                                    "Para modificar extras, elimine el extra individual y vuelva a agregar el producto principal si es necesario.")
            return

        try:
            item_data = self.carrito_actual[idx_padre]
        except IndexError:
            QMessageBox.critical(self, "Error", "Error de sincronización del carrito. Refrescando...")
            self.actualizar_tree_ticket()
            return
            
        # 3. Verificar si es personalizable (Bebida) o Agrupable (Alimento/Otro)
        cat_id = item_data['cat_id']
        
        if cat_id in [1, 2]: # Es Bebida (Abrir diálogo de opciones)
            
            dialog = FormularioOpcionesProducto(self, item_data['producto_id'], 
                                                existing_options=item_data['opciones'])
            
            if dialog.exec() == QDialog.DialogCode.Accepted:
                # Si el usuario acepta, recalcular todo para ese ítem
                nuevas_opciones = dialog.opciones_seleccionadas
                precio_base = item_data['precio_base']
                
                subtotal_total = precio_base
                precio_con_tamano = precio_base

                for op in nuevas_opciones:
                    subtotal_total += op['costo']
                    if op['tipo'] == 'TAMAÑO':
                        precio_con_tamano += op['costo']
                
                # Actualizar el ítem EN EL CARRITO
                item_data['opciones'] = nuevas_opciones
                item_data['subtotal'] = subtotal_total
                item_data['precio_con_tamano'] = precio_con_tamano
                
        elif cat_id in [3, 4]: # Es Alimento/Otro (Preguntar nueva cantidad)
            
            nueva_cantidad, ok = QInputDialog.getInt(
                self, 
                "Modificar Cantidad", 
                f"Establecer nueva cantidad para '{item_data['nombre']}':",
                item_data['cantidad'], # Valor inicial
                1, 100, 1 # min, max, step
            )
            
            if not ok: return

            # Actualizar el ítem EN EL CARRITO
            item_data['cantidad'] = nueva_cantidad
            item_data['subtotal'] = item_data['precio_base'] * nueva_cantidad

        # 4. Refrescar la UI
        self.actualizar_tree_ticket()

    def cargar_productos_venta(self):
        """ 
        Carga los productos activos desde la DB en las listas de la UI.
        (Versión Corregida usando Nombres de Categoría)
        """
        
        # 1. Mapeo de Nombres de Categoría a los QListWidget
        listas_map_nombres = {
            'Bebidas Calientes': self.list_bebidas_calientes,
            'Bebidas Frías': self.list_bebidas_frias,
            'Alimentos': self.list_alimentos,
            'Otros': self.list_otros
        }
        
        # Limpiar todas las listas primero
        for lista in listas_map_nombres.values():
            if lista: 
                lista.clear()

        try:
            # 2. Consulta SQL con JOIN para obtener el nombre de la categoría
            sql = """SELECT p.id, p.nombre, p.precio, p.categoria_id, c.nombre 
                     FROM productos p 
                     JOIN categorias c ON p.categoria_id = c.id 
                     WHERE p.activo = 1"""
                     
            self.cursor.execute(sql)
            productos = self.cursor.fetchall()
            
            # 3. Llenar las listas
            for prod_id, nombre, precio, cat_id, cat_nombre in productos:
                
                # Buscar el widget de lista correcto usando el nombre de la categoría
                lista_widget = listas_map_nombres.get(cat_nombre)
                
                if lista_widget:
                    item_texto = f"{nombre} - ${precio:.2f}"
                    item = QListWidgetItem(item_texto)
                    
                    # Guardar los datos (ID, Nombre, Precio, CatID) en el item
                    item.setData(Qt.ItemDataRole.UserRole, (prod_id, nombre, precio, cat_id))
                    lista_widget.addItem(item)
                else:
                    print(f"Advertencia: Categoría '{cat_nombre}' no tiene QListWidget asignado.")

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"No se pudieron cargar productos: {e}")

    # En main_app.py (reemplaza esta función completa)

    # En main_app.py (reemplaza esta función)

    def gestionar_agregado_producto(self, item):
        """
        Maneja el doble clic en un producto.
        (Versión Corregida: Agrupa Alimentos/Otros, mantiene Bebidas únicas)
        """
        producto_data = item.data(Qt.ItemDataRole.UserRole)
        (prod_id, nombre, precio_base, cat_id) = producto_data
        
        # --- LÓGICA DE BEBIDAS (Personalizables, Cat 1 y 2) ---
        if cat_id in [1, 2]:
            opciones_seleccionadas = []
            dialog = FormularioOpcionesProducto(self, prod_id)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                opciones_seleccionadas = dialog.opciones_seleccionadas
            else:
                return 

            subtotal_total = precio_base
            precio_con_tamano = precio_base

            for op in opciones_seleccionadas:
                subtotal_total += op['costo']
                if op['tipo'] == 'TAMAÑO':
                    precio_con_tamano += op['costo']
            
            item_carrito = {
                'producto_id': prod_id, 'nombre': nombre, 'precio_base': precio_base,
                'cantidad': 1, 
                'opciones': opciones_seleccionadas,
                'precio_con_tamano': precio_con_tamano,
                'subtotal': subtotal_total,
                'cat_id': cat_id # <-- AÑADIDO
            }
            self.carrito_actual.append(item_carrito)

        # --- LÓGICA DE ALIMENTOS Y OTROS (Agrupables, Cat 3 y 4) ---
        elif cat_id in [3, 4]:
            
            item_existente = None
            indice_existente = -1
            
            for i, item_en_carrito in enumerate(self.carrito_actual):
                if item_en_carrito['producto_id'] == prod_id and not item_en_carrito['opciones']:
                    item_existente = item_en_carrito
                    indice_existente = i
                    break
            
            cantidad_a_agregar, ok = QInputDialog.getInt(
                self, "Agregar Cantidad", f"¿Cuántos '{nombre}' desea agregar?",
                1, 1, 100, 1 
            )
            
            if not ok: return

            if item_existente:
                item_existente['cantidad'] += cantidad_a_agregar
                item_existente['subtotal'] = item_existente['precio_base'] * item_existente['cantidad']
            else:
                item_carrito = {
                    'producto_id': prod_id, 'nombre': nombre, 'precio_base': precio_base,
                    'cantidad': cantidad_a_agregar,
                    'opciones': [], 
                    'precio_con_tamano': precio_base, 
                    'subtotal': precio_base * cantidad_a_agregar,
                    'cat_id': cat_id # <-- AÑADIDO
                }
                self.carrito_actual.append(item_carrito)

        self.actualizar_tree_ticket()


    def actualizar_tree_ticket(self):
        """ Borra y vuelve a dibujar el QTreeWidget del carrito (con altura de fila). """
        if not self.tree_ticket: return
        
        self.tree_ticket.clear()
        total_venta = 0.0
        
        # --- Define la altura de las filas aquí (en píxeles) ---
        altura_fila_principal = 40 
        altura_fila_extra = 30
        
        for idx, item in enumerate(self.carrito_actual):
            # El total general usa el 'subtotal' (que incluye todo)
            total_venta += item['subtotal']
            
            # 1. Crear el Item Padre (El Producto)
            nombre_padre = item['nombre']
            
            # --- INICIO DE CORRECCIÓN (Mostrar Cantidad o Tamaño) ---
            
            # Si tiene opciones (es Bebida), mostrar el tamaño
            if item['opciones']:
                precio_fila = item['precio_con_tamano']
                for op in item['opciones']:
                    if op['tipo'] == 'TAMAÑO':
                        nombre_padre += f" ({op['nombre']})"
                        break
            # Si NO tiene opciones (es Alimento/Otro), mostrar cantidad
            else:
                precio_fila = item['subtotal']
                if item['cantidad'] > 1:
                    nombre_padre += f" (x{item['cantidad']})"
            
            item_padre = QTreeWidgetItem([nombre_padre, f"${precio_fila:.2f}"])
            
            # --- FIN DE CORRECCIÓN ---

            # Establece la altura mínima para la fila del producto
            item_padre.setSizeHint(0, QSize(100, altura_fila_principal)) 
            item_padre.setData(0, Qt.ItemDataRole.UserRole, ('producto', idx, -1))

            # 2. Crear Items Hijos (Extras y Leche)
            for op_idx, opcion in enumerate(item['opciones']):
                # Mostrar solo extras (Leche y Extras) que tengan costo
                if opcion['tipo'] != 'TAMAÑO' and opcion['costo'] > 0:
                    item_hijo = QTreeWidgetItem([f"  ↳ {opcion['nombre']}", f"${opcion['costo']:.2f}"])
                    item_hijo.setSizeHint(0, QSize(100, altura_fila_extra))
                    item_hijo.setData(0, Qt.ItemDataRole.UserRole, ('opcion', idx, op_idx))
                    item_padre.addChild(item_hijo)

            self.tree_ticket.addTopLevelItem(item_padre)
            
        self.tree_ticket.expandAll()
        self.lbl_venta_total.setText(f"Total: ${total_venta:,.2f}")

    def eliminar_item_del_carrito(self):
        """ Elimina el ítem seleccionado (producto completo o solo un extra). """
        item_seleccionado = self.tree_ticket.currentItem()
        if not item_seleccionado:
            QMessageBox.warning(self, "Error", "Seleccione un ítem del carrito para eliminar.")
            return

        # Obtenemos los datos guardados: (tipo, indice_padre, indice_opcion)
        data = item_seleccionado.data(0, Qt.ItemDataRole.UserRole)
        
        if not data: return

        tipo, idx_padre, idx_opcion = data

        try:
            if tipo == 'producto':
                # Eliminar el producto completo (del índice padre)
                self.carrito_actual.pop(idx_padre)
                
            elif tipo == 'opcion':
                # Eliminar solo el extra (del índice de opción)
                item_padre_data = self.carrito_actual[idx_padre]
                opcion_eliminada = item_padre_data['opciones'].pop(idx_opcion)
                
                # Recalcular subtotal del padre
                item_padre_data['subtotal'] -= opcion_eliminada['costo']
                if opcion_eliminada['tipo'] == 'TAMAÑO':
                    item_padre_data['precio_con_tamano'] -= opcion_eliminada['costo']

            # Refrescar la UI
            self.actualizar_tree_ticket()

        except IndexError:
            QMessageBox.critical(self, "Error", "Error de sincronización del carrito. Refrescando...")
            self.actualizar_tree_ticket()
            

    def finalizar_venta(self):
        """ 
        Registra la venta en la base de datos.
        Si es Efectivo, calcula el cambio y registra el monto recibido.
        """
        
        if not self.carrito_actual:
            QMessageBox.warning(self, "Venta Vacía", "No hay productos en el carrito.")
            return
            
        metodo_pago = self.combo_metodo_pago.currentText()
        total_venta = sum(item['subtotal'] for item in self.carrito_actual)
        empleado_id = self.empleado_id_logueado 
        
        cambio = 0.0
        mensaje_confirmacion = ""
        monto_recibido_db = None # <-- NUEVA LÍNEA: Valor por defecto (NULL)

        if metodo_pago == "Efectivo":
            pago_cliente, ok = QInputDialog.getDouble(
                self, 
                "Pago en Efectivo", 
                f"Total a Pagar: ${total_venta:,.2f}\n\n¿Cuánto dinero recibió?",
                total_venta, 0, 100000, 2
            )
            
            if not ok: return 
            if pago_cliente < total_venta:
                QMessageBox.warning(self, "Pago Insuficiente", 
                                    f"El monto recibido (${pago_cliente:,.2f}) es menor que el total (${total_venta:,.2f}).")
                return

            cambio = pago_cliente - total_venta
            monto_recibido_db = pago_cliente # <-- NUEVA LÍNEA: Guardar el monto
            
            mensaje_confirmacion = (
                f"Total: ${total_venta:,.2f}\n"
                f"Recibido: ${pago_cliente:,.2f}\n"
                f"Cambio: ${cambio:,.2f}\n\n"
                "¿Registrar Venta?"
            )
        else: # Tarjeta
            monto_recibido_db = total_venta # <-- NUEVA LÍNEA: Si es tarjeta, se recibe el total
            mensaje_confirmacion = (
                f"Total: ${total_venta:,.2f}\n"
                f"Método: {metodo_pago}\n\n"
                "¿Registrar Venta?"
            )
            
        respuesta = QMessageBox.question(self, "Confirmar Venta", 
                                        mensaje_confirmacion,
                                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if respuesta == QMessageBox.StandardButton.No:
            return

        # 5. Guardar en Base de Datos (SQL Corregido)
        try:
            ahora = QDateTime.currentDateTime().toString(Qt.DateFormat.ISODate)
            
            # --- CORRECCIÓN SQL: Añadir monto_recibido ---
            sql_venta = """INSERT INTO ventas 
                         (empleado_id, fecha_venta, total_venta, tipo_pago, monto_recibido) 
                         VALUES (?, ?, ?, ?, ?)"""
            
            # --- CORRECCIÓN SQL: Añadir monto_recibido_db a la tupla ---
            self.cursor.execute(sql_venta, (empleado_id, ahora, total_venta, metodo_pago, monto_recibido_db))
            venta_id = self.cursor.lastrowid 

            sql_detalle = "INSERT INTO detalle_venta (venta_id, producto_id, precio_base, cantidad, subtotal) VALUES (?, ?, ?, ?, ?)"
            sql_opciones = "INSERT INTO detalle_opciones (detalle_venta_id, opcion_id, costo_aplicado) VALUES (?, ?, ?)"

            for item in self.carrito_actual:
                self.cursor.execute(sql_detalle, (venta_id, item['producto_id'], item['precio_base'], item['cantidad'], item['subtotal']))
                detalle_venta_id = self.cursor.lastrowid
                
                for opcion in item['opciones']:
                    self.cursor.execute(sql_opciones, (detalle_venta_id, opcion['id'], opcion['costo']))
            
            self.conn.commit()
            
            mensaje_exito = f"Venta #{venta_id} registrada correctamente."
            if metodo_pago == "Efectivo":
                mensaje_exito += f"\n\nCAMBIO A ENTREGAR: ${cambio:,.2f}"
            
            QMessageBox.information(self, "Éxito", mensaje_exito)
            
            self.carrito_actual = []
            self.actualizar_tree_ticket()
            
        except sqlite3.Error as e:
            self.conn.rollback() 
            QMessageBox.critical(self, "Error DB", f"No se pudo registrar la venta: {e}")
#------------------------------------------------------------------------------------------------------------------
    # LÓGICA DE ADMINISTRACIÓN
    
    def setup_admin_tab(self):
        """ Configura la lógica de la pestaña Administración (que contiene el QTabWidget interno). """
        self.tab_admin_control = self.findChild(QTabWidget, 'tab_admin_control')
        
        if self.tab_admin_control:
            print("--- DEBUG: 'tab_admin_control' (Tab Interna) ENCONTRADO.")
            self.setup_admin_empleados()
            self.setup_admin_productos()
            self.setup_admin_ventas()
            self.setup_admin_balance()
        else:
            print("--- ERROR DEBUG: 'tab_admin_control' NO ENCONTRADO. Revisa el .ui")
        
    # --- Gestión de Empleados ---

    def setup_admin_empleados(self):
        """ Configura la lógica de la sub-pestaña de Empleados. """
        self.tabla_empleados = self.findChild(QTableWidget, 'tabla_empleados')
        self.btn_agregar_empleado = self.findChild(QPushButton, 'btn_agregar_empleado')
        self.btn_modificar_empleado = self.findChild(QPushButton, 'btn_modificar_empleado')
        self.btn_eliminar_empleado = self.findChild(QPushButton, 'btn_eliminar_empleado')
        self.btn_actualizar_empleados = self.findChild(QPushButton, 'btn_actualizar_empleados')

        if self.tabla_empleados:
            self.tabla_empleados.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_empleados.setColumnCount(9)
            headers = ["ID", "Usuario", "Contraseña", "Nombre Completo", "Dirección", 
                       "Teléfono", "Puesto", "Sueldo Semanal", "Horas Req"]
            self.tabla_empleados.setHorizontalHeaderLabels(headers)
            self.tabla_empleados.verticalHeader().setDefaultSectionSize(40)
            
            self.cargar_empleados()
        else:
            print("--- ERROR DEBUG: 'tabla_empleados' NO ENCONTRADA.")

        # 3. Conectar botones (Validando cada uno por separado)
        if self.btn_agregar_empleado:
            self.btn_agregar_empleado.clicked.connect(lambda: self.abrir_formulario_empleado(is_new=True))
        else:
            print("--- ERROR DEBUG: 'btn_agregar_empleado' NO ENCONTRADO.")

        if self.btn_modificar_empleado:
            self.btn_modificar_empleado.clicked.connect(lambda: self.abrir_formulario_empleado(is_new=False))
        else:
            print("--- ERROR DEBUG: 'btn_modificar_empleado' NO ENCONTRADO.")
            
        if self.btn_eliminar_empleado:
            self.btn_eliminar_empleado.clicked.connect(self.eliminar_empleado)
        else:
            print("--- ERROR DEBUG: 'btn_eliminar_empleado' NO ENCONTRADO.")
            
        if self.btn_actualizar_empleados:
            self.btn_actualizar_empleados.clicked.connect(self.cargar_empleados)
        else:
            print("--- ERROR DEBUG: 'btn_actualizar_empleados' NO ENCONTRADO.")   

    
    def cargar_empleados(self):
        """ Carga los datos de la tabla empleados. """
        if not self.tabla_empleados: return
        
        sql = """SELECT 
                 id_empleado, username, password, 
                 (nombres || ' ' || IFNULL(apellido_paterno, '') || ' ' || IFNULL(apellido_materno, '')) AS nombre_completo, 
                 direccion, telefono, puesto, sueldo_semanal, horas_requeridas 
                 FROM empleados"""
                 
        self.cursor.execute(sql)
        resultados = self.cursor.fetchall()
        
        self.tabla_empleados.setRowCount(len(resultados))
        
        for fila_idx, fila_data in enumerate(resultados):
            for col_idx, valor in enumerate(fila_data):
                item = QTableWidgetItem(str(valor))
                self.tabla_empleados.setItem(fila_idx, col_idx, item)
                
        self.tabla_empleados.resizeColumnsToContents()
    
    def abrir_formulario_empleado(self, is_new=True):
        empleado_data = None
        
        if not is_new:
            selected_rows = self.tabla_empleados.selectionModel().selectedRows()
            if not selected_rows:
                QMessageBox.warning(self, "Modificar", "Seleccione un empleado.")
                return

            row_index = selected_rows[0].row()
            empleado_id = self.tabla_empleados.item(row_index, 0).text()
            self.cursor.execute("""
                SELECT id_empleado, username, password, nombres, direccion, telefono, 
                       puesto, sueldo_semanal, horas_requeridas, 
                       apellido_paterno, apellido_materno 
                FROM empleados WHERE id_empleado = ?
            """, (empleado_id,))
            
            empleado_data = self.cursor.fetchone()
            if not empleado_data:
                 QMessageBox.critical(self, "Error", "No se encontraron los datos del empleado.")
                 return

        dialog = FormularioEmpleado(self, is_new=is_new, empleado_data=empleado_data)
        dialog.exec()
        
    def eliminar_empleado(self):
        selected_rows = self.tabla_empleados.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Eliminar", "Seleccione un empleado.")
            return

        row_index = selected_rows[0].row()
        empleado_id = self.tabla_empleados.item(row_index, 0).text()
        empleado_nombre = self.tabla_empleados.item(row_index, 3).text() 
        
        respuesta = QMessageBox.question(self, "Confirmar", f"¿Eliminar a '{empleado_nombre}' (ID: {empleado_id})?", 
                                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if respuesta == QMessageBox.StandardButton.Yes:
            try:
                self.cursor.execute("DELETE FROM empleados WHERE id_empleado = ?", (empleado_id,))
                self.conn.commit()
                self.cargar_empleados()
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Error DB", f"Fallo al eliminar: {e}")
                
    # --- Gestión de Productos ---

    def setup_admin_productos(self):
        """ Configura la lógica de la sub-pestaña de Productos. """
        self.tabla_productos = self.findChild(QTableWidget, 'tabla_productos')
        self.btn_agregar_producto = self.findChild(QPushButton, 'btn_agregar_producto')
        self.btn_modificar_producto = self.findChild(QPushButton, 'btn_modificar_producto')
        self.btn_eliminar_producto = self.findChild(QPushButton, 'btn_eliminar_producto')
        self.btn_actualizar_productos = self.findChild(QPushButton, 'btn_actualizar_productos')

        if self.tabla_productos:
            self.tabla_productos.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_productos.setColumnCount(7)
            headers = ["ID", "Nombre", "Descripción", "Precio", "Categoría ID", "Costo Prod.", "Activo"]
            self.tabla_productos.setHorizontalHeaderLabels(headers)
            self.tabla_productos.verticalHeader().setDefaultSectionSize(40)
            self.tabla_productos.setColumnHidden(4, True) # Ocultar ID de categoría
            self.cargar_productos() 
            
            self.btn_agregar_producto.clicked.connect(lambda: self.abrir_formulario_producto(is_new=True))
            self.btn_modificar_producto.clicked.connect(lambda: self.abrir_formulario_producto(is_new=False))
            self.btn_eliminar_producto.clicked.connect(self.eliminar_producto)
            self.btn_actualizar_productos.clicked.connect(self.cargar_productos)
            
    def cargar_productos(self):
        """ Carga los datos de la tabla productos. """
        if not self.tabla_productos: return
        
        # Unir Productos con Categorías para mostrar el nombre
        sql = """SELECT p.id, p.nombre, p.descripcion, p.precio, c.nombre, p.costo_produccion, p.activo 
                 FROM productos p JOIN categorias c ON p.categoria_id = c.id"""
        self.cursor.execute(sql)
        resultados = self.cursor.fetchall()
        
        self.tabla_productos.setRowCount(len(resultados))
        
        for fila_idx, fila_data in enumerate(resultados):
            for col_idx, valor in enumerate(fila_data):
                # El valor en índice 4 es el nombre de la categoría (usamos 4-6 para las últimas columnas)
                if col_idx == 6: 
                    valor = "Sí" if valor == 1 else "No"
                item = QTableWidgetItem(str(valor))
                self.tabla_productos.setItem(fila_idx, col_idx, item)
                
        self.tabla_productos.resizeColumnsToContents()

    def abrir_formulario_producto(self, is_new=True):
        producto_data = None
        
        if not is_new:
            selected_rows = self.tabla_productos.selectionModel().selectedRows()
            if not selected_rows:
                QMessageBox.warning(self, "Modificar", "Seleccione un producto.")
                return

            row_index = selected_rows[0].row()
            producto_id = self.tabla_productos.item(row_index, 0).text()
            
            # Traer los datos tal como están en la BD (incluyendo categoria_id)
            self.cursor.execute("SELECT id, nombre, descripcion, precio, categoria_id, costo_produccion, activo FROM productos WHERE id = ?", (producto_id,))
            producto_data = self.cursor.fetchone()
            if not producto_data:
                 QMessageBox.critical(self, "Error", "No se encontraron los datos del producto.")
                 return

        dialog = FormularioProducto(self, is_new=is_new, producto_data=producto_data)
        dialog.exec()
        
    def eliminar_producto(self):
        selected_rows = self.tabla_productos.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Eliminar", "Seleccione un producto.")
            return

        row_index = selected_rows[0].row()
        producto_id = self.tabla_productos.item(row_index, 0).text()
        producto_nombre = self.tabla_productos.item(row_index, 1).text()
        
        respuesta = QMessageBox.question(self, "Confirmar", f"¿Eliminar '{producto_nombre}' (ID: {producto_id})?", 
                                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if respuesta == QMessageBox.StandardButton.Yes:
            try:
                # Se recomienda verificar si el producto está en alguna venta antes de eliminar
                self.cursor.execute("DELETE FROM productos WHERE id = ?", (producto_id,))
                self.conn.commit()
                self.cargar_productos()
            except sqlite3.Error as e:
                QMessageBox.critical(self, "Error DB", f"Fallo al eliminar: {e}")
                
    # --- Reporte Global de Ventas ---

    def setup_admin_ventas(self):
        """ Configura la lógica de la sub-pestaña de Reporte Global de Ventas. """
        self.tabla_reporte_ventas = self.findChild(QTableWidget, 'tabla_reporte_ventas')
        if self.tabla_reporte_ventas:
            self.tabla_reporte_ventas.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.tabla_reporte_ventas.verticalHeader().setDefaultSectionSize(40)
        self.combo_reporte_filtro = self.findChild(QComboBox, 'combo_reporte_filtro')
        self.lbl_total_ventas = self.findChild(QLabel, 'lbl_total_ventas')

        if self.combo_reporte_filtro:
            # Asegurarse de que las opciones no se dupliquen
            self.combo_reporte_filtro.clear() 
            self.combo_reporte_filtro.addItems(["Reporte Mensual", "Reporte Anual", "Detalle de Ventas (Último Mes)"])
            
            # --- INICIO DE CORRECCIÓN ---
            # Asegurarse de que se conecta a la función renombrada
            self.combo_reporte_filtro.currentIndexChanged.connect(self.cargar_reporte_ventas_global)
            
        # --- INICIO DE CORRECCIÓN ---
        # Asegurarse de que llama a la función renombrada
        self.cargar_reporte_ventas_global()

    # En main_app.py (dentro de la clase MainApp)

    def cargar_reporte_ventas_global(self):
        """ 
        Carga los datos de ventas (SOLO VISTA DE REPORTE)
        """
        if not self.tabla_reporte_ventas: 
            print("--- DEBUG: 'tabla_reporte_ventas' no encontrada en Reporte Global.")
            return
        
        # Asegurarse de que el ComboBox exista antes de leerlo
        if not self.combo_reporte_filtro:
            print("--- ERROR DEBUG: combo_reporte_filtro es None.")
            self.tabla_reporte_ventas.setRowCount(0)
            return
            
        filtro = self.combo_reporte_filtro.currentText()
        resultados = []
        
        try:
            if filtro == "Detalle de Ventas (Último Mes)":
                self.tabla_reporte_ventas.setColumnCount(6)
                self.tabla_reporte_ventas.setHorizontalHeaderLabels(["ID Venta", "Fecha", "Empleado ID", "Tipo Pago", "Total", "Monto Recibido"])
                sql = "SELECT id, fecha_venta, empleado_id, tipo_pago, total_venta, monto_recibido FROM ventas ORDER BY fecha_venta DESC LIMIT 100"
                self.cursor.execute(sql)
                resultados = self.cursor.fetchall()

            elif filtro == "Reporte Mensual":
                self.tabla_reporte_ventas.setColumnCount(3)
                self.tabla_reporte_ventas.setHorizontalHeaderLabels(["Período", "Total Ventas", "Ventas (Count)"])
                sql = """SELECT STRFTIME('%Y-%m', fecha_venta), SUM(total_venta), COUNT(id) 
                         FROM ventas WHERE STRFTIME('%Y', fecha_venta) = STRFTIME('%Y', 'now')
                         GROUP BY 1 ORDER BY 1 DESC"""
                self.cursor.execute(sql)
                resultados = self.cursor.fetchall()

            elif filtro == "Reporte Anual":
                self.tabla_reporte_ventas.setColumnCount(3)
                self.tabla_reporte_ventas.setHorizontalHeaderLabels(["Período", "Total Ventas", "Ventas (Count)"])
                sql = """SELECT STRFTIME('%Y', fecha_venta), SUM(total_venta), COUNT(id) 
                         FROM ventas GROUP BY 1 ORDER BY 1 DESC"""
                self.cursor.execute(sql)
                resultados = self.cursor.fetchall()

            # Llenar la tabla
            self.tabla_reporte_ventas.setRowCount(len(resultados))
            is_detalle = (filtro == "Detalle de Ventas (Último Mes)")
            is_reporte = (filtro in ["Reporte Mensual", "Reporte Anual"])

            for fila_idx, fila_data in enumerate(resultados):
                for col_idx, valor in enumerate(fila_data):
                    item = QTableWidgetItem(str(valor))
                    if (is_detalle and col_idx in [4, 5]) or (is_reporte and col_idx == 1):
                        valor_float = 0.0 if valor is None else float(valor) 
                        item.setText(f"${valor_float:,.2f}")
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.tabla_reporte_ventas.setItem(fila_idx, col_idx, item)

            self.tabla_reporte_ventas.resizeColumnsToContents()

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al cargar reporte: {e}")
            self.tabla_reporte_ventas.setRowCount(0)


    def verificar_alerta_stock(self, item_id):
        """
        Comprueba el stock de un ítem específico y lanza una alerta si está bajo.
        """
        try:
            sql = "SELECT nombre, cantidad, min_stock, unidad FROM materia_prima WHERE id = ?"
            self.cursor.execute(sql, (item_id,))
            resultado = self.cursor.fetchone()
            
            if resultado:
                nombre, cantidad, min_stock, unidad = resultado
                
                # La comprobación de alerta
                if cantidad <= min_stock:
                    QMessageBox.warning(self, "Alerta de Stock Bajo", 
                                        f"¡Inventario bajo para '{nombre}'!\n\n"
                                        f"Cantidad Actual: {cantidad} {unidad}\n"
                                        f"Stock Mínimo: {min_stock} {unidad}")
        except sqlite3.Error as e:
            print(f"Error al verificar stock: {e}")



    def cargar_balance_financiero(self):
        """ 
        Calcula y muestra el balance de UN SOLO MES (Ventas vs Sueldos + COGS).
        (Versión Corregida: COGS multiplica por cantidad)
        """
        
        # 1. Obtener el período seleccionado
        ano_sel = self.combo_balance_ano.currentText()
        mes_nombre_sel = self.combo_balance_mes.currentText()
        
        # Convertir nombre de mes a número (ej. "Noviembre" -> "11")
        mes_num_sel = self.meses_map.get(mes_nombre_sel)
        
        if not ano_sel or not mes_num_sel:
            QMessageBox.warning(self, "Error", "Por favor seleccione un año y mes válidos.")
            return
            
        periodo = f"{ano_sel}-{mes_num_sel}" # Formato YYYY-MM
        
        try:
            # --- 2. CALCULAR INGRESOS (VENTAS) ---
            sql_ventas = "SELECT SUM(total_venta) FROM ventas WHERE STRFTIME('%Y-%m', fecha_venta) = ?"
            self.cursor.execute(sql_ventas, (periodo,))
            resultado_ventas = self.cursor.fetchone()
            ingresos_mes = resultado_ventas[0] if resultado_ventas[0] else 0.0
            
            # --- 3. CALCULAR COSTOS ---
            
            # 3a. Costo de Sueldos (Estimación mensual)
            costo_sueldos_semanal = self.calcular_costo_sueldos_semanal()
            costo_sueldos_mes = costo_sueldos_semanal * 4.33 
            
            # 3b. Costo de Mercancía Vendida (COGS / Materia Prima)
            sql_cogs = """
                SELECT SUM(p.costo_produccion * dv.cantidad)
                FROM ventas v
                JOIN detalle_venta dv ON v.id = dv.venta_id
                JOIN productos p ON dv.producto_id = p.id
                WHERE STRFTIME('%Y-%m', v.fecha_venta) = ?
            """
            self.cursor.execute(sql_cogs, (periodo,))
            resultado_cogs = self.cursor.fetchone()
            costo_cogs_mes = resultado_cogs[0] if resultado_cogs[0] else 0.0
            
            # Costo Total
            costo_total_mes = costo_sueldos_mes + costo_cogs_mes
            
            # 4. CALCULAR BALANCE NETO
            balance_neto = ingresos_mes - costo_total_mes
            
            # 5. ACTUALIZAR ETIQUETAS (DESGLOSADO)
            if self.lbl_balance_ventas_total:
                self.lbl_balance_ventas_total.setText(f"Ingresos Totales (Ventas): ${ingresos_mes:,.2f}")
            if self.lbl_balance_sueldos_total:
                self.lbl_balance_sueldos_total.setText(f"Costos (Sueldos Est.): ${costo_sueldos_mes:,.2f}")
            if self.lbl_balance_cogs_total:
                self.lbl_balance_cogs_total.setText(f"Costos (Materia Prima): ${costo_cogs_mes:,.2f}")
            
            if self.lbl_balance_neto:
                self.lbl_balance_neto.setText(f"BALANCE NETO (Mes): ${balance_neto:,.2f}")
                
                # Cambiar color según resultado
                if balance_neto < 0:
                    self.lbl_balance_neto.setStyleSheet("color: red; font-weight: bold; font-size: 16px;")
                else:
                    self.lbl_balance_neto.setStyleSheet("color: green; font-weight: bold; font-size: 16px;")

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al cargar reporte de balance: {e}")

    # --- Reporte de Balance ---

    def setup_admin_balance(self):
        """ Configura la lógica de la sub-pestaña de Balance (con filtros dinámicos). """
        
        # 1. Encontrar los widgets de filtro
        self.combo_balance_ano = self.findChild(QComboBox, 'combo_balance_ano')
        self.combo_balance_mes = self.findChild(QComboBox, 'combo_balance_mes')
        self.btn_cargar_balance = self.findChild(QPushButton, 'btn_cargar_balance')
        
        # 2. Encontrar las etiquetas de resultado
        self.tabla_balance = self.findChild(QTableWidget, 'tabla_balance') 
        self.lbl_balance_ventas_total = self.findChild(QLabel, 'lbl_balance_ventas_total')
        self.lbl_balance_sueldos_total = self.findChild(QLabel, 'lbl_balance_sueldos_total')
        self.lbl_balance_cogs_total = self.findChild(QLabel, 'lbl_balance_cogs_total')
        self.lbl_balance_neto = self.findChild(QLabel, 'lbl_balance_neto')

        if self.tabla_balance:
            self.tabla_balance.setVisible(False)
            
        # 3. Mapas de Meses (para conversión)
        self.meses_map = {
            "Enero": "01", "Febrero": "02", "Marzo": "03", "Abril": "04", 
            "Mayo": "05", "Junio": "06", "Julio": "07", "Agosto": "08", 
            "Septiembre": "09", "Octubre": "10", "Noviembre": "11", "Diciembre": "12"
        }
        self.meses_map_numeros = {v: k for k, v in self.meses_map.items()}

        # 4. Llenar Años (Dinámicamente)
        if self.combo_balance_ano:
            self.combo_balance_ano.clear()
            try:
                # Buscar todos los años únicos donde hubo ventas
                self.cursor.execute("SELECT DISTINCT STRFTIME('%Y', fecha_venta) FROM ventas ORDER BY 1 DESC")
                anos = self.cursor.fetchall()
                if anos:
                    self.combo_balance_ano.addItems([a[0] for a in anos])
                else:
                    # Si no hay ventas, añadir el año actual como opción
                    self.combo_balance_ano.addItem(str(datetime.now().year))
                
                # Conectar la señal para que los meses se actualicen al cambiar el año
                self.combo_balance_ano.currentIndexChanged.connect(self.actualizar_meses_balance)
            except sqlite3.Error as e:
                print(f"Error al cargar años: {e}")

        # 5. Conectar el botón
        if self.btn_cargar_balance:
            self.btn_cargar_balance.clicked.connect(self.cargar_balance_financiero)
        
        # 6. Cargar los meses para el año seleccionado por defecto
        self.actualizar_meses_balance()
        
        # 7. Limpiar etiquetas iniciales
        if self.lbl_balance_ventas_total: self.lbl_balance_ventas_total.setText("Ingresos (Ventas): $0.00")
        if self.lbl_balance_sueldos_total: self.lbl_balance_sueldos_total.setText("Costos (Sueldos Est.): $0.00")
        if self.lbl_balance_cogs_total: self.lbl_balance_cogs_total.setText("Costos (Materia Prima): $0.00")
        if self.lbl_balance_neto: self.lbl_balance_neto.setText("BALANCE NETO: $0.00")


    def actualizar_meses_balance(self):
        """ Llena el ComboBox de meses basado en las ventas del año seleccionado. """
        if not self.combo_balance_ano or not self.combo_balance_mes:
            return # Widgets no encontrados

        ano_sel = self.combo_balance_ano.currentText()
        self.combo_balance_mes.clear()
        
        if not ano_sel:
            return

        try:
            # Buscar meses únicos (formato '01', '02'...) para ese año
            sql = "SELECT DISTINCT STRFTIME('%m', fecha_venta) FROM ventas WHERE STRFTIME('%Y', fecha_venta) = ? ORDER BY 1 DESC"
            self.cursor.execute(sql, (ano_sel,))
            meses_num = self.cursor.fetchall()
            
            if meses_num:
                # Convertir '01' a 'Enero' usando el mapa
                meses_nombres = [self.meses_map_numeros.get(m[0], 'N/A') for m in meses_num]
                self.combo_balance_mes.addItems(meses_nombres)
            else:
                # Si no hay ventas, mostrar el mes actual como opción
                mes_actual_str = datetime.now().strftime("%B").capitalize()
                for k in self.meses_map.keys():
                    if k.lower() == datetime.now().strftime("%B").lower():
                        mes_actual_str = k
                        break
                self.combo_balance_mes.addItem(mes_actual_str)

        except sqlite3.Error as e:
            print(f"Error al cargar meses: {e}")


    def calcular_costo_sueldos_semanal(self):
        """ Calcula el costo total de sueldos por semana (basado en empleados activos). """
        try:
            # Asumimos que todos los empleados en la tabla están activos
            self.cursor.execute("SELECT SUM(sueldo_semanal) FROM empleados")
            resultado = self.cursor.fetchone()
            return resultado[0] if resultado and resultado[0] else 0.0
        except sqlite3.Error as e:
            print(f"Error calculando sueldos: {e}")
            return 0.0

    def cargar_reporte_balance(self):
        """ 
        Carga los datos de balance (Ventas vs Costos Estimados) en la tabla.
        (Versión Corregida 4: Costos basados en tiempo transcurrido)
        """
        if not self.tabla_balance: return
        
        filtro = self.combo_balance_filtro.currentText()
        
        # 1. Calcular Costos (Sueldos)
        costo_sueldos_semanal = self.calcular_costo_sueldos_semanal()
        
        # --- Totales Globales (Inicializados) ---
        total_ventas_global = 0.0
        total_costos_global = 0.0
        
        try:
            if filtro == "Balance Mensual (Este Año)":
                sql_ventas_periodo = """
                    SELECT 
                        STRFTIME('%Y-%m', fecha_venta) as Periodo,
                        SUM(total_venta) as Ventas
                    FROM ventas
                    WHERE STRFTIME('%Y', fecha_venta) = STRFTIME('%Y', 'now')
                    GROUP BY 1 ORDER BY 1 DESC
                """
                costo_periodo_tabla = costo_sueldos_semanal * 4.33 # Costo por mes (aprox)

                # --- LÓGICA DE COSTO TOTAL (CORREGIDA) ---
                mes_actual = datetime.now().month
                total_costos_global = costo_periodo_tabla * mes_actual
                
            elif filtro == "Balance Semanal (Últimos 3 Meses)":
                sql_ventas_periodo = """
                    SELECT 
                        STRFTIME('%Y-W%W', fecha_venta) as Periodo,
                        SUM(total_venta) as Ventas
                    FROM ventas
                    WHERE fecha_venta >= DATE('now', '-3 months')
                    GROUP BY 1 ORDER BY 1 DESC
                """
                costo_periodo_tabla = costo_sueldos_semanal # El costo ya es semanal
                
                # --- LÓGICA DE COSTO TOTAL (CORREGIDA) ---
                # Aprox. 13 semanas en 3 meses
                total_costos_global = costo_periodo_tabla * 13 
            
            # 2. Obtener ventas y calcular ingresos totales
            self.cursor.execute(sql_ventas_periodo)
            resultados_ventas = self.cursor.fetchall()
            # Ingresos totales = Suma de todas las ventas encontradas
            total_ventas_global = sum(fila[1] for fila in resultados_ventas if fila[1])

            # 3. Llenar la Tabla (Mostrando solo períodos con ventas)
            self.tabla_balance.setRowCount(len(resultados_ventas))
            
            for fila_idx, (periodo, ventas_periodo) in enumerate(resultados_ventas):
                ventas_periodo = ventas_periodo or 0.0
                balance_neto_periodo = ventas_periodo - costo_periodo_tabla
                
                # Col 0: Periodo
                self.tabla_balance.setItem(fila_idx, 0, QTableWidgetItem(periodo))
                # Col 1: Ingresos (Ventas)
                item_ventas = QTableWidgetItem(f"${ventas_periodo:,.2f}")
                item_ventas.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.tabla_balance.setItem(fila_idx, 1, item_ventas)
                # Col 2: Costos (Sueldos)
                item_costos = QTableWidgetItem(f"${costo_periodo_tabla:,.2f}")
                item_costos.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.tabla_balance.setItem(fila_idx, 2, item_costos)
                # Col 3: Balance Neto (del período)
                item_neto = QTableWidgetItem(f"${balance_neto_periodo:,.2f}")
                item_neto.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if balance_neto_periodo < 0:
                    item_neto.setForeground(Qt.GlobalColor.red)
                self.tabla_balance.setItem(fila_idx, 3, item_neto)

            # 4. Actualizar Totales (Labels)
            total_neto_global = total_ventas_global - total_costos_global
            
            if self.lbl_balance_ventas_total:
                self.lbl_balance_ventas_total.setText(f"Ingresos Totales (Período): ${total_ventas_global:,.2f}")
            if self.lbl_balance_costos_total:
                self.lbl_balance_costos_total.setText(f"Costos Estimados (Período): ${total_costos_global:,.2f}")
            if self.lbl_balance_neto:
                self.lbl_balance_neto.setText(f"BALANCE NETO ESTIMADO: ${total_neto_global:,.2f}")
                if total_neto_global < 0:
                    self.lbl_balance_neto.setStyleSheet("color: red; font-weight: bold; font-size: 16px;")
                else:
                    self.lbl_balance_neto.setStyleSheet("color: green; font-weight: bold; font-size: 16px;")

            self.tabla_balance.resizeColumnsToContents()

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error DB", f"Fallo al cargar reporte de balance: {e}")
            self.tabla_balance.setRowCount(0)