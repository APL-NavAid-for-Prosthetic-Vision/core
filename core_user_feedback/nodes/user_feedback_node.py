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
from core_user_feedback.cfg import UserFeedbackConfig
from sensor_msgs.msg import CameraInfo
from image_geometry import PinholeCameraModel

# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../scripts'))
from UserFeedback import UserFeedback
from feedback import *
from ImplantCrop import ImplantCrop
from load_implant_cfg import load_implant_cfg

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





        # Get camera info, construct camera model, save camera frame
        cam_info_topic = rospy.get_param('~cam_info_topic', "cam_info_topic") # Camera info topic
        self.cam_info = rospy.wait_for_message(cam_info_topic, CameraInfo, timeout=None)
        self.cam_model = PinholeCameraModel()
        self.cam_model.fromCameraInfo(self.cam_info)
        self.cam_frame = self.cam_info.header.frame_id

        # Implant Parameters
        self.cfg = load_implant_cfg()
        self.cfg["image_fov_w"] = np.rad2deg(2 * np.arctan2(self.cam_info.width, 2 * self.cam_info.P[0]))
        self.cfg["image_fov_h"] = np.rad2deg(2 * np.arctan2(self.cam_info.height, 2 * self.cam_info.P[5]))

        # Construct implant crop class
        self.implant_crop = ImplantCrop(self.cfg)
        self.implant_crop.set_input_image_size(self.cam_info.width, self.cam_info.height)





        # Topic Names
        objects_topic = rospy.get_param('~objects_topic', "objects_topic") # Obstacles
        goal_topic = rospy.get_param('~goal_topic', "goal_topic") # Goal
        command_topic = rospy.get_param('~command_topic', "command_topic") # output topic

        # Subscribers
        rospy.Subscriber(objects_topic, Objects, self.objects_callback)
        rospy.Subscriber(goal_topic, Float64MultiArray, self.goal_callback)
        rospy.Subscriber(command_topic, RTKSignal, self.command_callback)

        # Dynamic Parameters
        self.config = None
        srv = Server(UserFeedbackConfig, self.param_callback)

        # Publish loop
        # self.publish_loop()
        rospy.spin()

    def param_callback(self, config, level):

        if "audio" in config.command_strategies:
            self.user_feedback.options["command"]["audio"] = True
        else:
            self.user_feedback.options["command"]["audio"] = False
        if "haptics" in config.command_strategies:
            self.user_feedback.options["command"]["haptics"] = True
        else:
            self.user_feedback.options["command"]["haptics"] = False
        if "visual" in config.command_strategies:
            self.user_feedback.options["command"]["visual"] = True
        else:
            self.user_feedback.options["command"]["visual"] = False
        if "audio" in config.goal_strategies:
            self.user_feedback.options["goal"]["audio"] = True
        else:
            self.user_feedback.options["goal"]["audio"] = False
        if "haptics" in config.goal_strategies:
            self.user_feedback.options["goal"]["haptics"] = True
        else:
            self.user_feedback.options["goal"]["haptics"] = False
        if "visual" in config.goal_strategies:
            self.user_feedback.options["goal"]["visual"] = True
        else:
            self.user_feedback.options["goal"]["visual"] = False
        if "audio" in config.objects_strategies:
            self.user_feedback.options["objects"]["audio"] = True
        else:
            self.user_feedback.options["objects"]["audio"] = False
        if "haptics" in config.objects_strategies:
            self.user_feedback.options["objects"]["haptics"] = True
        else:
            self.user_feedback.options["objects"]["haptics"] = False
        if "visual" in config.objects_strategies:
            self.user_feedback.options["objects"]["audio"] = True
        else:
            self.user_feedback.options["objects"]["audio"] = False

        self.config = config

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
        self.user_feedback.process_objects(objects)


    def goal_callback(self, msg):

        # Call goal feedback
        self.user_feedback.process_goal(msg.data)


    def command_callback(self, msg):

        # Convert ros message to python
        command = {"names":msg.names, "values":msg.values}

        # Call command feedback
        self.user_feedback.process_command(command)


    def publish_loop(self):

        # Loop at 10 Hz
        rate = rospy.Rate(10)
        while not rospy.is_shutdown():

            # Get feedback
            output = self.user_feedback.feedback()



            rate.sleep()


# Main function
if __name__ == '__main__':
    try:
        ufn = UserFeedbackNode()
    except rospy.ROSInterruptException:
        pass