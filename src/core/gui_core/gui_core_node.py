#!/usr/bin/env python

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# Python Imports
import sys
import threading
import numpy as np
import time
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
from core_window import CoreWindow
from sensor_window import SensorWindow
from widget_base import WidgetBase



class GUICoreNode(WidgetBase):

    # Initializer
    def __init__(self):

        # re-use WidgetBase functionality to pass state changes up from main main_window
        WidgetBase.__init__(self, None)
        
        rospy.init_node('gui_core_node', anonymous=False)
        self.cv_bridge = CvBridge()

        # state params
        self.implant = Implant()
        self.curr_img = np.ones((6, 10)) * 248
        self.implant_rotation = 0.0     # degrees
        self.gui_src_dir = os.path.dirname(os.path.realpath(__file__))

        # ROS Services
        self.gui_settings_query = rospy.ServiceProxy('/core/gui_settings', GUISettings)

        App = QApplication(sys.argv)

        # GUI Main Window
        self.main_window = CoreWindow(self)
        self.widget_children.append(self.main_window)    # WidgetBase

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
        #rospy.Subscriber("/rtabmap/rgbd_semantic_detection_msg", RGBDSemanticDetection, self.rgbds_callback, queue_size=1, buff_size=12*1024*1024)
        
        # initialize GUI with values from Core
        self.send_gui_settings_request(True)

        # # Launch thread
        # stop_thread = False
        # t = threading.Thread(target=self.thread, args =(lambda : stop_thread, ))
        # t.daemon = True
        # print("Start Thread")
        # t.start()

        # start the app 
        print("Starting Qt App")
        try:
            App.exec()
        except Exception:
            rospy.ERROR("GUI CORE QT APP BROKE")
        
        # # End thread
        # print("End Thread")
        # stop_thread = True
        # t.join()
        # print("Done")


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
        self.main_window.set_state(settings_response)


    def landmarks_callback(self, msg):
        self.main_window.experiment_tab.landmark_selector.set_landmarks(msg)


    def visual_feedback_callback(self, msg):
        """
        Callback for visual feedback
        """
        self.curr_img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        self.sensor_window.visual_feedback_visualization.setImg(self.curr_img)
        #self.main_window.experiment_tab.visual_feedback_visualization.setImg(self.curr_img)
        #self.main_window.settings_tab.visual_feedback_visualization.setImg(self.curr_img)     # TODO: remove?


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
        semantic_img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")

        # resize image for gui
        resize_factor = 0.5
        semantic_img = self.resize_for_qt(semantic_img, semantic_img.shape[0]*resize_factor, semantic_img.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI border on image
        self.implant.draw_roi_on_image(semantic_img)
        # convert image to Qt pixmap
        qpixmap = self.img_cv2_to_qt(semantic_img)
        # display pixmap
        self.sensor_window.set_semantic_pixmap(qpixmap)


    def rgbds_callback(self, msg):
        """
        Callback for consolidated {rgb, depth, semantic} image from navmap
        """
        #rospy.logdebug("rgbds_callback()")
        rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
        depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
        #semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")

        self.process_rgb_image(rgbImg)
        self.process_depth_image(depthImg)


    def process_rgb_image(self, rgbImg):
        # rgb
        # resize for gui
        resize_factor = 0.5
        rgbImg = self.resize_for_qt(rgbImg, rgbImg.shape[0]*resize_factor, rgbImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI border on image
        self.implant.draw_roi_on_image(rgbImg)
        # convert to Qt pixmap
        qpixmap = self.img_cv2_to_qt(rgbImg)
        # display pixmap
        self.sensor_window.set_rgb_pixmap(qpixmap)
        #self.main_window.experiment_tab.camera_view.image_label.setPixmap(qpixmap)


    def process_depth_image(self, depthImg):
        # depth
        # convert to grayscale
        max_depth_value = self.max_depth*1000
        depthImg = depthImg.copy()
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
        # convert to Qt pixmap
        qpixmap = self.img_cv2_to_qt(colorImg)
        #qpixmap = self.img_cv2_to_qt(grayImg, QImage.Format_Grayscale8)
        # display pixmap
        self.sensor_window.set_depth_pixmap(qpixmap)


    def resize_for_qt(self, img, height, width, interp=cv2.INTER_LINEAR):
        """
        Resize image while satisfying 32-bit alignment constraints for Qt
        """
        # resize image for small gui main_window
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


    def img_cv2_to_qt(self, img, qt_format=QImage.Format_RGB888):
        """
        Convert OpenCV/Numpy image format to Qt pixmap for display on Qt GUI
        """

        # convert image to Qt data type
        #
        # qimg shares memory with img which causes a seg fault if memory for
        # img is dropped upon returning from this function => create copy of
        # image data
        #
        img_copy = img.copy()
        qimg = QImage(img_copy.data, img.shape[1], img.shape[0], qt_format)
        #qimg = qimg.copy()

        qpixmap = QPixmap.fromImage(qimg)
        return qpixmap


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

    # def thread(self, stop):

    #     print("Thread Running")
    #     # Set initial rate
    #     r = 1.0 / 10.0

    #     # Loop
    #     while True:

    #         # Update frequency
    #         # r = 1.0 / self.main_window.gui.visual_control.getFrequency()
    #         #r = 1.0 / self.main_window.gui.visual_control.getFrequency()
            
    #         # Get grid from gui
    #         #grid = self.core_gui.getGrid()
            
    #         # if overriding visual feedback, get grid and publish
    #         if self.main_window.experiment_tab.visual_control.getOverride():
                
    #             grid = self.main_window.experiment_tab.getGrid()
    #             grid = np.copy(grid * int(8))  

    #             self.main_window.experiment_tab.visual_feedback_visualization.setImg(grid)
    #             self.main_window.settings_tab.visual_feedback_visualization.setImg(grid)
                
    #             visual_msg = self.cv_bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
    #             self.visual_publisher.publish(visual_msg)
            
    #         # Set grid in experiment_tab visualizer
    #         # self.main_window.experiment_tab.visual_feedback_visualization.setImg(grid)

    #         # self.main_window.experiment_tab.visual_feedback_visualization.setImg(grid)
    #         # self.main_window.settings_tab.visual_feedback_visualization.setImg(grid)

    #         # Confirm grid was received
    #         # self.main_window.experiment_tab.confirmGotGrid()
    #         #self.experiment_tab.confirmGotGrid()

    #         # Sleep
    #         time.sleep(r)

    #         # End loop if stop function is called
    #         if stop(): 
    #             print("STOP FUNCTION CALLED!")
    #             break

    #     print("Exiting Thread")


# Main function
if __name__ == '__main__':
    
    sys._excepthook = sys.excepthook 
    def exception_hook(exctype, value, traceback):
            print(exctype, value, traceback)
            sys._excepthook(exctype, value, traceback) 
            sys.exit(1) 
    sys.excepthook = exception_hook

    gui = GUICoreNode()
    
