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

        return self.objects_strategy.feedback(objects)


    def goal_feedback(self, goal):

        return self.goal_strategy.feedback(goal)


    def command_feedback(self, command):

        return self.command_strategy.feedback(command)


# Main function
if __name__ == '__main__':
    uf = UserFeedback()