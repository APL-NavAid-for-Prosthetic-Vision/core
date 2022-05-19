# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from widget_base import WidgetBase


class CameraView(QGroupBox, WidgetBase):
    
    def __init__(self, parent):
        super().__init__("Camera View")
        WidgetBase.__init__(parent)

        self.build_widget()
    
    
    def build_widget(self):
        
        # camera image
        image_label = QLabel("Cam Image")

        # widget layout
        camera_view_layout = QHBoxLayout()
        camera_view_layout.addWidget(image_label)
        self.setLayout(camera_view_layout)
