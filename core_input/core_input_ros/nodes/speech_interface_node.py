#!/usr/bin/env python

# Python Imports
import sys
import os
import numpy as np
import time

# ROS Imports
import rospy
from std_msgs.msg import Bool
from rtabmap_ros.msg import Landmark, Landmarks
from rtabmap_ros.srv import LandmarksQuery, LandmarksQueryRequest, LandmarksQueryResponse
from ugv_msgs.msg import Goal, Goals

# Custom Imports
sys.path.insert(0, os.path.dirname(__file__) + "/../../core_input/src")
from SpeechRecognition import SpeechRecognition
from SpeechProcessing import SpeechProcessing


################################################################################
# SpeechInterfaceNode: Alternative speech interface to Mycroft AI
################################################################################
class SpeechInterfaceNode:


    # Initializer
    def __init__(self):

        # Initialize Node
        rospy.init_node('speech_interface_node', anonymous=True, disable_signals=True)

        # Parameters
        self.platform_name = rospy.get_param('~platform_name', "device_base")

        # Client
        rospy.wait_for_service('rtabmap/landmarks_available')
        self.queryLandmarkSrvClient = rospy.ServiceProxy("rtabmap/landmarks_available", LandmarksQuery)

        # Publishers
        self.goals_publisher = rospy.Publisher("/goal_manager/goals", Goals, queue_size=1)
        self.plan_publisher = rospy.Publisher("/ugv/plan", Bool, queue_size=1)
        self.launch_publisher = rospy.Publisher("/ugv/launch", Bool, queue_size=1)

        # Other variables
        self.cnt = 0
        self.launched = False

        # Speech Recognition and Processing
        self.sr = SpeechRecognition()
        self.sp = SpeechProcessing()

        # Publisher loop
        r = rospy.Rate(20)
        while not rospy.is_shutdown():
            self.listen()
            r.sleep() 


    # Listen for user input
    def listen(self):

        query = self.sr.listen()
        result = self.sp.process(query)

        if result is not None:

            if result[0] == 'set_goal':

                reqMsg = LandmarksQueryRequest()
                reqMsg.lookInDB = False
                reqMsg.maxRange = 100

                try:
                    resMsg = self.queryLandmarkSrvClient(reqMsg)
                    for landmark in resMsg.landmarks:
                        if landmark.landmarkId == result[1]:

                            # Convert to a goal message
                            goal = Goal()
                            goal.target_id = "navmap" + str(self.cnt)
                            self.cnt = self.cnt + 1
                            goal.pose.pose.position.x = landmark.transform.translation.x
                            goal.pose.pose.position.y = landmark.transform.translation.y
                            goal.pose.pose.position.z = landmark.transform.translation.z
                            goal.pose.pose.orientation.x = landmark.transform.rotation.x
                            goal.pose.pose.orientation.y = landmark.transform.rotation.y
                            goal.pose.pose.orientation.z = landmark.transform.rotation.z
                            goal.pose.pose.orientation.w = landmark.transform.rotation.w
                            goal.velocity = 0.0
                            goal.pause_time = 1.0

                            # Add to goals
                            goals = Goals()
                            goals.platform_name = self.platform_name
                            execute_all_goals = False
                            goals.goals.append(goal)

                            # Publish goals
                            self.goals_publisher.publish(goals)

                            # Publish plan and launch signals
                            if not self.launched:
                                plan = Bool()
                                plan.data = True
                                self.plan_publisher.publish(plan)
                                time.sleep(0.5)
                                launch = Bool()
                                launch.data = True
                                self.launch_publisher.publish(launch)
                                self.launched = True

                except rospy.ServiceException as e:
                    print("Service call failed: %s"%e) 
                


# Main function
if __name__ == '__main__':
    try:
        sin = SpeechInterfaceNode()
    except rospy.ROSInterruptException:
        pass