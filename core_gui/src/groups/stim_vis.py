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
    def __init__(self):
        super().__init__("Stimulation Visualization")

        self.setStyleSheet("QGroupBox {background-color: darkgrey;}")

        sim_vis_layout = QGridLayout()
        self.disp_img = QLabel(self)
        sim_vis_layout.addWidget(self.disp_img)
        self.setLayout(sim_vis_layout)

        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        cvimg = np.zeros((6, 10))
        self.setImg(cvimg)

    def setImg(self, cvimg):

        height, width = cvimg.shape[:2]
        cvimg = np.require(cvimg.data, np.uint8, 'C')
        qimg = QImage(cvimg, width, height, width, QImage.Format_Indexed8)
        qimg.setColorTable(self.COLORTABLE)
        qpix = QPixmap.fromImage(qimg)
        qpix = qpix.scaled(250, 250, Qt.KeepAspectRatio)
        self.disp_img.setPixmap(qpix)