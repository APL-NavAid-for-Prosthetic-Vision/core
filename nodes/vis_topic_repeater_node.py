#!/usr/bin/env python

# Python Imports
import cv2

# ROS Imports
import rospy
from cv_bridge import CvBridge
from std_msgs.msg import Bool
from sensor_msgs.msg import Image, CompressedImage


class VisTopicRepeaterNode:
    """
    This node's purpose is to republish visualization data consumed by a remote monitor
    this is needed because the wifi connection to the remote monitor severly diminishes 
    publication rates of visualization to which it is subscribed due to the TCP/IP ack protocol,
    which impacts the throughput for all other parts of the application subscribed to the same topic.
    By republishing visualization on different topics, the impact of poor wifi connection can be
    discoupled from other parts of the application that require the same data, allowing local
    processes to run at full speed.
    """

    def __init__(self):
        
        rospy.init_node('vis_topic_repeater_node', anonymous=False)

        self.cv_bridge = CvBridge()

        self.show_rgb = True
        self.show_semantic = True
        self.show_depth = True

        # ROS publishers
        self.pub_color_image_vis = rospy.Publisher('/vis/d400/color/image_rect', CompressedImage, queue_size=1)
        self.pub_depth_image_vis = rospy.Publisher('/vis/d400/depth/image_rect_raw', CompressedImage, queue_size=1)
        self.pub_semantic_image_vis = rospy.Publisher('/vis/rtabmap/semantic/image_mask', CompressedImage, queue_size=1)

        # ROS subscribers
        rospy.Subscriber("/d400/color/image_rect", Image, self.rgb_callback, queue_size=1, buff_size=2*1024*1024)
        rospy.Subscriber("/d400/depth/image_rect_raw", Image, self.depth_callback, queue_size=1, buff_size=2*1024*1024)
        rospy.Subscriber("/rtabmap/semantic/image_mask", Image, self.semantic_callback, queue_size=1, buff_size=4*1024*1024)
        rospy.Subscriber('/core_gui/show_rgb', Bool, self.show_rgb_callback, queue_size=1)
        rospy.Subscriber('/core_gui/show_semantic', Bool, self.show_semantic_callback, queue_size=1)
        rospy.Subscriber('/core_gui/show_depth', Bool, self.show_depth_callback, queue_size=1)
        

    def rgb_callback(self, msg):
        """
        Callback for rgb image from camera
        """

        if self.show_rgb:

            # read into CV2 format
            img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
            # downsize
            img_resize = cv2.resize(img, (img.shape[1]//4, img.shape[0]//4))

            # convert to compressed image ROS message
            msg_comp = CompressedImage()
            msg_comp.header = msg.header
            msg_comp.format = "jpeg"
            msg_comp.data = cv2.imencode(".jpg", img_resize)[1].tobytes()

            # publish compressed image to visualization topic
            self.pub_color_image_vis.publish(msg_comp)


    def depth_callback(self, msg):
        """
        Callback for depth image from camera
        """

        if self.show_depth:

            # read into CV2 format
            img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
            # downsize
            img_resize = cv2.resize(img, (img.shape[1]//4, img.shape[0]//4))

            #
            # NOTE: depth image has data type 16UC1 which is not supported by JPG
            #       but this is supported by PNG
            #

            # convert to compressed image ROS message
            msg_comp = CompressedImage()
            msg_comp.header = msg.header
            msg_comp.format = "png"
            msg_comp.data = cv2.imencode(".png", img_resize)[1].tobytes()

            # publish compressed image to visualization topic
            self.pub_depth_image_vis.publish(msg_comp)


    def semantic_callback(self, msg):
        """
        Callback for semantic image from navmap
        """

        if self.show_semantic:

            # read into CV2 format
            img = self.cv_bridge.imgmsg_to_cv2(msg, "passthrough")
            # downsize
            img_resize = cv2.resize(img, (img.shape[1]//4, img.shape[0]//4))

            # convert to compressed image ROS message
            msg_comp = CompressedImage()
            msg_comp.header = msg.header
            msg_comp.format = "jpeg"
            msg_comp.data = cv2.imencode(".jpg", img_resize)[1].tobytes()

            # publish compressed image to visualization topic
            self.pub_semantic_image_vis.publish(msg_comp)


    def show_rgb_callback(self, msg: Bool):
        self.show_rgb = msg.data

    def show_semantic_callback(self, msg: Bool):
        self.show_semantic = msg.data

    def show_depth_callback(self, msg: Bool):
        self.show_depth = msg.data


if __name__ == '__main__':

    node = VisTopicRepeaterNode()
            
    rospy.spin()

    node.shutdown()
    