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
import math
import yaml

# ROS Imports
import rospy
from cv_bridge import CvBridge
from std_msgs.msg import Empty
from sensor_msgs.msg import Image, CompressedImage

# custom modules
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark, Landmarks, RGBDSemanticDetection, ObstaclesLocalMap
from core.srv import GUISettings, GUISettingsRequest, GUISettingsResponse, TactorIndexFunctions, TactorIndexFunctionsRequest
from core.StimROI import StimROI
from haptic_device.msg import HapticActuationState
from main_window import MainWindow
from debug_window import DebugWindow
from groups.sensor_display import SensorDisplay
from widget_base import WidgetBase

# # this doesn't seem to work:
# # close application on Ctrl+C
# import signal
# signal.signal(signal.SIGINT, signal.SIG_DFL)


class CoreGuiNode(WidgetBase, QObject):

    # Qt signals must be defined as class variables
    haptic_feedback_signal = pyqtSignal(list)
    haptic_fault_signal = pyqtSignal()
    vision_feedback_image_signal = pyqtSignal(QImage)
    local_obstacle_map_image_signal = pyqtSignal(QImage)
    rgb_image_signal = pyqtSignal(QImage)
    depth_image_signal = pyqtSignal(QImage)
    semantic_image_signal = pyqtSignal(QImage)
    debug_image1_signal = pyqtSignal(QImage)
    

    # Initializer
    def __init__(self):
        # re-use WidgetBase functionality to pass state changes up from main main_window
        WidgetBase.__init__(self, None)
        QObject.__init__(self)
        
        # state params
        rospy.init_node('core_gui_node', anonymous=False)
        self.stimROI = StimROI()
        self.min_display_depth = 1  # meters
        self.max_display_depth = 5  # meters
        self.gui_src_dir = os.path.dirname(os.path.realpath(__file__))
        
        # Connect Qt Signals
        self.haptic_feedback_signal.connect(self.haptic_feedback_slot)
        self.haptic_fault_signal.connect(self.haptic_fault_slot)
        self.vision_feedback_image_signal.connect(self.vision_feedback_image_slot)
        self.local_obstacle_map_image_signal.connect(self.local_obstacle_map_image_slot)
        self.rgb_image_signal.connect(self.rgb_image_slot)
        self.depth_image_signal.connect(self.depth_image_slot)        
        self.semantic_image_signal.connect(self.semantic_image_slot)
        self.debug_image1_signal.connect(self.debug_image1_slot)
        
        # Main Window
        # create the sensor display group outside the main window so that 
        # the sensor display methods can be accessed directly from here in the node
        self.sensor_display = SensorDisplay(self)
        self.main_window = MainWindow(self, self.sensor_display)

        # widget base children
        self.widget_children.append(self.main_window)

        # Debug Image Window
        self.debug_window = DebugWindow(self, self.debug_window_close_event_callback)

        # ROS node
        self.cv_bridge = CvBridge()

        # ROS Services
        self.gui_settings_query = rospy.ServiceProxy('/core/gui_settings', GUISettings)
        self.tactor_index_functions_query = rospy.ServiceProxy('/core/indexed_tactor_functions', TactorIndexFunctions)

        # wait for ROS service in order to query for initial settings
        rospy.loginfo("waiting for service: /core/gui_settings, /core/indexed_tactor_functions")
        rospy.wait_for_service('/core/gui_settings')
        rospy.wait_for_service('/core/indexed_tactor_functions')
        # initialize GUI with values from Core
        self.initialize_gui_from_core()
        self.send_tactor_index_functions_request()

        # ROS Subscribers
        rospy.Subscriber("/core/set_gui_settings", GUISettingsResponse, self.set_gui_settings_callback, queue_size=1)
        rospy.Subscriber("/haptic_device/haptic_actuation_state", HapticActuationState, self.haptic_actuation_callback, queue_size=1)
        rospy.Subscriber("/haptic_device/haptic_fault", Empty, self.haptic_fault_callback, queue_size=1)
        rospy.Subscriber("/core/local_obstacle_map_image", CompressedImage, self.local_obstacle_map_image_callback, queue_size=1, buff_size=4*1024*1024)
        rospy.Subscriber("/feedback/vision", Image, self.vision_feedback_callback, queue_size=1, buff_size=4*1024*1024)
        #rospy.Subscriber("/vis/feedback/vision", Image, self.vision_feedback_callback, queue_size=1, buff_size=4*1024*1024)
        rospy.Subscriber("/vis/d400/color/image_rect", CompressedImage, self.rgb_callback, queue_size=1, buff_size=2*1024*1024)
        rospy.Subscriber("/vis/d400/depth/image_rect_raw", CompressedImage, self.depth_callback, queue_size=1, buff_size=2*1024*1024)
        rospy.Subscriber("/vis/rtabmap/semantic/image_mask", CompressedImage, self.semantic_callback, queue_size=1, buff_size=4*1024*1024)
        rospy.Subscriber("/vis/core/debug_image1", Image, self.debug_image1_callback, queue_size=1, buff_size=4*1024*1024)

        
    def initialize_gui_from_core(self):
        """
        This function retrieves the current settings from core without changing
        any settings
        """

        # build settings request message to get current settings from core
        settings_request = GUISettingsRequest(request_settings=True)

        # send message to core
        self.send_gui_settings_request(settings_request)


    def send_gui_settings_request(self, settings_request: GUISettingsRequest):
        """
        Send a service call to core to either get or set the settings
        values in core that are controlled by the GUI

        Parameters:
            request_settings    True:  send message to get settings from Core
                                False: send message to set settings in Core to match the GUI values    
        """
        rospy.logdebug("send_gui_settings_request()")
        
        try:
            # send message to core
            resp = self.gui_settings_query(settings_request)
            
        except rospy.ServiceException as e:
            rospy.logerr("GUISettings service call failed: %s"%e)
            return

        # update gui to match state response received from core
        self.set_state(resp)

        rospy.logdebug("  return from send_gui_settings_request()")


    def send_tactor_index_functions_request(self):

        rospy.logdebug("send_tactor_index_functions_request()")

        request = TactorIndexFunctionsRequest()
        try:
            resp = self.tactor_index_functions_query(request)
        except rospy.ServiceException as e:
            rospy.logerr("TactorIndexFunctions service call failed: %s" % e)
            return

        # update GUI with query response
        function_to_tactor_index = {}
        for i,key in enumerate(resp.indexed_tactor_functions):
            if key != 'reserved':
                function_to_tactor_index[key] = i

        self.sensor_display.set_function_to_tactor_indexes(function_to_tactor_index)

        rospy.logdebug("return from send_tactor_index_functions_request()")


    def debug_window_close_event_callback(self):
        self.sensor_display.disable_debug_images()


    #---------------------
    # ROS Callbacks
    #---------------------
    
    def set_gui_settings_callback(self, msg: GUISettingsResponse):
        """
        Callback to set GUI settings
        """

        # set gui parameters
        self.set_state(msg)


    def haptic_actuation_callback(self, msg: HapticActuationState):
        """
        Callback for haptic actuation state
        """
        #rospy.logdebug("haptic_actuation_callback()")

        if len(msg.intensities) != 8:
            rospy.logerr("expected 8-element intensities array for HapticActuationState message")
            return
        
        # list of uint8 seems to not work for Qt signal, so convert elements to integers 
        #self.haptic_feedback_signal.emit(msg.intensities)
        intensities = []
        for intensity in msg.intensities:
            intensities.append(intensity)
        self.haptic_feedback_signal.emit(intensities)

        #rospy.logdebug("return from haptic_actuation_callback()")
        

    def haptic_fault_callback(self, msg: Empty):
        """
        Callback for haptic fault
        """
        #rospy.logdebug("haptic_fault_callback()")
        
        self.haptic_fault_signal.emit()

        #rospy.logdebug("return from haptic_fault_callback()")
        


    def vision_feedback_callback(self, msg):
        """
        Callback for vision feedback
        """
        #rospy.logdebug("vision_feedback_callback()")
        img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        self.process_vision_feedback_image(img)
        #rospy.logdebug("return from vision_feedback_callback()")


    def local_obstacle_map_image_callback(self, msg):

        # for CompressedImage message
        # convert compressed image into CV2 format
        np_arr = np.frombuffer(msg.data, np.uint8)
        obstacleImg = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        # for Image message (non-compressed)
        #obstacleImg = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        
        self.process_local_obstacle_map_image(obstacleImg)
        

    def rgb_callback(self, msg):
        """
        Callback for rgb image from camera
        """
        #rospy.logdebug("rgb_callback()")

        # Compressed Image Format
        # convert compressed image into CV2 format
        np_arr = np.frombuffer(msg.data, np.uint8)
        rgbImg = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        # # Image Format (non-compressed)
        # rgbImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")

        self.process_rgb_image(rgbImg)
        
        #rospy.logdebug("return from rgb_callback()")


    def depth_callback(self, msg):
        """
        Callback for depth image from camera
        """

        # Compressed Image Format
        # convert compressed image into CV2 format
        np_arr = np.frombuffer(msg.data, np.uint8)
        depthImg = cv2.imdecode(np_arr, cv2.IMREAD_UNCHANGED)

        # # Image Format (non-compressed)
        # depthImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        
        self.process_depth_image(depthImg)


    def semantic_callback(self, msg):
        """
        Callback for semantic image from navmap
        """

        # Compressed Image Format
        # convert compressed image into CV2 format
        np_arr = np.frombuffer(msg.data, np.uint8)
        semanticImg = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        # # Image Format (non-compressed)
        # semanticImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        
        self.process_semantic_image(semanticImg)


    # def rgbds_callback(self, msg):
    #     """
    #     Callback for consolidated {rgb, depth, semantic} image from navmap

    #         NOTE: for each type of data either this callback or the callback directly 
    #               from the sensor should be used, but not both
    #     """
    #     rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
    #     depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
    #     #semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")

    #     self.process_rgb_image(rgbImg)
    #     self.process_depth_image(depthImg)


    def debug_image1_callback(self, msg):
        """
        Callback for displaying debug image from core
        """
        debugImg = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
        self.process_debug_image1(debugImg)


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
        self.sensor_display.set_haptic_state(actuatorIntensities)

    @pyqtSlot()
    def haptic_fault_slot(self):
        # display image on GUI
        self.sensor_display.set_haptic_fault()

    @pyqtSlot(QImage)
    def vision_feedback_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_display.set_vision_feedback_image(img)

    @pyqtSlot(QImage)
    def local_obstacle_map_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_display.set_local_obstacle_map_image(img)

    @pyqtSlot(QImage)
    def rgb_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_display.set_rgb_image(img)

    @pyqtSlot(QImage)
    def depth_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_display.set_depth_image(img)

    @pyqtSlot(QImage)
    def semantic_image_slot(self, img: QImage):
        # display image on GUI
        self.sensor_display.set_semantic_image(img)

    @pyqtSlot(QImage)
    def debug_image1_slot(self, img: QImage):
        # display image on GUI
        self.debug_window.set_debug_image1(img)


    #---------------------
    # WidgetBase methods
    #---------------------

    def state_changed(self):

        # hide / show debug window
        if self.sensor_display.is_debug_images_enabled() and self.debug_window.isHidden():
            self.debug_window.show()
        elif not self.sensor_display.is_debug_images_enabled() and self.debug_window.isVisible():
            self.debug_window.hide()

        # build message to set current settings in core to match GUI settings
        settings_request = self.get_state(GUISettingsRequest())
        # send message to core
        self.send_gui_settings_request(settings_request)


    def set_state(self, settings: GUISettingsResponse):

        # update local paramters
        state_change = self.stimROI.set_stimulation_parameters(
            width=settings.vision_width,
            height=settings.vision_height,
            fov_width=settings.vision_fov_width,
            fov_height=settings.vision_fov_height,
            rotation_deg=settings.vision_rotation,
            argus_offset_x=settings.argus_offset_x,
            argus_offset_y=settings.argus_offset_y
        )
        # propagate parameters to widget children
        if WidgetBase.set_state(self, settings):
            state_change = True
        return state_change


    def get_gui_src_dir(self):
        return self.gui_src_dir

    def set_min_display_depth(self, min_depth):
        self.min_display_depth = min_depth

    def set_max_display_depth(self, max_depth):
        self.max_display_depth = max_depth

    def apply_preset_file(self, preset_file):
        
        # build message to set current settings in core to match GUI settings
        settings_request = self.get_state(GUISettingsRequest())

        # update settings with values from preset file
        # get preset data
        yaml_data = None
        with open(preset_file, 'r') as stream:
            try:
                yaml_data = yaml.safe_load(stream)
            except yaml.YAMLError as exc:
                rospy.logerr(exc)
                rospy.logerr(f"CoreGuiNode: ERROR: failed to settings from preset file {preset_file}")
                return    
        # check that preset data exists
        if yaml_data is None:
            rospy.logwarn(f"No data found in preset file {preset_file}")
            return
        # modify settings to match preset data
        for attr in yaml_data:
            setattr(settings_request, attr, yaml_data[attr])

        # send message to core
        self.send_gui_settings_request(settings_request)


    #---------------------
    # Processing Routines
    #---------------------

    def process_vision_feedback_image(self, img):
        
        # resize for qt        
        # data for Qt images must be 32-bit (4-byte) alignmed and each scan line must
        # also be 32-bit alignment
        #  => must resize 10x6 to 20x12 for display on Qt window
        height, width = img.shape[:2]
        if width % 4 != 0:
            # resize to achieve 32-bit alignment
            # as long as resulting image remains within 200 pixels per side
            # (only resize by whole factors to prevent aliasing)
            if width % 2 == 0 and width < 100:
                width, height = 2*width, 2*height
                img = self.resize_for_qt(img, height, width)
            elif width < 50:
                width, height = 4*width, 4*height
                img = self.resize_for_qt(img, height, width)
            # pad to achieve 32-bit alignment for larger images
            else:
                img = self.pad_for_qt(img)
                # pad_right = width % 4
                # img = np.pad(img, ((0,0),(0,pad_right)), 'constant', constant_values=25)

        # convert image data type if needed
        img = np.require(img.data, np.uint8, 'C')

        # convert to Qt image type
        qImg = QImage(img.data, img.shape[1], img.shape[0], QImage.Format_Grayscale8)
        #qImg = QImage(img.data, img.shape[1], img.shape[0], img.shape[1], QImage.Format_Grayscale8)
        # send image to GUI event loop
        self.vision_feedback_image_signal.emit(qImg)        


    def process_local_obstacle_map_image(self, obstacleImg):

        # img_copy = np.copy(obstacleImg)
        # img_copy = cv2.resize(img_copy, (img_copy.shape[1]*4, img_copy.shape[0]*4), interpolation=cv2.INTER_NEAREST)
        # cv2.imshow("Tmp1", img_copy)

        desired_width = max(128, obstacleImg.shape[1])
        resize_factor = math.ceil(desired_width / obstacleImg.shape[1])
        obstacleImg = self.resize_for_qt(obstacleImg, obstacleImg.shape[0]*resize_factor, obstacleImg.shape[1]*resize_factor)

        # cv2.imshow("Tmp2", obstacleImg)
        # cv2.waitKey(1)

        # convert to Qt image type

        # grayscale
        #qImg = QImage(obstacleImg.data, obstacleImg.shape[1], obstacleImg.shape[0], QImage.Format_Grayscale8)
        
        # 3-channel color
        #colorImg = np.stack((obstacleImg,)*3, axis=-1)
        qImg = QImage(obstacleImg.data, obstacleImg.shape[1], obstacleImg.shape[0], QImage.Format_RGB888)

        # send image to GUI event loop
        self.local_obstacle_map_image_signal.emit(qImg)


    def process_rgb_image(self, rgbImg):
        
        # resize for qt to ensure 32-bit alignment
        resize_factor = 1.0
        rgbImg = self.resize_for_qt(rgbImg, rgbImg.shape[0]*resize_factor, rgbImg.shape[1]*resize_factor)

        # draw implant ROI border on image
        self.stimROI.draw_roi_on_image(rgbImg)

        # convert to Qt image type
        qImg = QImage(rgbImg.data, rgbImg.shape[1], rgbImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.rgb_image_signal.emit(qImg)


    def process_depth_image(self, depthImg):
        
        depthImg = depthImg.copy()
        
        # convert to grayscale
        min_depth_value = self.min_display_depth*1000
        max_depth_value = self.max_display_depth*1000
        min_depth_intensity = 35
        max_depth_intensity = 255
        depthImg[depthImg > max_depth_value] = 0
        zero_idx = np.where(depthImg == 0)
        sub_min_idx = np.where((depthImg > 0) & (depthImg < min_depth_value))
        grayImg = (max_depth_intensity - ((depthImg-min_depth_value)/(max_depth_value-min_depth_value))*(max_depth_intensity - min_depth_intensity)).astype(np.uint8)
        grayImg[zero_idx] = 0 
        grayImg[sub_min_idx] = max_depth_intensity
        # convert to color
        colorImg = np.stack((grayImg,)*3, axis=-1)

        # resize for qt to ensure 32-bit alignment
        resize_factor = 1.0
        colorImg = self.resize_for_qt(colorImg, colorImg.shape[0]*resize_factor, colorImg.shape[1]*resize_factor)
        # draw implant ROI on image
        self.stimROI.draw_roi_on_image(colorImg)

        # convert to Qt image type
        qImg = QImage(colorImg.data, colorImg.shape[1], colorImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.depth_image_signal.emit(qImg)


    def process_semantic_image(self, semanticImg):
        
        # resize for qt to ensure 32-bit alignment
        resize_factor = 1.0
        semanticImg = self.resize_for_qt(semanticImg, semanticImg.shape[0]*resize_factor, semanticImg.shape[1]*resize_factor)
        # draw implant ROI border on image
        self.stimROI.draw_roi_on_image(semanticImg)

        # convert to Qt image type
        qImg = QImage(semanticImg.data, semanticImg.shape[1], semanticImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.semantic_image_signal.emit(qImg)


    def process_debug_image1(self, debugImg):
        
        # resize for qt to ensure 32-bit alignment
        resize_factor = 1.0
        debugImg = self.resize_for_qt(debugImg, debugImg.shape[0]*resize_factor, debugImg.shape[1]*resize_factor)

        # convert to Qt image type
        qImg = QImage(debugImg.data, debugImg.shape[1], debugImg.shape[0], QImage.Format_RGB888)
        # send image to GUI event loop
        self.debug_image1_signal.emit(qImg)


    def resize_for_qt(self, img, height, width, interpolation=cv2.INTER_NEAREST):
        """
        Resize image while satisfying 32-bit alignment constraint for Qt
        """
        # set 32-bit aligned image size
        # both the image and each scan-line of data must be 32-bit aligned
        # https://stackoverflow.com/questions/47090256/qpixmap-fromimage-gives-segment-fault-on-image-converted-from-cvmat
        if height%4 != 0 or width%4 != 0:
            height = int(height//4*4)
            width = int(width//4*4)
        if img.shape[0] != height or img.shape[1] != width:
            # resize image
            img = cv2.resize(img, (int(width), int(height)), interpolation=interpolation)
        return img


    def pad_for_qt(self, img, pad_value=25):
        """
        Pad image as needed in order to satisfy the 32-bit alignment constraint for Qt
        """
        if len(img.shape > 2):
            height, width, channel = img.shape
        else:
            height, width = img.shape
            channel = 1
        pad_right = width % 4
        if pad_right > 0:
            if channel == 1:
                img = np.pad(img, ((0,0),(0,pad_right)), 'constant', constant_values=pad_value)
            else:
                img = np.pad(img, ((0,0),(0,pad_right),(0,0)), 'constant', constant_values=pad_value)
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
    
    # Initialize ROS GUI Node
    gui = CoreGuiNode()
    
    # start the Qt App 
    rospy.logwarn("Starting Qt App")
    try:
        App.exec()
    except Exception:
        rospy.logerr("GUI CORE QT APP BROKE")
    
    rospy.logwarn("Exiting Qt App")