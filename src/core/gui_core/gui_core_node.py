#!/usr/bin/env python

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# Python Imports
import sys
import os
import threading
import numpy as np
import time

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
from std_msgs.msg import Int32

# custom modules
from core.Implant import Implant
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark, Landmarks
from core.msg import ListLandmarks

# custom gui modules
from core.gui_core.core_window import CoreWindow



class GUI:

    # Initializer
    def __init__(self):

        self.cv_bridge = CvBridge()
        rospy.init_node('gui_core_node', anonymous=False)
        
        self.implant = Implant()

        #update period in seconds
        self.current_time = time.time()
        self.landmarks_update_period = 0.5 

        #must wait for service in order to get initial settings request
        rospy.wait_for_service('/core/update_settings')
        
        # Q Application
        App = QApplication(sys.argv) 

        # create the instance of our Window 
        self.window = CoreWindow(self)

        # self.core_gui = CoreGUI()
        self.curr_img = np.ones((6, 10)) * 248

        #if feedback is not overriden, this updates the stim vis
        rospy.Subscriber("/feedback/visual", Image, self.vis_callback)

        #subscriber for camera window
        rospy.Subscriber("/d400/color/image_rect", Image, self.image_rect_callback)

        # ROS Publishers
        self.visual_publisher = rospy.Publisher("/feedback/visual", Image, queue_size=1)
        self.list_landmarks_publisher = rospy.Publisher("/landmark_node/list_landmarks", ListLandmarks, queue_size=1)
        
        #ros subscribers
        self.sub_landmarks = rospy.Subscriber('/core/landmarks', Landmarks, self.window.experiment_tab.landmark_win.callback_landmarks, queue_size=1)
        
        # Launch thread
        stop_thread = False
        t = threading.Thread(target=self.thread, args =(lambda : stop_thread, ))
        t.daemon = True
        print("Start Thread")
        t.start()

        # start the app 
        print("Start App")
        try:
            App.exec()
        except Exception:
            print("APP BROKE")
       
        
        # End thread
        print("End Thread")
        stop_thread = True
        t.join()
        print("Done")


    def thread(self, stop):
        print("Thread Running")
        # Set initial rate
        r = 1.0 / 10.0

        # Loop
        while True:

            # Update frequency
            # r = 1.0 / self.window.gui.stim_cont.getFrequency()
            #r = 1.0 / self.window.gui.stim_cont.getFrequency()
            
            # Get grid from gui
            #grid = self.core_gui.getGrid()
            
           #if overriding visual feedback, get grid and publish
            if self.window.experiment_tab.stim_cont.getOverride():
                
                grid = self.window.experiment_tab.getGrid() 
                
                grid = np.copy(grid * int(8))  

                self.window.experiment_tab.stim_vis.setImg(grid)
                self.window.settings_tab.stim_vis.setImg(grid)
                
                visual_msg = self.cv_bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
                self.visual_publisher.publish(visual_msg)

            
            # Set grid in experiment_tab visualizer
            # self.window.experiment_tab.stim_vis.setImg(grid)

            # self.window.experiment_tab.stim_vis.setImg(grid)
            # self.window.settings_tab.stim_vis.setImg(grid)

            # Confirm grid was received
            # self.window.experiment_tab.confirmGotGrid()
            #self.experiment_tab.confirmGotGrid()

            # Sleep
            time.sleep(r)

            # End loop if stop function is called
            if stop(): 
                print("STOP FUNCTION CALLED!")
                break
        print("Exiting Thread")

    #update stim vis to sync with actuation grid
    def vis_callback(self, msg):
        
        if not self.window.experiment_tab.stim_cont.getOverride():
            self.curr_img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
            self.window.experiment_tab.stim_vis.setImg(self.curr_img)
            self.window.settings_tab.stim_vis.setImg(self.curr_img)
            
    #sending empty listlandmarks message for audio
    def list_landmarks(self):
        self.list_landmarks_publisher.publish(ListLandmarks())


    #callback to display d455 image in gui
    def image_rect_callback(self, msg):
        
        img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")

        # resize image to keep gui window small
        dim = (int(img.shape[1] / 2), int(img.shape[0] / 2))
        img = cv2.resize(img, dim, interpolation=cv2.INTER_NEAREST)
        
        # draw implant ROI on image
        self.implant.draw_roi_on_image(img)

        # convert image to Qt data type
        qImage = QImage(img.data, img.shape[1], img.shape[0], QImage.Format_RGB888)
        qpixmap = QPixmap.fromImage(qImage)
        self.window.experiment_tab.camera_view.image_label.setPixmap(qpixmap)


    # #callback to display d455 image in gui
    # def image_rect_callback(self, msg):
    #     img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
    #     visual_horiz_fov = self.user_cfg['implant']['fov_w']
    #     visual_vert_fov = self.user_cfg['implant']['fov_h']

    #     dim = (int(img.shape[1] / 2), int(img.shape[0] / 2))
    #     img = cv2.resize(img, dim, interpolation=cv2.INTER_NEAREST)
        
    #     img_width = img.shape[1]
    #     img_height = img.shape[0]

    #     aspect_ratio = img_width/img_height
    #     img_horiz_fov = 90.0
    #     img_vert_fov = img_horiz_fov/aspect_ratio

    #     rect_horiz_scaler = visual_horiz_fov/img_horiz_fov
    #     rect_vert_scaler = visual_vert_fov/img_vert_fov

    #     rect_width = rect_horiz_scaler * img_width
    #     rect_height = rect_vert_scaler * img_height

    #     xmin = int((img_width - rect_width) / 2)
    #     xmax = int(xmin + rect_width)
    #     ymin = int((img_height - rect_height) / 2)
    #     ymax = int(ymin + rect_height)

    #     img = cv2.rectangle(img, (xmin, ymin), (xmax, ymax), (255, 30, 0), 1)
    #     qImage = QImage(img.data, img.shape[1], img.shape[0], QImage.Format_RGB888)
    #     qpixmap = QPixmap.fromImage(qImage)
    #     self.window.experiment_tab.camera_view.image_label.setPixmap(qpixmap)


# Main function
if __name__ == '__main__':
    
    sys._excepthook = sys.excepthook 
    def exception_hook(exctype, value, traceback):
            print(exctype, value, traceback)
            sys._excepthook(exctype, value, traceback) 
            sys.exit(1) 
    sys.excepthook = exception_hook

    gui = GUI()
    
