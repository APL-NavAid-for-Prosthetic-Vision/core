#!/usr/bin/env python

# Python Imports
import numpy as np
import sys, os

# ROS Imports
import rospy
from core_user_feedback.msg import Objects
from rtk_msgs.msg import RTKSignal
from std_msgs.msg import Float64MultiArray
from dynamic_reconfigure.server import Server
from core_user_feedback.cfg import UserFeedback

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

        # User feedback strategies
        self.command_audio = CommandAudio()
        self.command_haptics = CommandHaptics()
        self.command_visual = CommandVisual()
        self.goal_audio = GoalAudio()
        self.goal_haptics = GoalHaptics()
        self.goal_visual = GoalVisual()
        self.objects_audio = ObjectsAudio()
        self.objects_haptics = ObjectsHaptics()
        self.objects_visual = ObjectsVisual()

        # Topic Names
        objects_topic = rospy.get_param('~objects_topic', "objects_topic") # Obstacles
        goal_topic = rospy.get_param('~goal_topic', "goal_topic") # Goal
        command_topic = rospy.get_param('~command_topic', "img_out_topic") # output topic

        # Subscribers
        rospy.Subscriber(objects_topic, Objects, self.objects_callback)
        rospy.Subscriber(goal_topic, Float64MultiArray, self.goal_callback)
        rospy.Subscriber(command_topic, RTKSignal, self.command_callback)

        # Dynamic Parameters
        srv = Server(UserFeedback, self.param_callback)

        # Spin
        rospy.spin()


    def param_callback(self, config, level):

        command_strategies = []
        if "audio" in config.command_strategies:
            command_strategies.append(self.command_audio)
        if "haptics" in config.command_strategies:
            command_strategies.append(self.command_haptics)
        if "visual" in config.command_strategies:
            command_strategies.append(self.command_visual)
        if command_strategies:
            self.user_feedback.command_strategies = command_strategies

        goal_strategies = []
        if "audio" in config.goal_strategies:
            goal_strategies.append(self.goal_audio)
        if "haptics" in config.goal_strategies:
            goal_strategies.append(self.goal_haptics)
        if "visual" in config.goal_strategies:
            goal_strategies.append(self.goal_visual)
        if goal_strategies:
            self.user_feedback.goal_strategies = goal_strategies

        objects_strategies = []
        if "audio" in config.objects_strategies:
            objects_strategies.append(self.objects_audio)
        if "haptics" in config.objects_strategies:
            objects_strategies.append(self.objects_haptics)
        if "visual" in config.objects_strategies:
            objects_strategies.append(self.objects_visual)
        if objects_strategies:
            self.user_feedback.objects_strategies = objects_strategies

        return config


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