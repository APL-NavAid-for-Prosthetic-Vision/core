#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackGoal
################################################################################
class FeedbackGoal():


    # Initializer
    def __init__(self, implant_crop):

        self.implant_crop = implant_crop


    def process(self, goal):

        pass


    def audio_feedback(self, goal):

        return 0


    def haptics_feedback(self, goal):

        return 0


    def visual_feedback(self, goal):

        return 0


# Main function
if __name__ == '__main__':
    fg = FeedbackGoal()