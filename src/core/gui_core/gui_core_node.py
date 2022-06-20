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

# ROS Imports
import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image

# custom modules
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark, Landmarks
from core.Implant import Implant
from core.srv import GUISettings, GUISettingsRequest
from core_window import CoreWindow
from widget_base import WidgetBase


class GUICoreNode(WidgetBase):

    # Initializer
    def __init__(self):

        # re-use WidgetBase functionality to pass state changes up from main main_window
        WidgetBase.__init__(self, None)
        
        rospy.init_node('gui_core_node', anonymous=False)
        self.cv_bridge = CvBridge()

        # ROS Services
        self.gui_settings_query = rospy.ServiceProxy('/core/gui_settings', GUISettings)

        App = QApplication(sys.argv)

        # Main GUI main_window
        self.main_window = CoreWindow(self)
        self.widget_children.append(self.main_window)    # WidgetBase

        self.implant = Implant()
        self.curr_img = np.ones((6, 10)) * 248

        # must wait for ROS service from Core in order to query initial settings
        rospy.loginfo("waiting for service: /core/gui_settings")
        rospy.wait_for_service('/core/gui_settings')

        # ROS Subscribers
        rospy.Subscriber("/feedback/visual", Image, self.visual_callback, queue_size=1)
        rospy.Subscriber("/d400/color/image_rect", Image, self.camera_callback, queue_size=1)
        rospy.Subscriber('/core/gui_landmarks', Landmarks, self.landmarks_callback, queue_size=1)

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
            rospy.ERROR("APP BROKE")
        
        # # End thread
        # print("End Thread")
        # stop_thread = True
        # t.join()
        # print("Done")


    # WidgetBase method
    def state_changed(self):
        # send new GUI values to core
        self.send_gui_settings_request()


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


    def visual_callback(self, msg):
        """
        Real-time display for all image data sent to visual feedback topic
        """
        self.curr_img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        self.main_window.experiment_tab.visual_visualization.setImg(self.curr_img)
        #self.main_window.settings_tab.visual_visualization.setImg(self.curr_img)     # TODO: remove?


    def camera_callback(self, msg):
        """
        Real-time display for camera input image with implant ROI overlay
        """
        
        img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")

        # resize image for small gui main_window
        height, width = img.shape[:2] // 2
        # set 32-bit aligned image size
        # both the image and each scan-line of data must be 32-bit aligned
        # https://stackoverflow.com/questions/47090256/qpixmap-fromimage-gives-segment-fault-on-image-converted-from-cvmat
        if height%4 != 0 or width%4 != 0:
            height = height//4*4
            width = width//4*4
        # resize image
        img = cv2.resize(img, (width, height), interpolation=cv2.INTER_NEAREST)    
        
        # draw implant ROI on image
        self.implant.draw_roi_on_image(img)

        # convert image to Qt data type
        qimg = QImage(img.data, img.shape[1], img.shape[0], QImage.Format_RGB888)
        # qimg shares memory with img which causes a seg fault when memory for
        # img is dropped upon returning from this function => create copy of
        # image data
        qimg = qimg.copy()
        qpixmap = QPixmap.fromImage(qimg)

        # show image on GUI
        self.main_window.experiment_tab.camera_view.image_label.setPixmap(qpixmap)


    def landmarks_callback(self, msg):

        self.main_window.experiment_tab.landmark_selector.set_landmarks(msg)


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

    #             self.main_window.experiment_tab.visual_visualization.setImg(grid)
    #             self.main_window.settings_tab.visual_visualization.setImg(grid)
                
    #             visual_msg = self.cv_bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
    #             self.visual_publisher.publish(visual_msg)
            
    #         # Set grid in experiment_tab visualizer
    #         # self.main_window.experiment_tab.visual_visualization.setImg(grid)

    #         # self.main_window.experiment_tab.visual_visualization.setImg(grid)
    #         # self.main_window.settings_tab.visual_visualization.setImg(grid)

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
    
