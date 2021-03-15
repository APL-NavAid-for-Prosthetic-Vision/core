# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np


################################################################################
# Group for stimulation visualization
################################################################################
class StimVis(QGroupBox):
    def __init__(self, gui):
        super().__init__("Stimulation Visualization")

        # Access to entire GUI
        self.gui = gui

        # Inner box colored grey
        inner_box = QGroupBox()
        inner_box.setStyleSheet("QGroupBox {background-color: darkgrey; margin-top:-1em;}")

        # Grid Image
        self.disp_img = QLabel(self)

        # Layout
        sim_vis_layout = QGridLayout()
        inner_layout = QGridLayout()
        inner_layout.addWidget(self.disp_img)
        inner_box.setLayout(inner_layout)
        sim_vis_layout.addWidget(inner_box)
        self.setLayout(sim_vis_layout)

        # Color table for grid image
        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        # Initial Grid Image
        cvimg = np.zeros((6, 10))
        self.setImg(cvimg)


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
        angle = self.gui.getRotation()
        qpix = qpix.transformed(QTransform().rotate(-angle),Qt.SmoothTransformation)
        qpix = qpix.scaled(250, 250, Qt.KeepAspectRatio)
        
        # Set image
        self.disp_img.setPixmap(qpix)