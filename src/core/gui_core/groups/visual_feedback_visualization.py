# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import numpy as np
import cv2

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image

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
        cvImg = np.zeros((6, 10))
        self.setImg(cvImg)
        
        # ROS Subscribers
        rospy.Subscriber("/feedback/visual", Image, self.visual_feedback_callback, queue_size=1)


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


    def visual_feedback_callback(self, msg):
        """
        Real-time display for all image data sent to visual feedback topic
        """
        self.curr_img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        self.setImg(self.curr_img)


    ### Setter functions
    # set image
    def setImg(self, cvImg):

        #rospy.logdebug("setImg()")
        #rospy.logdebug(f"  input image size {cvImg.shape[1]}x{cvImg.shape[0]}")

        # set 32-bit aligned image size
        # both the image and each scan-line of data must be 32-bit aligned
        # https://stackoverflow.com/questions/47090256/qpixmap-fromimage-gives-segment-fault-on-image-converted-from-cvmat
        height, width = cvImg.shape[:2]
        if width == 10 and height == 6:
            width = 20
            height = 12
        elif  width%4 != 0 or height%4 != 0:
            width = int(width//4*4)
            height = int(height//4*4)
        cvImg = cv2.resize(cvImg, (width, height), interpolation=cv2.INTER_NEAREST)
        #rospy.logdebug(f"  aligned image size {cvImg.shape[1]}x{cvImg.shape[0]}")

        # convert image data type if needed
        cvImg = np.require(cvImg.data, np.uint8, 'C')

        # Convert to QImage
        #
        # qimg shares memory with cvImg which causes a seg fault when memory for
        # cvImg is dropped after returning from this function => create copy of
        # image data
        #
        cvImg_copy = cvImg.copy()
        qimg = QImage(cvImg.data, cvImg.shape[1], cvImg.shape[0], cvImg.shape[1], QImage.Format_Grayscale8)
        #qimg = QImage(cvImg, cvImg.shape[1], cvImg.shape[0], cvImg.shape[1], QImage.Format_Grayscale8)
        #qimg = qimg.copy()

        #rospy.logdebug("  qpix = QPixmap.fromImage()")
        # Convert to QPixmap
        qpix = QPixmap.fromImage(qimg)

        #rospy.logdebug("  upscale")
        # Upscale, rotate, and downscale
        #qpix = qpix.scaled(640, 640, Qt.KeepAspectRatio)
        qpix = qpix.scaled(160, 160, Qt.KeepAspectRatio)
        angle = self.get_implant_rotation()
        #rospy.logdebug("  rotate")
        qpix = qpix.transformed(QTransform().rotate(-angle), Qt.SmoothTransformation)
        #rospy.logdebug("  downscale")
        #qpix = qpix.scaled(80, 80, Qt.KeepAspectRatio)
        
        # Set image
        #rospy.logdebug("  setPixmap()")
        self.disp_img.setPixmap(qpix)

        #rospy.logdebug("  done")
