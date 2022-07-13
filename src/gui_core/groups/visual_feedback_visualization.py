# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import numpy as np
import cv2

from cv_bridge import CvBridge

from widget_base import WidgetBase

################################################################################
# Group for stimulation visualization
################################################################################
class VisualFeedbackVisualization(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Visual Feedback")

        self.cv_bridge = CvBridge()

        # Access to entire GUI
        self.tab = parent

        self.build_widget()

        # Color table for grid image
        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        # Initialize Grid Image
        self.qimg = None
        cvImg = np.zeros((6, 10))
        self.setImg(QImage(cvImg.data, cvImg.shape[1], cvImg.shape[0], QImage.Format_Grayscale8))


    def build_widget(self):

        # Inner box colored grey
        inner_box = QGroupBox()
        inner_box.setStyleSheet("QGroupBox {background-color: darkgrey; margin-top:-1em;}")

        # Grid Image
        self.disp_img = QLabel(self)

        # Layout
        inner_layout = QGridLayout()
        inner_layout.addWidget(self.disp_img)
        inner_layout.setAlignment(Qt.AlignCenter)
        inner_box.setLayout(inner_layout)
        sim_vis_layout = QGridLayout()
        sim_vis_layout.addWidget(inner_box)
        self.setLayout(sim_vis_layout)


    # On delete, delete the grid image
    def __del__(self):
        del self.disp_img


    ### Setter functions
    # set image
    def setImg(self, qImg: QImage):

        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.qImg = qImg.copy()
        qpixmap = QPixmap.fromImage(self.qImg)

        # Upscale, rotate, downscale
        qpixmap = qpixmap.scaled(160, 160, Qt.KeepAspectRatio)
        angle = self.get_implant_rotation() # WidgetBase method
        qpixmap = qpixmap.transformed(QTransform().rotate(-angle), Qt.SmoothTransformation)
        
        # display image
        self.disp_img.setPixmap(qpixmap)
