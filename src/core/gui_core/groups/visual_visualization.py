# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import numpy as np

from widget_base import WidgetBase

################################################################################
# Group for stimulation visualization
################################################################################
class VisualVisualization(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Visual Visualization")

        # Access to entire GUI
        self.tab = parent

        self.build_widget()

        # Color table for grid image
        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        # Initial Grid Image
        cvimg = np.zeros((6, 10))
        self.setImg(cvimg)
        

    def build_widget(self):

        # Inner box colored grey
        inner_box = QGroupBox()
        inner_box.setStyleSheet("QGroupBox {background-color: darkgrey; margin-top:-1em;}")

        # Grid Image
        self.disp_img = QLabel(self)

        # Layout
        inner_layout = QGridLayout()
        inner_layout.addWidget(self.disp_img)
        inner_box.setLayout(inner_layout)
        sim_vis_layout = QGridLayout()
        sim_vis_layout.addWidget(inner_box)
        self.setLayout(sim_vis_layout)


    # On delete, delete the grid image
    def __del__(self):
        del self.disp_img


    ### Setter functions
    # set image
    def setImg(self, cvimg):

        # Get height and width
        height, width = cvimg.shape[:2]

        # Convert to QImage
        cvimg = np.require(cvimg.data, np.uint8, 'C')
        qimg = QImage(cvimg, width, height, width, QImage.Format_Indexed8)
        qimg.setColorTable(self.COLORTABLE)

        # Convert to QPixmap
        qpix = QPixmap.fromImage(qimg)

        # Upscale, rotate, and downscale
        qpix = qpix.scaled(640, 640, Qt.KeepAspectRatio)
        angle = self.tab.visual_override.getRotation()
        qpix = qpix.transformed(QTransform().rotate(-angle),Qt.SmoothTransformation)
        qpix = qpix.scaled(275, 275, Qt.KeepAspectRatio)
        
        # Set image
        self.disp_img.setPixmap(qpix)
