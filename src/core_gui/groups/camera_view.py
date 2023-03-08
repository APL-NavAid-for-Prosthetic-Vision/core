# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
import numpy as np
import cv2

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


    # set image
    def setImg(self, cvimg):

        # set 32-bit aligned image size
        # both the image and each scan-line of data must be 32-bit aligned
        # https://stackoverflow.com/questions/47090256/qpixmap-fromimage-gives-segment-fault-on-image-converted-from-cvmat
        height, width = cvimg.shape[:2]
        if height%4 != 0 or width%4 != 0:
            cvimg = cv2.resize(cvimg, (width//4*4, height//4*4), interpolation=cv2.INTER_NEAREST)    
        height, width = cvimg.shape[:2]

        # Convert to QImage
        #rospy.logdebug("  qimg = QImage()")
        qimg = QImage(cvimg, width, height, width, QImage.Format_Grayscale8)
        
        # qimg shares memory with cvimg which causes a seg fault when memory for
        # cvimg is dropped after returning from this function => create copy of
        # image data
        qimg = qimg.copy()

        #rospy.logdebug("  qpix = QPixmap.fromImage()")
        # Convert to QPixmap
        qpix = QPixmap.fromImage(qimg)

        #rospy.logdebug("  upscale")
        # Upscale, rotate, and downscale
        #qpix = qpix.scaled(640, 640, Qt.KeepAspectRatio)
        qpix = qpix.scaled(160, 160, Qt.KeepAspectRatio)
        angle = self.tab.vision_override.getRotation()
        #rospy.logdebug("  rotate")
        qpix = qpix.transformed(QTransform().rotate(-angle), Qt.SmoothTransformation)
        #rospy.logdebug("  downscale")
        qpix = qpix.scaled(80, 80, Qt.KeepAspectRatio)
        
        # Set image
        #rospy.logdebug("  setPixmap()")
        self.disp_img.setPixmap(qpix)

        #rospy.logdebug("  done")
