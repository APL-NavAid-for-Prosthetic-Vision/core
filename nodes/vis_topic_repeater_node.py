#!/usr/bin/env python

# Python Imports

# ROS Imports
import rospy
from sensor_msgs.msg import Image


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

        # ROS publishers
        self.pub_color_image_vis = rospy.Publisher('/vis/d400/color/image_rect', Image, queue_size=1)
        self.pub_depth_image_vis = rospy.Publisher('/vis/d400/depth/image_rect_raw', Image, queue_size=1)
        self.pub_semantic_image_vis = rospy.Publisher('/vis/rtabmap/semantic/image_mask', Image, queue_size=1)

        # ROS subscribers
        rospy.Subscriber("/d400/color/image_rect", Image, self.rgb_callback, queue_size=1, buff_size=2*1024*1024)
        rospy.Subscriber("/d400/depth/image_rect_raw", Image, self.depth_callback, queue_size=1, buff_size=2*1024*1024)
        rospy.Subscriber("/rtabmap/semantic/image_mask", Image, self.semantic_callback, queue_size=1, buff_size=4*1024*1024)


    def rgb_callback(self, msg):
        """
        Callback for rgb image from camera
        """
        # republish to visualization topic
        self.pub_color_image_vis.publish(msg)


    def depth_callback(self, msg):
        """
        Callback for depth image from camera
        """
        # republish to visualization topic
        self.pub_depth_image_vis.publish(msg)


    def semantic_callback(self, msg):
        """
        Callback for semantic image from navmap
        """
        # republish to visualization topic
        self.pub_semantic_image_vis.publish(msg)


if __name__ == '__main__':

    node = VisTopicRepeaterNode()
            
    rospy.spin()

    node.shutdown()
    