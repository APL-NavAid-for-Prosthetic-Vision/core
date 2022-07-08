# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys
import os
import math

# custom modules
sys.path.insert(0, os.path.dirname(__file__))
from widgets.button_grid import ButtonGrid
from widget_base import WidgetBase


################################################################################
# Rotate any widget provided with spin_box
################################################################################

class RotateWidget(WidgetBase, QWidget):

    # def __init__(self, widget):
    #     super().__init__()

    def __init__(self, parent, base_widget):
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        # Save base widget
        self.base_widget = base_widget

        # Graphics Scene
        graphicsview = QGraphicsView()
        grid_w = self.base_widget.width()
        grid_h = self.base_widget.height()
        scene_size = math.sqrt(grid_w**2 + grid_h**2)
        scene = QGraphicsScene(graphicsview)
        scene.setBackgroundBrush(Qt.darkGray)
        scene.setSceneRect(-(scene_size-grid_w)/2, -(scene_size-grid_h)/2, scene_size, scene_size)

        # Graphics View
        graphicsview.setFixedSize(scene_size, scene_size)
        graphicsview.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        graphicsview.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        graphicsview.setScene(scene)

        # Proxy
        self.proxy = QGraphicsProxyWidget()
        self.proxy.setWidget(self.base_widget)
        self.proxy.setTransformOriginPoint(self.proxy.boundingRect().center())
        scene.addItem(self.proxy)

        # Spin box
        spin_box_label = QLabel("Rotation (deg):")
        self.spin_box = QSpinBox(minimum=-90, maximum=90)
        self.spin_box.setKeyboardTracking(False)
        self.spin_box.valueChanged.connect(self.rotate)
        self.rotation = 0

        # Add widgets to layout
        # lay = QVBoxLayout(self)
        # lay.addWidget(graphicsview)
        # lay.addWidget(self.spin_box)
        lay = QGridLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.addWidget(graphicsview, 0,0,1,2)
        lay.addWidget(spin_box_label, 1,0,1,1)
        lay.addWidget(self.spin_box, 1,1,1,1)

        

    ### Spinner box callback
    # Rotate widget
    def rotate(self):
        self.proxy.setRotation(-self.spin_box.value())
        self.rotation = self.spin_box.value()

        # WidgetBase method
        self.set_implant_rotation(self.rotation)
    
    
    ### Getter functions
    # get rotation amount
    def getState(self): return self.spin_box.value()


    ### Setter functions
    # set rotation amount
    def setState(self, value): self.spin_box.setValue(value)