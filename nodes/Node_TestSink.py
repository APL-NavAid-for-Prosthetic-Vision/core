#!/usr/bin/env python
from __future__ import print_function

import rospy
import sys
import numpy as np
import cv2

from sensor_msgs.msg import Image
from sensor_msgs.msg import CameraInfo
from cv_bridge import CvBridge


class Node_TestSink:

    def __init__(self):
        # subscribed topics
        self.sub_aligned_depth_image = rospy.Subscriber("/camera/aligned_depth_to_color/image_raw", Image, self.callback_aligned_depth_image)
        self.sub_rgb_image = rospy.Subscriber("/camera/color/image_raw", Image, self.callback_rgb_image)
                
        #self.sub_aligned_depth_info = rospy.Subscriber("/camera/aligned_depth_to_color/camera_info", CameraInfo, self.callback_aligned_depth_info)
        #self.sub_rgb_info = rospy.Subscriber("/camera/color/camera_info", CameraInfo, self.callback_rgb_info)

        self.cv_bridge = CvBridge()
        #rospy.loginfo('Node_TestSink Initialization Done')


    def callback_rgb_image(self, msg):
        #rospy.loginfo('RGB Image Rx')
        #img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
        img = self.cv_bridge.imgmsg_to_cv2(msg, "bgr8")
        cv2.imshow("RGB", img)
        cv2.waitKey(2)

    def callback_aligned_depth_image(self, msg):
        #rospy.loginfo('Aligned Depth Image Rx')
        img = self.cv_bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
        cv2.imshow("Aligned Depth", img)
        cv2.waitKey(2)


def main(args):

    node = Node_TestSink()
    rospy.init_node('Node_TestSink', anonymous=False)
    try:
        rospy.spin()
    except KeyboardInterrupt:
        rospy.loginfo("Shutting down")

    # shut down
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main(sys.argv)
