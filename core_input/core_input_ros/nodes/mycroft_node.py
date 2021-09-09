#!/usr/bin/env python

# Python Imports
import os, sys
import time

# ROS Imports
import rospy
from std_msgs.msg import Bool
from rtabmap_ros.msg import Landmark, Landmarks
from rtabmap_ros.srv import LandmarksQuery, LandmarksQueryRequest, LandmarksQueryResponse
from ugv_msgs.msg import Goal, Goals

# Custom Imports
sys.path.insert(0, os.path.dirname(__file__) + "/../../../../voiceinterface/voice_ui/src")
from socket_connector import SocketConnectors, SetGoalToConnector


################################################################################
# Receive mycroft skill data, use it in ROS
################################################################################
class MycroftNode:


    # Initializer
    def __init__(self):

        # Initialize node
        rospy.init_node('mycroft', anonymous=True)

        # Start mycroft
        os.system("mycroft-start all")
        
        # Skill Connectors
        sgtc = SetGoalToConnector()
        self.connectors = SocketConnectors([sgtc])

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

        # Publisher loop
        r = rospy.Rate(20)
        while not rospy.is_shutdown():
            self.listen()
            r.sleep() 


    # Destructor
    def __del__(self):

        # Stop mycroft
        os.system("mycroft-stop")


    # listen for user input
    def listen(self):

        # get data
        name_list, data_list = self.connectors.get_data()

        # loop through data
        for name, data in zip(name_list, data_list):
            if (name == "SetGoalTo"):

                print(name, data)

                reqMsg = LandmarksQueryRequest()
                reqMsg.lookInDB = False
                reqMsg.maxRange = 100

                try:
                    resMsg = self.queryLandmarkSrvClient(reqMsg)
                    for landmark in resMsg.landmarks:
                        if landmark.landmarkId == data["landmark_num"]:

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
        mn = MycroftNode()
    except rospy.ROSInterruptException:
        pass