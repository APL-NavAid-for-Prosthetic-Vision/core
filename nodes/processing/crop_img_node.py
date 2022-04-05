#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import sys, os
import time

# ROS Imports
import rospy
from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from cv_bridge import CvBridge
from image_geometry import PinholeCameraModel
from geometry_msgs.msg import PoseArray
from geometry_msgs.msg import PoseStamped
from tf import TransformListener

# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../core_feedback/src'))
from processing.VisualProcessing import VisualProcessing
from processing.ImplantCrop import ImplantCrop
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../cfg/load'))
from implant_crop_cfg import implant_crop_cfg, cfg_to_caminfo

################################################################################
# 1) Processes image data for visual feedback
################################################################################
class CropImgNode:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('crop_img_node', anonymous=True)

        # ImplantCrop
        cfg = implant_crop_cfg()
        implant_crop = ImplantCrop(cfg)

        # Get camera info, construct camera model, save camera frame
        caminfo = cfg_to_caminfo(cfg)
        cam_model = PinholeCameraModel()
        cam_model.fromCameraInfo(caminfo)
        projMat = cam_model.projectionMatrix()
        self.cam_frame = rospy.get_param("~camera_frame", "d400_color_optical_frame")

        # Visual Processing Class
        self.visual_processing = VisualProcessing(projMat=projMat, 
                                                  implant_crop=implant_crop, 
                                                  thresh=None, kernel=None, 
                                                  output_type=None, 
                                                  semantic_seg_yaml=None)

        # Poses
        self.poses = []
        self.header = None

        # Blink Rate
        self.blink_rate = rospy.get_param('~blink_rate', 0.25)
        self.init_time = time.time()

        # Transform Listener
        self.tf = TransformListener()

        # Subscribers
        rospy.Subscriber("/crop_img_node/img_in", Image, self.img_callback)
        rospy.Subscriber("/crop_img_node/poses", PoseArray, self.poses_callback)

        # Publishers
        self.pub = rospy.Publisher("/crop_img_node/img_out", Image, queue_size=1)

        # CV Bridge
        self.cv_bridge = CvBridge()

        # Spin
        rospy.spin()


    def img_callback(self, msg):

        # Get image
        image = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        if np.shape(image)[2] == 3:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Process image
        image = self.visual_processing.cropImg(image)

        # Blink
        current_time = time.time() - self.init_time
        if int(current_time/self.blink_rate) % 2:
            blink = False
        else:
            blink = True

        # For each pose
        for p in self.poses:

            # Transform pose to proper frame
            pose = PoseStamped()
            pose.header = self.header
            pose.pose = p
            pose = self.tf.transformPose(self.cam_frame, pose)

            # Project point to pixel space
            xyz = np.array([pose.pose.position.x, pose.pose.position.y, pose.pose.position.z])
            uv = self.visual_processing.project3dToPixel(xyz)

            if (self.visual_processing.implant_crop.in_img(uv[0], uv[1]) and
               not self.visual_processing.implant_crop.in_crop(uv[0], uv[1])):

                # Get closest pixel on crop rectangle
                closest = self.visual_processing.implant_crop.closest_on_crop(uv)

                if blink:
                    image[closest[0], closest[1]] = 255

        # Publish image
        out_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="mono8")
        self.pub.publish(out_msg)


    # Receive query to check if 3D point is in crop fov
    def poses_callback(self, msg):

        self.poses = msg.poses
        self.header = msg.header


# Main function
if __name__ == '__main__':
    try:
        cin = CropImgNode()
    except rospy.ROSInterruptException:
        pass