#!/usr/bin/env python

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# Python Imports
import sys
import numpy as np
import cv2
import os

# ROS Imports
import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image


# custom modules
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark, Landmarks, RGBDSemanticDetection
from core.Implant import Implant
from core.srv import GUISettings, GUISettingsRequest
from core.msg import HapticActuationState
from core_window import CoreWindow
from sensor_window import SensorWindow
from widget_base import WidgetBase



class GUICoreNode(WidgetBase):

    # Initializer
    def __init__(self):

        # re-use WidgetBase functionality to pass state changes up from main control_window
        WidgetBase.__init__(self, None)
        
        rospy.init_node('gui_core_node', anonymous=False)
        self.cv_bridge = CvBridge()

        # state params
        self.implant = Implant()
        self.implant_rotation = 0.0     # degrees
        self.gui_src_dir = os.path.dirname(os.path.realpath(__file__))

        # ROS Services
        self.gui_settings_query = rospy.ServiceProxy('/core/gui_settings', GUISettings)

        App = QApplication(sys.argv)

        # GUI Main Window
        self.control_window = CoreWindow(self)
        self.widget_children.append(self.control_window)    # WidgetBase

        # Sensor Main Window
        self.sensor_window = SensorWindow(self)
        self.max_depth = 8  # meters

        # must wait for ROS service from Core in order to query initial settings
        rospy.loginfo("waiting for service: /core/gui_settings")
        rospy.wait_for_service('/core/gui_settings')

        # ROS Subscribers
        rospy.Subscriber("/feedback/visual", Image, self.visual_feedback_callback, queue_size=1)
        rospy.Subscriber('/core/gui_landmarks', Landmarks, self.landmarks_callback, queue_size=1)
        rospy.Subscriber("/d400/color/image_rect", Image, self.rgb_callback, queue_size=1, buff_size=1024*1024)
        rospy.Subscriber("/d400/depth/image_rect_raw", Image, self.depth_callback, queue_size=1, buff_size=1024*1024)
        rospy.Subscriber("/rtabmap/semantic/image_mask", Image, self.semantic_callback, queue_size=1, buff_size=4*1024*1024)
        rospy.Subscriber("/core/haptic_actuation_state", HapticActuationState, self.haptic_callback, queue_size=50)
        #rospy.Subscriber("/rtabmap/rgbd_semantic_detection_msg", RGBDSemanticDetection, self.rgbds_callback, queue_size=1, buff_size=12*1024*1024)
        
        # initialize GUI with values from Core
        self.send_gui_settings_request(True)

        # start the app 
        print("Starting Qt App")
        try:
            App.exec()
        except Exception:
            rospy.ERROR("GUI CORE QT APP BROKE")


    def send_gui_settings_request(self, request_settings=False):
        """
        Send a service call to core to either get or set the settings
        values in core that are controlled by the GUI

        Parameters:
            request_settings    False: set the settings in Core to match the current GUI values
                                True:  get the current settings from Core
        """

        if request_settings:
            settings_request = GUISettingsRequest(request_settings=request_settings)
        else:
            settings_request = self.get_state(GUISettingsRequest())

        try:
            settings_response = self.gui_settings_query(settings_request)
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return

        # update GUI settings with response from Core
        self.control_window.set_state(settings_response)


    def landmarks_callback(self, msg):
        self.control_window.experiment_tab.landmark_selector.set_landmarks(msg)


    def visual_feedback_callback(self, msg):
        """
        Callback for visual feedback
        """
        img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        self.sensor_window.set_visual_feedback_image(img)


    def rgb_callback(self, msg):
        """
        Callback for rgb image from camera
        """
        rgbImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        self.process_rgb_image(rgbImg)


    def depth_callback(self, msg):
        """
        Callback for depth image from camera
        """
        depthImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        self.process_depth_image(depthImg)


    def semantic_callback(self, msg):
        """
        Callback for semantic image from navmap
        """
        #rospy.logdebug("semantic_callback()")
        semanticImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        self.process_semantic_image(semanticImg)

    
    def haptic_callback(self, msg: HapticActuationState):
        """
        Callback for haptic actuation state
        """
        if len(msg.intensities) != 8:
            rospy.logerr("expected 8-element intensities array for HapticActuationState message")
            return
        self.sensor_window.set_haptic_state(msg.intensities)


    def rgbds_callback(self, msg):
        """
        Callback for consolidated {rgb, depth, semantic} image from navmap

            NOTE: for each type of data either this callback or the callback directly 
                  from the sensor should be used, but not both
        """
        #rospy.logdebug("rgbds_callback()")
        rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
        depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
        #semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")

        self.process_rgb_image(rgbImg)
        self.process_depth_image(depthImg)


    def process_rgb_image(self, rgbImg):
        # resize for gui
        resize_factor = 0.5
        rgbImg = self.resize_for_qt(rgbImg, rgbImg.shape[0]*resize_factor, rgbImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI border on image
        self.implant.draw_roi_on_image(rgbImg)
        # display pixmap
        self.sensor_window.set_rgb_image(rgbImg)


    def process_depth_image(self, depthImg):
        depthImg = depthImg.copy()
        # convert to grayscale
        max_depth_value = self.max_depth*1000
        depthImg[depthImg > max_depth_value] = 0
        zero_idx = np.where(depthImg == 0)
        grayImg = (255 - (depthImg/max_depth_value)*255).astype(np.uint8)
        grayImg[zero_idx] = 0 
        # convert to color
        colorImg = np.stack((grayImg,)*3, axis=-1)
        # resize for gui
        resize_factor = 0.5
        colorImg = self.resize_for_qt(colorImg, colorImg.shape[0]*resize_factor, colorImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI on image
        self.implant.draw_roi_on_image(colorImg)
        # display iamge
        self.sensor_window.set_depth_image(colorImg)


    def process_semantic_image(self, semanticImg):
        # resize image for gui
        resize_factor = 0.5
        semanticImg = self.resize_for_qt(semanticImg, semanticImg.shape[0]*resize_factor, semanticImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI border on image
        self.implant.draw_roi_on_image(semanticImg)
        # display image
        self.sensor_window.set_semantic_image(semanticImg)


    def resize_for_qt(self, img, height, width, interp=cv2.INTER_LINEAR):
        """
        Resize image while satisfying 32-bit alignment constraints for Qt
        """
        # resize image for small gui control_window
        shrink_factor = 2.0
        height = int(img.shape[0] / shrink_factor)
        width = int(img.shape[1] / shrink_factor)
        # set 32-bit aligned image size
        # both the image and each scan-line of data must be 32-bit aligned
        # https://stackoverflow.com/questions/47090256/qpixmap-fromimage-gives-segment-fault-on-image-converted-from-cvmat
        if height%4 != 0 or width%4 != 0:
            height = int(height//4*4)
            width = int(width//4*4)
        if img.shape[0] != height or img.shape[1] != width:
            # resize image
            img = cv2.resize(img, (width, height), interpolation=interp)
        return img


    #---------------------
    # WidgetBase methods
    #---------------------

    def state_changed(self):
        # send new GUI values to core
        self.send_gui_settings_request()

    def set_implant_rotation(self, implant_rotation):
        self.implant_rotation = implant_rotation

    def get_implant_rotation(self):
        return self.implant_rotation

    def get_gui_src_dir(self):
        return self.gui_src_dir


# Main function
if __name__ == '__main__':
    
    sys._excepthook = sys.excepthook 
    def exception_hook(exctype, value, traceback):
            print(exctype, value, traceback)
            sys._excepthook(exctype, value, traceback) 
            sys.exit(1) 
    sys.excepthook = exception_hook

    gui = GUICoreNode()
    
