#!/usr/bin/env python

# Python Imports
import numpy as np
import sys, os

# ROS Imports
import rospy
from core_user_feedback.msg import Objects
from rtk_msgs.msg import RTKSignal
from std_msgs.msg import Float64MultiArray

# Custom Imports
src_dir = os.path.join(os.path.dirname(__file__), '../scripts')
sys.path.insert(0, src_dir)
from UserFeedback import UserFeedback


################################################################################
# UserFeedbackNode
################################################################################
class UserFeedbackNode:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('user_feedback_node', anonymous=True)

        # User feedback
        self.user_feedback = UserFeedback()

        # Topic Names
        objects_topic = rospy.get_param('~objects_topic', "objects_topic") # Obstacles
        goal_topic = rospy.get_param('~goal_topic', "goal_topic") # Goal
        command_topic = rospy.get_param('~command_topic', "img_out_topic") # output topic

        # Subscribers
        rospy.Subscriber(objects_topic, Objects, self.objects_callback)
        rospy.Subscriber(goal_topic, Float64MultiArray, self.goal_callback)
        rospy.Subscriber(command_topic, RTKSignal, self.command_callback)

        # Spin
        rospy.spin()


    def objects_callback(self, msg):

        # Convert ros message to python
        objects = []
        for obj_msg in msg.objects:
            obj = {"objectType":obj_msg.objectType, 
                   "objectDist":obj_msg.objectDist, 
                   "objectPixel":[obj_msg.objectPixel.x, obj_msg.objectPixel.y],
                   "objectPosition":[obj_msg.objectPosition.x, 
                                     obj_msg.objectPosition.y, 
                                     obj_msg.objectPosition.z]}
            objects.append(obj)
        
        # Call objects feedback
        feedback = self.user_feedback.objects_feedback(objects)


    def goal_callback(self, msg):

        # Call goal feedback
        feedback = self.user_feedback.goal_feedback(msg.data)


    def command_callback(self, msg):

        # Convert ros message to python
        command = {"names":msg.names, "values":msg.values}

        # Call command feedback
        feedback = self.user_feedback.command_feedback(command)


# Main function
if __name__ == '__main__':
    try:
        ufn = UserFeedbackNode()
    except rospy.ROSInterruptException:
        pass