from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush, QFont

from tabla_mensual import TablaMensualModel 
from PySide6.QtWidgets import (
    QApplication, QWidget, QListWidget,
    QTableView, QHBoxLayout, QVBoxLayout,
    QLabel, QComboBox, QFormLayout, QDoubleSpinBox, QPushButton, QInputDialog, QMessageBox,
    QHeaderView, QAbstractItemView, QTabWidget
)



class VentasRealesModel(TablaMensualModel):
    def __init__(self):
        pass

    