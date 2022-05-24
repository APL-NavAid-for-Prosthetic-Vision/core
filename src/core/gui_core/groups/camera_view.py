# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from widget_base import WidgetBase


class CameraView(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Camera View")

        self.build_widget()
    
    
    def build_widget(self):
        
        # camera image
        self.image_label = QLabel("Cam Image")

        # widget layout
        camera_view_layout = QHBoxLayout()
        camera_view_layout.addWidget(self.image_label)
        self.setLayout(camera_view_layout)
