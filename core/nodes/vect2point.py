#!/usr/bin/env python

# ROS Imports
import rospy
from geometry_msgs.msg import Vector3Stamped
from geometry_msgs.msg import PointStamped
from tf import TransformListener


################################################################################
# Converts Vector3Stamped message to Point message
################################################################################
class Vect2Point:


    # Initializer
    def __init__(self):

        # Initialize Node
        rospy.init_node('vect2point', anonymous=True)

        # Parameters
        vect_topic = rospy.get_param('~vect_topic', "vect_topic")
        point_topic = rospy.get_param('~point_topic', "point_topic")
        self.point_frame = rospy.get_param('~point_frame', "point_frame")

        # Publisher
        self.pub = rospy.Publisher(point_topic, PointStamped, queue_size=1)

        # Transform Listener
        self.tf = TransformListener()

        # Subscriber
        rospy.Subscriber(vect_topic, Vector3Stamped, self.vect_callback)

        # Message
        self.point = PointStamped()
        
        # Spin
        rospy.spin()


    # Receive vector to convert to point
    def vect_callback(self, msg):

        # Convert Message Type
        self.point.header = msg.header
        self.point.point.x = msg.vector.x
        self.point.point.y = msg.vector.y
        self.point.point.z = msg.vector.z

        # Transform point to correct frame
        self.point = self.tf.transformPoint(self.point_frame, self.point)

        # Publish point
        self.pub.publish(self.point)


# Main function
if __name__ == '__main__':
    try:
        v2p = Vect2Point()
    except rospy.ROSInterruptException:
        pass