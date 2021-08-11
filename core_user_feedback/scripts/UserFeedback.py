#!/usr/bin/env python

# Python Imports
import numpy as np

# Custom Imports
from strategies import *


################################################################################
# UserFeedback
################################################################################
class UserFeedback:


    # Initializer
    def __init__(self, objects_strategy=ObjectsStrategy(), 
                 goal_strategy=GoalStrategy(), 
                 command_strategy=CommandStrategy()):

        self.objects_strategy = objects_strategy
        self.goal_strategy = goal_strategy
        self.command_strategy = command_strategy


    def objects_feedback(self, objects):

        self.objects_strategy.feedback(objects)


    def goal_feedback(self, goal):

        self.goal_strategy.feedback(goal)


    def command_feedback(self, command):

        self.command_strategy.feedback(command)


# Main function
if __name__ == '__main__':
    try:
        uf = UserFeedback()
    except rospy.ROSInterruptException:
        pass