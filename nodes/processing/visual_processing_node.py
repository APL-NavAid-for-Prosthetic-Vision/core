#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import sys, os
import yaml

# ROS Imports
import rospy
from rospy.core import rospyerr
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from rtabmap_ros.msg import RGBDSemanticDetection
from rtabmap_ros.msg import RegisteredData
from cv_bridge import CvBridge
from image_geometry import PinholeCameraModel
from core_feedback_msgs.msg import Object, Objects

# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../core_feedback/src'))
from processing.VisualProcessing import VisualProcessing
from processing.ImplantCrop import ImplantCrop
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../cfg/load'))
from implant_crop_cfg import implant_crop_cfg, cfg_to_caminfo

################################################################################
# 1) Processes image data for visual feedback
################################################################################
class VisualProcessingNode:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('visual_processing', anonymous=True)

        # Params
        img_type = rospy.get_param('~img_type', "rgbds")
        output_type = rospy.get_param('~output_type', "none")
        if (output_type != "depth" and output_type != "processed" and 
            output_type != "processed_full" and output_type != "objects" and
            output_type != "objects_full" and output_type != "gray"):
            output_type = "none"
        thresh = rospy.get_param('~thresh', 1) # Camera info topic
        kernel = rospy.get_param('~kernel', 20) # Camera info topic
        semantic_seg_yaml = rospy.get_param('~semantic_seg_yaml', "semantic_seg_yaml") # Camera info topic

        # ImplantCrop
        cfg = implant_crop_cfg()
        implant_crop = ImplantCrop(cfg)

        # Get camera info, construct camera model, save camera frame
        caminfo = cfg_to_caminfo(cfg)
        cam_model = PinholeCameraModel()
        cam_model.fromCameraInfo(caminfo)
        projMat = cam_model.projectionMatrix()

        # Visual Processing Class
        self.visual_processing = VisualProcessing(projMat=projMat, 
                                 implant_crop=implant_crop, 
                                 thresh=thresh, kernel=kernel, 
                                 output_type=output_type, 
                                 semantic_seg_yaml=semantic_seg_yaml)

        # Subscribers
        if (img_type == "depth"):
            rospy.Subscriber("/visual_processing_node/img_in", Image, self.depth_callback)
        elif (img_type == "rgbds"):
            rospy.Subscriber("/visual_processing_node/img_in", RGBDSemanticDetection, self.rgbds_callback)
        elif (img_type == "registered"):
            rospy.Subscriber("/visual_processing_node/img_in", RegisteredData, self.registered_callback)
        else:
            sys.exit("Invalid img_type")

        # Publishers
        self.img_out_pub = rospy.Publisher("/visual_processing_node/img_out", Image, queue_size=1)
        self.objects_pub = rospy.Publisher("/visual_processing_node/objects", Objects, queue_size=1)

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Spin
        rospy.spin()


    # Callback for depth images
    def depth_callback(self, msg):

        # UNTESTED FOR A WHILE
        raise NotImplementedError

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Process image
        image, objects = self.visual_processing.process(image)

        # Publish objects
        self.publish(msg.header, image, objects)


    # Callback for RGB Depth Semantic images
    def rgbds_callback(self, msg):

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
        
        # Process image
        image, objects = self.visual_processing.process(image)

        # Publish objects
        self.publish(msg.header, image, objects)




        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")

        # Get rgb image
        rgb_image = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
        gray_image = cv2.cvtColor(rgb_image, cv2.COLOR_BGR2GRAY)

        # TODO: replace this with service call (Nico to implement)
        # Get semantic mask
        # semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")
        # semanticMap = (msg.occupancyMapkeys, msg.occupancyMapObjectValue)
        semanticImg = None
        semanticMap = None

        # Process image
        image, objects = self.visual_processing.process(image, gray_image, semanticImg, semanticMap)

        # Publish objects
        self.publish(msg.header, image, objects)        


    # Callback for RGB Depth Semantic images
    def rgbds_callback_old(self, msg):

        # UNTESTED FOR A WHILE
        raise NotImplementedError

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")

        # Process image
        image, objects = self.visual_processing.process(image)

        # Publish objects
        self.publish(msg.header, image, objects)


    # Callback for registered images from RTAB-Map
    def registered_callback(self, msg):

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depthImage, desired_encoding="passthrough")

        # Get rgb image
        rgb_image = self.cv_bridge.imgmsg_to_cv2(msg.rgbImage, desired_encoding="passthrough")
        gray_image = cv2.cvtColor(rgb_image, cv2.COLOR_BGR2GRAY)


        # Get semantic mask
        semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semanticMaskImage, desired_encoding="passthrough")
        semanticMap = (msg.occupancyMapkeys, msg.occupancyMapObjectValue)

        # Process image
        image, objects = self.visual_processing.process(image, gray_image, semanticImg, semanticMap)

        # Publish objects
        self.publish(msg.header, image, objects)


    # Publish objects
    def publish(self, header, image, objects):

        # Publish image
        if image is not None:
            out_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
            self.img_out_pub.publish(out_msg)

        # Publish objects
        objects_msg = Objects()
        for obj in objects:
            object_msg = Object()
            object_msg.objectPixel.x = obj["objectPixel"][0]
            object_msg.objectPixel.y = obj["objectPixel"][1]
            object_msg.objectDist = obj["objectDist"]
            object_msg.objectPosition.x = obj["objectPosition"][0]
            object_msg.objectPosition.y = obj["objectPosition"][1]
            object_msg.objectPosition.z = obj["objectPosition"][2]
            object_msg.objectType = obj["objectType"]
            objects_msg.objects.append(object_msg)
        objects_msg.header = header
        self.objects_pub.publish(objects_msg)


# Main function
if __name__ == '__main__':
    try:
        vpn = VisualProcessingNode()
    except rospy.ROSInterruptException:
        pass