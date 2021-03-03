from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from widgets.button_grid import ButtonGrid


class RotateWidget(QWidget):
    def __init__(self, widget):
        super().__init__()

        self.base_widget = widget

        # Graphics View
        graphicsview = QGraphicsView()
        scene = QGraphicsScene(graphicsview)
        graphicsview.setScene(scene)

        # Proxy
        proxy = QGraphicsProxyWidget()
        proxy.setWidget(widget)
        proxy.setTransformOriginPoint(proxy.boundingRect().center())
        scene.addItem(proxy)

        # Slider
        self.slider = QSlider(minimum=-90, maximum=90, orientation=Qt.Horizontal)
        self.slider.valueChanged.connect(proxy.setRotation)
        label_text = QLabel(
            "{}°".format(self.slider.value()), alignment=Qt.AlignCenter
        )
        self.slider.valueChanged.connect(
            lambda value: label_text.setText("{}°".format(self.slider.value()))
        )
        self.slider.setValue(0)

        # Widget
        lay = QVBoxLayout(self)
        lay.addWidget(graphicsview)
        lay.addWidget(self.slider)
        lay.addWidget(label_text)
    
    def state(self):
        return self.slider.value()