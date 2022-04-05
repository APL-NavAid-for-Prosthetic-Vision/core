# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *






class CameraView(QGroupBox):
    def __init__(self, tab):
        super().__init__("Camera View")

        self.experiment_tab = tab

        camera_view_layout = QGridLayout()

        self.image_label = QLabel("Cam Image")

        camera_view_layout.addWidget(self.image_label, 0, 0, 1, 1)
        self.setLayout(camera_view_layout)

