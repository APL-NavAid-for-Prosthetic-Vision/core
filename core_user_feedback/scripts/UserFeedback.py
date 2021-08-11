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
    def __init__(self, objects_strategies=[ObjectsStrategy()], 
                 goal_strategies=[GoalStrategy()], 
                 command_strategies=[CommandStrategy()]):

        self.objects_strategies = objects_strategies
        self.goal_strategies = goal_strategies
        self.command_strategies = command_strategies


    def objects_feedback(self, objects):

        feedback = []
        for strategy in self.objects_strategies:
            feedback.append(strategy.feedback(objects))
        return feedback


    def goal_feedback(self, goal):

        feedback = []
        for strategy in self.goal_strategies:
            feedback.append(strategy.feedback(goal))
        return feedback


    def command_feedback(self, command):

        feedback = []
        for strategy in self.command_strategies:
            feedback.append(strategy.feedback(command))
        return feedback


# Main function
if __name__ == '__main__':
    uf = UserFeedback()