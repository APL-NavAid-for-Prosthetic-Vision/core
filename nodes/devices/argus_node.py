#!/usr/bin/env python

# Python Imports
from cv_bridge import CvBridge
import numpy as np
import cv2
from screeninfo import get_monitors

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from std_msgs.msg import Int32

from core.msg import ArgusWindowSettings


################################################################################
# 1. receives RGB image on ROS topic "/feedback/vision"
# 2. displays image to monitor output using OpenCV
#    (monitor output provides video feed to Argus II VPU)
#
# Note: For dual monitor configurations, this will display the image on left monitor
#       using parameters of the second monitor, therefore ensure that the second 
#       monitor is situated at left of the primary monitor
#
# Note: if monitor assertion fails, run 'xrandr --auto --output HDMI-1 --mode 720x480' in terminal
#
################################################################################
class ArgusNode:

    # Initializer
    def __init__(self):

        #
        # NOTE: the window offsets used here are to align the output image
        #       with the region of the display captured by the VPU.
        #       The VPU uses the patient offset parameters to adjust the
        #       captured region. In this application, the patient offset
        #       parameters are only used to adjust the part of the input
        #       image that is extracted for display but the output image
        #       is always kept centered. Therefore, the patient offset
        #       parameters must be set to 0 to configure the VPU to capture
        #       the central region of the display.
        #

        # Start Node
        rospy.init_node('argus_node', anonymous=True)

        # debug
        #self.frame_count = 0

        # Screen Resolution
        monitors = get_monitors()
        monitor = monitors[-1]
        self.screen_width = monitor.width
        self.screen_height = monitor.height
        if not (self.screen_width == 720 and self.screen_height == 480):
            rospy.logwarn(f"ArgusNode: screen resolution for NTSC converter should be 720 x 480, current setting is {monitor.width} x {monitor.height}")
            rospy.logwarn(f" To change screen resolution, use terminal command: \n\tJetson Xavier: xrandr --auto --output HDMI-1 --mode 720x480\n\tJetson Orin: xrandr --auto --output DP-1 --mode 720x480")

        # Window ROI is the area that we want to map the visual feedback to;
        # but we can optionally make the full window size bigger in order to surround 
        # the ROI by a black background; this is done in case the video offset becomes 
        # misaligned with the Argus VPU then we want a black image on the VPU rather than other 
        # things on the desktop being shown instead.
        self.pad_roi = True
        self.pad_roi_factor = 2.0

        self.window_name = 'argus_image'
        self.first_initialized = False
        self.window_initialized = False

        #self.image = np.zeros([10, 6, 3], np.uint8)
        self.image = np.zeros([10, 6], np.uint8)

        # Window ROI size for 720 x 480 screen resolution (experimentally determined)
        self.window_roi_width = int(rospy.get_param('user_cfg/argus/window_settings/roi_width', 0.3653 * monitor.width))
        self.window_roi_height = int(rospy.get_param('user_cfg/argus/window_settings/roi_height', 0.2798 * monitor.height))
        # self.window_roi_width = int(rospy.get_param('user_cfg/argus/window_settings/roi_width', 264))     # 0.3653 * 720 rounded down to even number
        # self.window_roi_height = int(rospy.get_param('user_cfg/argus/window_settings/roi_height', 134))   # 0.2798 * 480 rounded down to even number
        self.window_ctr_offset_x = int(rospy.get_param('user_cfg/argus/window_settings/center_offset_x', 0))
        self.window_ctr_offset_y = int(rospy.get_param('user_cfg/argus/window_settings/center_offset_y', 0))

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Publishers
        self.pubVisionDebug = rospy.Publisher("/argus_node/vision_debug", Image, queue_size=1)

        self.initialize_argus_window(self.window_roi_width, self.window_roi_height, self.window_ctr_offset_x, self.window_ctr_offset_y)

        # Subscribers
        rospy.Subscriber("/feedback/vision", Image, self.vision_callback, queue_size=1, buff_size=8*1024*1024)
        rospy.Subscriber("/feedback/argus_window_settings", ArgusWindowSettings, self.window_settings_callback, queue_size=1)

        # These are debug callbacks for configuring the window roi size and offset
        rospy.Subscriber("/argus_node/window_x", Int32, self.window_x_callback, queue_size=1)
        rospy.Subscriber("/argus_node/window_y", Int32, self.window_y_callback, queue_size=1)
        rospy.Subscriber("/argus_node/window_width", Int32, self.window_width_callback, queue_size=1)
        rospy.Subscriber("/argus_node/window_height", Int32, self.window_height_callback, queue_size=1)

        
    def initialize_argus_window(self, roi_width: int, roi_height: int, ctr_offset_x: int, ctr_offset_y: int):
        
        self.window_initialized = False

        # update window ROI size
        self.window_roi_width = int(roi_width)
        self.window_roi_height = int(roi_height)

        if self.window_roi_width > self.screen_width:
            rospy.logerr(f"ArgusNode: window ROI width {roi_width} exceeds screen width {self.screen_width}, clipping ROI width to screen dimensions!!!")
            self.window_roi_width = self.screen_width
        if self.window_roi_height > self.screen_height:
            rospy.logerr(f"ArgusNode: window ROI height {roi_height} exceeds screen height {self.screen_height}, clipping ROI height to screen dimensions!!!")
            self.window_roi_height = self.screen_height

        # update window center offset
        self.window_ctr_offset_x = int(ctr_offset_x)
        self.window_ctr_offset_y = int(ctr_offset_y)

        max_ctr_offset_x = (self.screen_width - self.window_roi_width) // 2
        max_ctr_offset_y = (self.screen_height - self.window_roi_height) // 2
        if self.window_ctr_offset_x > max_ctr_offset_x:
            rospy.logerr(f"ArgusNode: window center offset x {self.window_ctr_offset_x} exceeds max offset {max_ctr_offset_x} for keeping ROI on the screen, clipping to center offset x to max value!!!")
            self.window_ctr_offset_x = max_ctr_offset_x
        if self.window_ctr_offset_y > max_ctr_offset_y:
            rospy.logerr(f"ArgusNode: window center offset y {self.window_ctr_offset_y} exceeds max offset {max_ctr_offset_y} for keeping ROI on the screen, clipping to center offset y to max value!!!")
            self.window_ctr_offset_y = max_ctr_offset_y


        # calculate window size and position
        self.window_roi_screen_x = int(np.round(self.screen_width - self.window_roi_width) / 2.0) + self.window_ctr_offset_x
        self.window_roi_screen_y = int(np.round(self.screen_height - self.window_roi_height) / 2.0) + self.window_ctr_offset_y
        
        if self.window_roi_screen_x < 0 or self.window_roi_screen_x + self.window_roi_width >= self.screen_width:
            rospy.logerr(f"ArgusNode: window roi screen x {self.window_roi_screen_x} exceeds screen bounds, this should not be possible here!")
            # if self.window_roi_screen_x < 0:
            #     self.window_roi_screen_x = 0
            # else:
            #     self.window_roi_screen_x = self.screen_width - self.window_roi_width
            # rospy.logerr(f"ArgusNode: shifting window_roi_screen_x to: {self.window_roi_screen_x}")
            # rospy.logerr(f"ArgusNode: change ROS parameter 'window_ctr_offset_x' to bring the window ROI offset back in bounds")

        if self.window_roi_screen_y < 0 or self.window_roi_screen_y + self.window_roi_height >= self.screen_height:
            rospy.logerr(f"ArgusNode: window roi screen y {self.window_roi_screen_y} exceeds screen bounds, this should not be possible here!")
            # if self.window_roi_screen_y < 0:
            #     self.window_roi_screen_y = 0
            # else:
            #     self.window_roi_screen_y = self.screen_height - self.window_roi_height
            # rospy.logerr(f"ArgusNode: shifting window_roi_screen_y to: {self.window_roi_screen_y}")
            # rospy.logerr(f"ArgusNode: change ROS parameter 'window_ctr_offset_y' to bring the window ROI offset back in bounds")

        if self.pad_roi:
            # expand the window size by 50% in all directions
            # (i.e., double the window width and height)
            self.window_width = int(self.window_roi_width * self.pad_roi_factor)
            self.window_height = int(self.window_roi_height * self.pad_roi_factor)
            self.window_x = self.window_roi_screen_x - (self.window_width - self.window_roi_width)//2
            self.window_y = self.window_roi_screen_y - (self.window_height - self.window_roi_height)//2
            self.window_roi_image_x = (self.window_width - self.window_roi_width) // 2
            self.window_roi_image_y = (self.window_height - self.window_roi_height) // 2
        else:
            self.window_width = self.window_roi_width
            self.window_height = self.window_roi_height
            self.window_x = self.window_roi_screen_x
            self.window_y = self.window_roi_screen_y
            self.window_roi_image_x = 0
            self.window_roi_image_y = 0


        # if not self.first_initialized:
        #     # initialize output window
        #     #tmp_image = np.zeros([self.window_height, self.window_width, 3], np.uint8)
        #     #cv2.imshow(self.window_name, tmp_image)

        #     tmp_image = np.zeros([10, 6, 3], np.uint8)
        #     self.display_image(tmp_image)

        #     self.first_initialized = True

        print(f"set argus window size {self.window_width}x{self.window_height} at screen position {self.window_x},{self.window_y}")
        cv2.moveWindow(self.window_name, self.window_x, self.window_y)
        cv2.waitKey(100)

        self.display_image(self.image)

        self.window_initialized = True


    # Receive image to display
    def vision_callback(self, msg):

        if not self.window_initialized:
            return

        # Convert message to CV image
        self.image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")        
        
        # debug
        # print(f"Argus node vision callback {self.frame_count}:\n{self.image}")
        # self.frame_count = self.frame_count + 1

        self.display_image(self.image)


    def display_image(self, image):

        # Resize Image
        image = cv2.resize(image, (self.window_roi_width, self.window_roi_height), interpolation=cv2.INTER_NEAREST)
        image_uint8 = image.astype(np.uint8)

        # Publish image for debug visualization
        if self.pubVisionDebug.get_num_connections() > 0:
            #msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
            msg = self.cv_bridge.cv2_to_imgmsg(image_uint8, encoding="mono8")
            self.pubVisionDebug.publish(msg)

        if self.pad_roi:
            #window_uint8 = np.zeros([self.window_height, self.window_width, 3], np.uint8)
            window_uint8 = np.zeros([self.window_height, self.window_width], np.uint8)
            y1 = self.window_roi_height//2
            y2 = y1 + self.window_roi_height
            x1 = self.window_roi_width//2
            x2 = x1 + self.window_roi_width
            window_uint8[y1:y2,x1:x2] = image_uint8
        else:
            window_uint8 = image_uint8

        # display output window
        cv2.imshow(self.window_name, window_uint8)
        cv2.waitKey(5)  # waiting only 1ms causes some dropped frames; 5ms seems ok


    def window_settings_callback(self, msg):

        self.initialize_argus_window(msg.roi_width, msg.roi_height, msg.center_offset_x, msg.center_offset_y)


    def window_x_callback(self, msg):
        self.window_x = msg.data
        cv2.moveWindow(self.window_name, argus.window_x, argus.window_y)

    def window_y_callback(self, msg):
        self.window_y = msg.data
        cv2.moveWindow(self.window_name, argus.window_x, argus.window_y)

    def window_width_callback(self, msg):
        self.window_width = msg.data

    def window_height_callback(self, msg):
        self.window_height = msg.data        


# main function
if __name__ == '__main__':
    
    rospy.sleep(5.0) # wait for other application windows to open

    argus = ArgusNode()

    # run node
    rospy.spin()

    # while not rospy.is_shutdown():
    #     if argus.image is not None:
    #         # show image
    #         cv2.imshow('image', argus.image)
    #         cv2.moveWindow('image', argus.window_x, argus.window_y)
    #         cv2.waitKey(1) 

