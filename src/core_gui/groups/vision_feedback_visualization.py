# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import numpy as np
from cv_bridge import CvBridge
from widget_base import WidgetBase
from core.srv import GUISettingsRequest, GUISettingsResponse

################################################################################
# Group for stimulation visualization
################################################################################
class VisionFeedbackVisualization(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Vision Feedback")

        self.cv_bridge = CvBridge()
        self.image_rot = 0  # image rotation in degrees

        self.build_widget()

        # Color table for grid image
        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        # Initialize Grid Image
        self.qpixmap = None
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


    # set image
    def setImg(self, qImg: QImage):

        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.qImg = qImg.copy()
        self.qpixmap = QPixmap.fromImage(self.qImg)

        # Upscale
        self.qpixmap = self.qpixmap.scaled(160, 160, Qt.KeepAspectRatio)

        # rotate, downscale, and display image
        self.displayRotatedImg()


    # set image rotation
    def displayRotatedImg(self):

        if self.qpixmap is None or self.image_rot is None:
            return
        
        # rotate, downscale
        qpixmap = self.qpixmap.transformed(QTransform().rotate(self.image_rot), Qt.SmoothTransformation)
        
        # display image
        self.disp_img.setPixmap(qpixmap)
        # ensure that no part of the image is clipped
        self.disp_img.setScaledContents(True)


    ### Widget Base Methods

    def set_state(self, settings: GUISettingsResponse):
        
        state_change = WidgetBase.set_state(self, settings)

        # image rotation
        if settings.vision_rotation != self.image_rot:
            self.image_rot = settings.vision_rotation

            # update image to match new rotation
            self.displayRotatedImg()

        return state_change
