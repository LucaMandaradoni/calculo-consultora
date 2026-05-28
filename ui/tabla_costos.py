from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont

from ui.tabla_mensual import TablaMensualModel
from ui.selector_costo import ModoCostoDelegate


class TablaCostosModel(TablaMensualModel):

    def __init__(
        self,
        *args,
        set_modo_fn=None,
        set_porcentaje_fn=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        # self.controller = controller
        self.set_modo_fn = set_modo_fn
        self.set_porcentaje_fn = set_porcentaje_fn

    COL_NOMBRE = 0
    COL_MODO = 1
    COL_PORCENTAJE = 2
    COL_ENE = 3
    COL_TOTAL = 15

    def columnCount(self, parent=None):
        # Nombre + Tipo + % + 12 meses + Total
        return 16

    # =====================================================
    # HEADERS
    # =====================================================

    def headerData(self, section, orientation, role):

        if role == Qt.DisplayRole and orientation == Qt.Horizontal:

            headers = [
                "Unidad",
                "Modo",
                "% Costo",
                "Ene",
                "Feb",
                "Mar",
                "Abr",
                "May",
                "Jun",
                "Jul",
                "Ago",
                "Sep",
                "Oct",
                "Nov",
                "Dic",
                "Total"
            ]

            return headers[section]

        return None

    # =====================================================
    # DATA
    # =====================================================

    def data(self, index, role):

        if not index.isValid():
            return None

        row = index.row()
        col = index.column()

        # =========================================
        # FILA TOTAL
        # =========================================

        if self.es_fila_total(row):

            if role == Qt.DisplayRole:

                if col == 0:
                    return "TOTAL"

                # columnas no sumables
                if col in [1, 2]:
                    return ""

                total = 0

                for item in self.items:

                    valores = self.valores_normalizados(item)

                    if col == 15:
                        total += sum(valores)

                    else:
                        mes = col - 3

                        # if 0 <= mes < 12:
                        #     total += valores[mes]
                        total += valores[mes]

                return f"{total:,.2f}"

            if role == Qt.FontRole:
                f = QFont()
                f.setBold(True)
                return f

            if role == Qt.BackgroundRole:
                return QBrush(QColor("#e9ecef"))

            return None

        # =========================================
        # FILAS NORMALES
        # =========================================

        item = self.items[row]

        # -------- NOMBRE --------

        if col == 0:

            if role == Qt.DisplayRole:
                return item.nombre

            return None

        # -------- MODO --------

        if col == self.COL_MODO:

            if role == Qt.DisplayRole:

                if item.modo_costos == "manual":
                    return "Mes a mes"

                return "% sobre ventas"

            if role == Qt.EditRole:
                return item.modo_costos

            return None

        # -------- PORCENTAJE --------

        if col == 2:

            # if role == Qt.DisplayRole:
            #     return f"{item.porcentaje_costo:.2f}%"


            if role == Qt.DisplayRole:

                if item.modo_costos == "manual":
                    return "—"

                return f"{item.porcentaje_costo:.2f}%"

            if role == Qt.EditRole:
                return item.porcentaje_costo

            return None

        # -------- TOTAL --------

        # valores = item.obtener_costos()
        valores = self.valores_normalizados(item)

        if col == self.COL_TOTAL:

            valor = sum(valores)

            if role == Qt.DisplayRole:
                return f"{valor:,.2f}"

            return None

        # -------- MESES --------

        mes = col - self.COL_ENE
        valor = valores[mes]
        
        # if 0 <= mes < 12:
        #     valor = valores[mes]
        # else:
        #     valor = 0



        if role == Qt.DisplayRole:
            return f"{valor:,.2f}"

        if role == Qt.EditRole:
            return valor



        # =========================================
        # COLORES / BLOQUEOS VISUALES
        # =========================================

        if role == Qt.BackgroundRole:

            # ---------------------------------
            # MODO MANUAL
            # porcentaje deshabilitado
            # ---------------------------------

            if item.modo_costos == "manual":

                if col == 2:
                    return QBrush(QColor("#e9ecef"))

            # ---------------------------------
            # MODO PORCENTAJE
            # meses deshabilitados
            # ---------------------------------

            if item.modo_costos == "porcentaje":

                if 3 <= col <= 14:
                    return QBrush(QColor("#e9ecef"))


        if role == Qt.ForegroundRole:

            # manual -> porcentaje apagado
            if item.modo_costos == "manual":

                if col == 2:
                    return QBrush(QColor("#868e96"))

            # porcentaje -> meses apagados
            if item.modo_costos == "porcentaje":

                if 3 <= col <= 14:
                    return QBrush(QColor("#868e96"))



        # alineación
        if role == Qt.TextAlignmentRole:
            return Qt.AlignRight | Qt.AlignVCenter

        return None



    def valores_normalizados(self, item):
        valores = self.get_valores(item)

        if valores is None:
            valores = []

        return valores + [0] * (12 - len(valores))
    

    def flags(self, index):

        row = index.row()
        col = index.column()

        if self.es_fila_total(row):
            return Qt.ItemIsEnabled

        item = self.items[row]

        # Nombre
        if col == 0:
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable

        # Modo editable
        if col == self.COL_MODO:
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

        # porcentaje editable SOLO si usa porcentaje
        if col == 2:

            if item.modo_costos == "porcentaje":
                return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

            return Qt.ItemIsEnabled

        # total
        if col == 15:
            return Qt.ItemIsEnabled

        # meses

        if self.COL_ENE <= col <= 14:

            if item.modo_costos == "manual":
                return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

            return Qt.ItemIsEnabled | Qt.ItemIsSelectable


        return Qt.ItemIsEnabled


    def setData(self, index, value, role):

        if role != Qt.EditRole:
            return False

        row = index.row()
        col = index.column()

        item = self.items[row]


        if col == self.COL_MODO:


            # if value == "manual":
            #     item.usar_costos_manual()

            # elif value == "porcentaje":
            #     item.usar_costos_porcentaje(item.porcentaje_costo)

            self.set_modo_fn(
                self.empresa,
                item,
                value
            )

            self.dataChanged.emit(
                self.index(row, 0),
                self.index(row, self.COL_TOTAL)
            )

            # self.dataChanged.emit(index, index)


            return True
            # texto = str(value).lower()

            # modo = str(value)

            # if modo == "manual":
                
            #     item.usar_costos_manual()

            # else:
                
            #     item.usar_costos_porcentaje(item.porcentaje_costo)

            # # self.layoutChanged.emit()

            # self.dataChanged.emit(
            #     self.index(row, 0),
            #     self.index(row, 15)
            # )

            # return True

        

        if col == 2:

            try:
                porcentaje = float(value)

                # item.porcentaje_costo = porcentaje

                self.set_porcentaje_fn(
                    self.empresa,
                    item,
                    porcentaje
                )

                self.dataChanged.emit(
                    self.index(row, 2),
                    self.index(row, 15)
                )

                return True

            except:
                return False

        

        if 3 <= col <= 14:

            if item.modo_costos != "manual":
                return False

            try:

                nuevo_valor = float(value)

                mes = col - 3

                set_valor_func = getattr(self, "set_valor", getattr(self, "set_valor_fn", None))


                if set_valor_func:
                    set_valor_func(self.empresa, item, mes, nuevo_valor)
                else:
                    item.costos[mes] = nuevo_valor

                # item.costos[mes] = nuevo_valor
                # print("seteo costo nuevo ", nuevo_valor, " en el mes ", mes)  
                
                # self.controller.cambiar_costo_en_mes(self.empresa, item, nuevo_valor, mes)
                # self.controller.actualizar_valor_generico(self.empresa, item, "costos", mes, nuevo_valor)                

                self.dataChanged.emit(index, index)

                idx_total = self.index(row, 15)

                self.dataChanged.emit(idx_total, idx_total)

                return True

            except:
                return False

        return False