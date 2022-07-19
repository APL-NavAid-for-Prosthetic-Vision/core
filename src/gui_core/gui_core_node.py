#!/usr/bin/env python

# pyqt modules
from csv import list_dialects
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
from core.srv import GUISettings, GUISettingsRequest, TactorIndexFunctions, TactorIndexFunctionsRequest
from haptic_device.msg import HapticActuationState
from main_window import MainWindow
from sensor_window import SensorWindow
from debug_window import DebugWindow
from widget_base import WidgetBase

# # this doesn't seem to work:
# # close application on Ctrl+C
# import signal
# signal.signal(signal.SIGINT, signal.SIG_DFL)


class GUICoreNode(WidgetBase, QObject):

    # Qt Signals
    # these must exist before QObject constructor is called, therefore make these class variables
    haptic_feedback_signal = pyqtSignal(list)
    visual_feedback_image_signal = pyqtSignal(QImage)
    rgb_image_signal = pyqtSignal(QImage)
    depth_image_signal = pyqtSignal(QImage)
    semantic_image_signal = pyqtSignal(QImage)
    debug_depth_image_signal = pyqtSignal(QImage)
    debug_obstacle_image1_signal = pyqtSignal(QImage)
    

    # Initializer
    def __init__(self):

        # re-use WidgetBase functionality to pass state changes up from main main_window
        WidgetBase.__init__(self, None)
        QObject.__init__(self)

        # state params
        self.implant = Implant()
        self.implant_rotation = 0.0  # degrees
        self.max_depth = 8  # meters
        self.gui_src_dir = os.path.dirname(os.path.realpath(__file__))
        
        # Connect Qt Signals
        self.visual_feedback_image_signal.connect(self.visual_feedback_image_slot)
        self.rgb_image_signal.connect(self.rgb_image_slot)
        self.depth_image_signal.connect(self.depth_image_slot)        
        self.semantic_image_signal.connect(self.semantic_image_slot)
        self.haptic_feedback_signal.connect(self.haptic_feedback_slot)
        self.debug_depth_image_signal.connect(self.debug_depth_image_slot)
        self.debug_obstacle_image1_signal.connect(self.debug_obstacle_image1_slot)

        # GUI Components
        self.main_window = MainWindow(self)
        self.sensor_window = SensorWindow(self, self.debug_checkbox_callback)
        self.debug_window = DebugWindow(self, self.debug_window_close_event_callback)
        # WidgetBase children
        self.widget_children.append(self.main_window)
        self.widget_children.append(self.sensor_window)
        self.widget_children.append(self.debug_window)

        # ROS node
        rospy.init_node('gui_core_node', anonymous=False)
        self.cv_bridge = CvBridge()

        # ROS Services
        self.gui_settings_query = rospy.ServiceProxy('/core/gui_settings', GUISettings)
        self.tactor_index_functions_query = rospy.ServiceProxy('/core/tactor_index_functions', TactorIndexFunctions)
        # wait for ROS service in order to query for initial settings
        rospy.loginfo("waiting for service: /core/gui_settings, /core/tactor_index_functions")
        rospy.wait_for_service('/core/gui_settings')
        rospy.wait_for_service('/core/tactor_index_functions')

        # ROS Subscribers
        rospy.Subscriber('/core/gui_landmarks', Landmarks, self.landmarks_callback, queue_size=1)
        rospy.Subscriber("/haptic_device/haptic_actuation_state", HapticActuationState, self.haptic_callback, queue_size=1)
        rospy.Subscriber("/feedback/visual", Image, self.visual_feedback_callback, queue_size=1)
        rospy.Subscriber("/d400/color/image_rect", Image, self.rgb_callback, queue_size=1, buff_size=1024*1024)
        rospy.Subscriber("/d400/depth/image_rect_raw", Image, self.depth_callback, queue_size=1, buff_size=1024*1024)
        rospy.Subscriber("/rtabmap/semantic/image_mask", Image, self.semantic_callback, queue_size=1, buff_size=4*1024*1024)
        #rospy.Subscriber("/rtabmap/rgbd_semantic_detection_msg", RGBDSemanticDetection, self.rgbds_callback, queue_size=1, buff_size=12*1024*1024)

        # Debug Subscribers
        self.subDebugObstacleImage1 = None      # dynamically subscribed
        self.subDebug_ActiveSubscribers = []     # list of currently active subscribers

        # initialize GUI with values from Core
        #  do this last so that all needed variables have been created
        self.send_gui_settings_request(True)
        self.send_tactor_index_functions_request()


    def debug_unsubscribe(self):
        """
        Unsubscribe from all active debug topics
        """
        for sub in self.subDebug_ActiveSubscribers:
            sub.unregister()
        self.subDebug_ActiveSubscribers = []


    def debug_subscribe(self):
        """
        Subscribe to debug topics for the current mode
        """

        # first unsubscribe any current topics
        self.debug_unsubscribe()

        # only subscribe if debug window is active
        if self.get_debug_window_enabled():

            # Obstacle Mode
            if self.get_debug_mode() == 'Obstacle':
                self.debug_subscribe_obstacle_mode()


    def debug_subscribe_obstacle_mode(self):
        """
        Subscribe to debug topics for obstacle mode
        """
        self.subDebugObstacleImage1 = rospy.Subscriber("/core_debug/obstacle_image1", Image, self.debug_obstacle_image1_callback, queue_size=1, buff_size=4*1024*1024)
        self.subDebug_ActiveSubscribers.append(self.subDebugObstacleImage1)



    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot(list)
    def haptic_feedback_slot(self, actuatorIntensities):
        # display image on GUI
        self.sensor_window.set_haptic_state(actuatorIntensities)

    @pyqtSlot(QImage)
    def visual_feedback_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_window.set_visual_feedback_image(img)

    @pyqtSlot(QImage)
    def rgb_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_window.set_rgb_image(img)

    @pyqtSlot(QImage)
    def depth_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_window.set_depth_image(img)

    @pyqtSlot(QImage)
    def semantic_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_window.set_semantic_image(img)

    @pyqtSlot(QImage)
    def debug_depth_image_slot(self, img: QImage):
        # display image on GUI
        self.debug_window.set_debug_depth_image(img)

    @pyqtSlot(QImage)
    def debug_obstacle_image1_slot(self, img: QImage):
        # display image on GUI
        self.debug_window.set_debug_obstacle_image1(img)


    #---------------------
    # WidgetBase methods
    #---------------------

    def state_changed(self):
        # send new GUI values to core
        self.send_gui_settings_request()


    def set_state(self, settings: GUISettingsRequest):

        # check for unscribing debug before propagating changes to child widgets
        # since we need to compare modes with the current child value to see
        # if there is a mode change
        mode_change = False
        if self.debug_window.get_debug_mode() != settings.visual_mode:
            mode_change = True
                                
        # propagate update to child widgets
        WidgetBase.set_state(self, settings)

        # update self
        self.max_depth = settings.visual_max_depth

        if mode_change:
            self.debug_subscribe()  # subscribe to debug topics for the new mode


    def set_implant_rotation(self, implant_rotation):
        self.implant_rotation = implant_rotation

    def get_implant_rotation(self):
        return self.implant_rotation

    def get_gui_src_dir(self):
        return self.gui_src_dir


    #---------------------------
    # GUI Control and Callbacks
    #---------------------------

    def get_debug_window_enabled(self):
        """
        Return true if GUI debug window is enabled
        """
        return self.sensor_window.get_debug_window_enabled()


    def get_debug_mode(self):
        """
        Return true if GUI debug window is enabled
        """
        return self.debug_window.get_debug_mode()


    def debug_window_close_event_callback(self):
        # uncheck debug checkbox when debug window is closed
        self.sensor_window.clear_show_debug_checkbox()


    def debug_checkbox_callback(self, debug_checked):

        # enable/disable debug window
        if debug_checked:
            # show debug window
            self.debug_window.show()
            # subscribe to debug topics
            self.debug_subscribe()
        else:
            # close debug window
            self.debug_window.hide()
            # unsubscribe from debug topics
            self.debug_unsubscribe()


    #---------------------
    # ROS Services
    #---------------------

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
            print("GUISettings service call failed: %s"%e)
            return

        # update GUI settings with response from Core
        self.set_state(settings_response)


    def send_tactor_index_functions_request(self):

        request = TactorIndexFunctionsRequest()
        try:
            resp = self.tactor_index_functions_query(request)
        except rospy.ServiceException as e:
            print("TactorIndexFunctions service call failed: %s" % e)
            return

        # update GUI with query response
        tactor_functional_indexes = {}
        for i,key in enumerate(resp.tactor_index_functions):
            if key != 'reserved':
                tactor_functional_indexes[key] = i

        self.sensor_window.set_tactor_functional_indexes(tactor_functional_indexes)


    #---------------------
    # ROS Callbacks
    #---------------------

    def landmarks_callback(self, msg):

        #
        # NOTE: This callback modifies the GUI directly from the callback thread
        #       rather than using a slot to modify the GUI from the GUI Main thread.
        #       As a result, this could occasionally crash the Qt GUI. However, this
        #       is a low-rate callback that in testing seems to be sufficiently stable
        #       for practical use. The reason for modifying the GUI directly
        #       from this thread is that using a slot would require defining a 
        #       complicated custom data type to hold the landmark message which
        #       would take some time to implement.
        #
        self.main_window.experiment_tab.landmark_selector.set_landmarks(msg)

    
    def haptic_callback(self, msg: HapticActuationState):
        """
        Callback for haptic actuation state
        """
        if len(msg.intensities) != 8:
            rospy.logerr("expected 8-element intensities array for HapticActuationState message")
            return
        
        # list of uint8 seems to not work for Qt signal, so convert elements to integers 
        #self.haptic_feedback_signal.emit(msg.intensities)
        intensities = []
        for intensity in msg.intensities:
            intensities.append(intensity)
        self.haptic_feedback_signal.emit(intensities)
        

    def visual_feedback_callback(self, msg):
        """
        Callback for visual feedback
        """
        img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        self.process_visual_feedback_image(img)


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

        # Debug
        if self.get_debug_window_enabled():
            self.process_debug_depth_image(depthImg)


    def semantic_callback(self, msg):
        """
        Callback for semantic image from navmap
        """
        semanticImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        self.process_semantic_image(semanticImg)


    def rgbds_callback(self, msg):
        """
        Callback for consolidated {rgb, depth, semantic} image from navmap

            NOTE: for each type of data either this callback or the callback directly 
                  from the sensor should be used, but not both
        """
        rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
        depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
        #semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")

        self.process_rgb_image(rgbImg)
        self.process_depth_image(depthImg)


    def debug_obstacle_image1_callback(self, msg):
        """
        Callback for debug obstacle image 1
        """
        # # check that we are in Obstacle debug mode
        # if self.debug_window.get_debug_mode() == "Obstacle":

        # process debug image
        img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        self.process_debug_obstacle_image1(img)


    #---------------------
    # Processing Methods
    #---------------------

    def process_visual_feedback_image(self, img):

        # resize for qt        
        # Qt images must have 32-bit alignments
        #  => must resize 10x6 to 20x12 for display on Qt window
        height, width = img.shape[:2]
        if width == 10 and height == 6:
            width = 20
            height = 12
        img = self.resize_for_qt(img, height, width, cv2.INTER_NEAREST)

        # convert image data type if needed
        img = np.require(img.data, np.uint8, 'C')

        # convert to Qt image type
        qImg = QImage(img.data, img.shape[1], img.shape[0], QImage.Format_Grayscale8)
        #qImg = QImage(img.data, img.shape[1], img.shape[0], img.shape[1], QImage.Format_Grayscale8)
        # send image to GUI event loop
        self.visual_feedback_image_signal.emit(qImg)        


    def process_rgb_image(self, rgbImg):
        # resize for qt
        resize_factor = 0.5
        rgbImg = self.resize_for_qt(rgbImg, rgbImg.shape[0]*resize_factor, rgbImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI border on image
        self.implant.draw_roi_on_image(rgbImg)

        # convert to Qt image type
        qImg = QImage(rgbImg.data, rgbImg.shape[1], rgbImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.rgb_image_signal.emit(qImg)


    def process_depth_image(self, depthImg):

        img = depthImg.copy()
        # convert to grayscale
        max_depth_value = self.max_depth*1000
        img[img > max_depth_value] = 0
        zero_idx = np.where(img == 0)
        grayImg = (255 - (img/max_depth_value)*255).astype(np.uint8)
        grayImg[zero_idx] = 0 
        # convert to color
        colorImg = np.stack((grayImg,)*3, axis=-1)
        # resize for qt
        resize_factor = 0.5
        colorImg = self.resize_for_qt(colorImg, colorImg.shape[0]*resize_factor, colorImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI on image
        self.implant.draw_roi_on_image(colorImg)

        # convert to Qt image type
        qImg = QImage(colorImg.data, colorImg.shape[1], colorImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.depth_image_signal.emit(qImg)


    def process_semantic_image(self, semanticImg):
        # resize image for qt
        resize_factor = 0.5
        semanticImg = self.resize_for_qt(semanticImg, semanticImg.shape[0]*resize_factor, semanticImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI border on image
        self.implant.draw_roi_on_image(semanticImg)

        # convert to Qt image type
        qImg = QImage(semanticImg.data, semanticImg.shape[1], semanticImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.semantic_image_signal.emit(qImg)


    def process_debug_depth_image(self, depthImg):
    
        img = depthImg.copy()
        # convert to grayscale
        max_depth_value = self.debug_window.get_debug_max_depth()*1000
        img[img > max_depth_value] = 0
        zero_idx = np.where(img == 0)
        grayImg = (255 - (img/max_depth_value)*255).astype(np.uint8)
        grayImg[zero_idx] = 0 
        # convert to color
        colorImg = np.stack((grayImg,)*3, axis=-1)
        # resize for qt
        resize_factor = 0.5
        colorImg = self.resize_for_qt(colorImg, colorImg.shape[0]*resize_factor, colorImg.shape[1]*resize_factor, cv2.INTER_NEAREST)
        # draw implant ROI on image
        self.implant.draw_roi_on_image(colorImg)

        # convert to Qt image type
        qImg = QImage(colorImg.data, colorImg.shape[1], colorImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.debug_depth_image_signal.emit(qImg)


    def process_debug_obstacle_image1(self, img):

        # resize for qt        
        resize_factor = 1.0 #0.5
        img = self.resize_for_qt(img, img.shape[0]*resize_factor, img.shape[1]*resize_factor, cv2.INTER_NEAREST)

        # convert image data type if needed
        img = np.require(img.data, np.uint8, 'C')

        # convert to Qt image type
        qImg = QImage(img.data, img.shape[1], img.shape[0], QImage.Format_Grayscale8)

        # send image to GUI event loop
        self.debug_obstacle_image1_signal.emit(qImg)

        # cv2.imshow("debug", img)
        # cv2.waitKey(1)


    def resize_for_qt(self, img, height, width, interp=cv2.INTER_LINEAR):
        """
        Resize image while satisfying 32-bit alignment constraints for Qt
        """
        # set 32-bit aligned image size
        # both the image and each scan-line of data must be 32-bit aligned
        # https://stackoverflow.com/questions/47090256/qpixmap-fromimage-gives-segment-fault-on-image-converted-from-cvmat
        if height%4 != 0 or width%4 != 0:
            height = int(height//4*4)
            width = int(width//4*4)
        if img.shape[0] != height or img.shape[1] != width:
            # resize image
            img = cv2.resize(img, (int(width), int(height)), interpolation=interp)
        return img


# Main function
if __name__ == '__main__':
    
    # print exceptions to screen
    sys._excepthook = sys.excepthook 
    def exception_hook(exctype, value, traceback):
            print(exctype, value, traceback)
            sys._excepthook(exctype, value, traceback) 
            sys.exit(1) 
    sys.excepthook = exception_hook

    # Qt Application
    App = QApplication(sys.argv)

    gui = GUICoreNode()
    
    # start the Qt App 
    rospy.logwarn("Starting Qt App")
    try:
        App.exec()
    except Exception:
        rospy.logerr("GUI CORE QT APP BROKE")
    
    rospy.logwarn("Exiting Qt App")
