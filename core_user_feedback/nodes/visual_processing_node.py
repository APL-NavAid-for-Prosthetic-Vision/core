#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import sys, os

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from rtabmap_ros.msg import RGBDSemanticDetection
from rtabmap_ros.msg import RegisteredData
from cv_bridge import CvBridge

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../scripts')
sys.path.insert(0, src_dir)
from detect_objects import detect_objects
from remove_ground import remove_ground
from load_implant_cfg import load_implant_cfg
from ImplantCrop import ImplantCrop


################################################################################
# 1) Processes image data for visual feedback
################################################################################
class VisualProcessingNode:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('visual_processing', anonymous=True)

        # Topics
        cam_info_topic = rospy.get_param('~cam_info_topic', "cam_info_topic") # Camera info topic
        img_in_topic = rospy.get_param('~img_in_topic', "img_in_topic") # input topic
        img_out_topic = rospy.get_param('~img_out_topic', "img_out_topic") # output topic
        img_type = rospy.get_param('~img_type', "depth")
        self.output_type = rospy.get_param('~output_type', "raw")
        if (self.output_type != "depth" and self.output_type != "processed" and 
            self.output_type != "objects"):
            sys.exit("Invalid output_type")

        # Object Detection Params
        self.thresh = rospy.get_param('~thresh', 1) # Camera info topic
        self.kernel = rospy.get_param('~kernel', 20) # Camera info topic

        # Camera Parameters
        self.camera_info = rospy.wait_for_message(cam_info_topic, CameraInfo, timeout=None)

        # Implant Parameters
        self.cfg = load_implant_cfg()
        self.cfg["image_fov_w"] = np.rad2deg(2 * np.arctan2(self.camera_info.width, 2 * self.camera_info.P[0]))
        self.cfg["image_fov_h"] = np.rad2deg(2 * np.arctan2(self.camera_info.height, 2 * self.camera_info.P[5]))

        # Construct implant crop class
        self.implant_crop = ImplantCrop(self.cfg)
        self.implant_crop.set_input_image_size(self.camera_info.width, self.camera_info.height)

        # Subscribers
        if (img_type == "depth"):
            rospy.Subscriber(img_in_topic, Image, self.depth_callback)
        elif (img_type == "rgbds"):
            rospy.Subscriber(img_in_topic, RGBDSemanticDetection, self.rgbds_callback)
        elif (img_type == "registered"):
            rospy.Subscriber(img_in_topic, RegisteredData, self.registered_callback)
        else:
            sys.exit("Invalid img_type")

        # Publishers
        self.img_out_pub = rospy.Publisher(img_out_topic, Image, queue_size=1)

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Spin
        rospy.spin()


    def depth_callback(self, msg):

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        camera_info = self.camera_info

        # Process image
        image = self.process(image)

        # Output image
        self.publish(image)
    

    def rgbds_callback(self, msg):

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
        camera_info = msg.depth_camera_info

        # Process image
        image = self.process(image)

        # Output image
        self.publish(image)


    def registered_callback(self, msg):

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depthImage, desired_encoding="passthrough")
        camera_info = self.camera_info

        # Get semantic mask
        semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semanticMaskImage, desired_encoding="passthrough")
        semanticMap = (msg.occupancyMapkeys, msg.occupancyMapObjectValue)

        # Process image
        image = self.process(image, semanticImg, semanticMap)

        # Output image
        self.publish(image)


    def process(self, image, semanticImg = None, semanticMap = None):

        # Remove ground
        if (semanticImg is not None) and (semanticMap is not None):
            image = remove_ground(image, semanticImg, semanticMap)

        # Detect objects
        objects, dists, processed_img = detect_objects(image, thresh=self.thresh, kernel=self.kernel)

        # Crop depth image
        if self.output_type == "depth":
            image = self.implant_crop.get_implant_roi(image)
            image = (np.clip(image, 0, 20000) / 20000 * 255).astype(np.uint8)
        # Crop processed image
        elif self.output_type == "processed":
            image = self.implant_crop.get_implant_roi(processed_img)
        # Place objects in crop
        elif self.output_type == "objects":
            image = np.zeros((self.implant_crop.implant_h, self.implant_crop.implant_w), dtype=np.uint8)
            for obj in objects:
                uv, in_crop = self.implant_crop.get_pixel_location_in_roi(obj)
                if in_crop:
                    image[uv[0], uv[1]] = 255
        
        # Return image
        return image



    def publish(self, image):

        out_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.img_out_pub.publish(out_msg)


# Main function
if __name__ == '__main__':
    try:
        vpn = VisualProcessingNode()
    except rospy.ROSInterruptException:
        pass